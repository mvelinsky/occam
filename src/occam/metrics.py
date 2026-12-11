"""Structural sentence/slot metrics and safe boolean metric expression evaluator."""

from __future__ import annotations

import ast
from collections import Counter
from typing import Any


HUMAN_ROLE_LEMMAS = {
    "writer",
    "editor",
    "author",
    "reader",
    "user",
    "developer",
    "engineer",
    "operator",
    "agent",
    "customer",
    "admin",
    "reviewer",
    "person",
    "team",
}

SECOND_PERSON_WORDS = {"you", "your", "yours", "yourself", "yourselves"}
EMPTY_ANAPHOR_SUBJECTS = {"ones", "one", "rest", "those", "that", "it", "they", "this"}


def _subtree_depth(token: Any) -> int:
    children = list(token.children)
    if not children:
        return 1
    return 1 + max(_subtree_depth(ch) for ch in children)


def compute_span_metrics(
    span: Any,
    *,
    paired_title_doc: Any | None = None,
    view_lemma_counts: Counter[str] | None = None,
    view_word_counts: Counter[str] | None = None,
) -> dict[str, int | float]:
    words = [t for t in span if not t.is_punct and not t.is_space]
    word_count = len(words)

    # Finite clause heads (exclude auxiliaries attached to a main verb)
    finite_heads = [
        t
        for t in words
        if t.pos_ in {"VERB", "AUX"}
        and t.tag_ in {"VBD", "VBP", "VBZ", "MD"}
        and t.dep_ not in {"aux", "auxpass"}
    ]

    root_tok = span.root
    coord_clauses = 1 if root_tok.tag_ in {"VBD", "VBP", "VBZ", "MD"} else 0
    anaphor_subject_conj = 0
    pronoun_starved_conj = 0

    for tok in words:
        if (
            tok.dep_ == "conj"
            and tok.head in finite_heads
            and tok.tag_ in {"VBD", "VBP", "VBZ", "MD"}
        ):
            # Count as independent coordinated clause if it has its own subject or coordinating conjunction
            subj_children = [c for c in tok.children if c.dep_ in {"nsubj", "nsubjpass", "expl"}]
            if subj_children:
                coord_clauses += 1
                subj = subj_children[0]
                subj_nouns = [
                    st for st in subj.subtree if st.pos_ in {"NOUN", "PROPN"} and st.lower_ not in EMPTY_ANAPHOR_SUBJECTS
                ]
                if subj.lower_ in EMPTY_ANAPHOR_SUBJECTS or (subj.pos_ == "PRON" and not subj_nouns):
                    anaphor_subject_conj = 1
                    # Check if rest of coordinated verb phrase has concrete object nouns
                    own_tokens = [
                        ct
                        for ct in tok.subtree
                        if ct.i >= subj.left_edge.i
                        and not any(anc.dep_ == "conj" and anc != tok and anc.head == tok for anc in ct.ancestors)
                    ]
                    concrete_nouns = [
                        ct
                        for ct in own_tokens
                        if ct.pos_ in {"NOUN", "PROPN"} and ct.lower_ not in EMPTY_ANAPHOR_SUBJECTS | {"eye", "hand"}
                    ]
                    if len(concrete_nouns) == 0:
                        pronoun_starved_conj = 1

    subord_clauses = sum(1 for t in words if t.dep_ in {"advcl", "relcl", "ccomp"})

    # Tricolons: flat (A -> conj B, A -> conj C) OR chained (A -> conj B -> conj C) with 'and'/'or'
    tricolons = 0
    for tok in words:
        if tok.dep_ == "conj":
            continue
        conj_descendants: list[Any] = []
        queue = [c for c in tok.children if c.dep_ == "conj"]
        while queue:
            cur = queue.pop(0)
            conj_descendants.append(cur)
            queue.extend(c for c in cur.children if c.dep_ == "conj")
        has_cc = any(
            c.dep_ == "cc"
            for node in [tok, *conj_descendants]
            for c in node.children
        )
        if len(conj_descendants) >= 2 and has_cc:
            tricolons += 1

    # Horizontal colon list length & comma-and list items after ':'
    colon_indices = [t.i for t in span if t.text == ":"]
    colon_list_words = 0
    colon_list_items = 0
    if colon_indices:
        first_colon = colon_indices[0]
        after_tokens = [t for t in span if t.i > first_colon and not t.is_space]
        after_words = [t for t in after_tokens if not t.is_punct]
        colon_list_words = len(after_words)
        # Count top-level commas outside quotes/parens after ':' plus 'and'/'or'
        commas_after = sum(1 for t in after_tokens if t.text == ",")
        has_coord_after = any(t.lower_ in {"and", "or"} and t.pos_ == "CCONJ" for t in after_words)
        if commas_after >= 2 and has_coord_after:
            colon_list_items = commas_after + 1

    # Noun pile max length (contiguous compound/noun chain)
    noun_pile_max = 0
    cur_pile = 0
    for tok in span:
        if tok.pos_ in {"NOUN", "PROPN"} or tok.dep_ == "compound":
            cur_pile += 1
            noun_pile_max = max(noun_pile_max, cur_pile)
        elif not tok.is_space:
            cur_pile = 0

    # Root 1-based word index
    root_index = 0
    for idx_w, w in enumerate(words, start=1):
        if w.i == root_tok.i:
            root_index = idx_w
            break

    # Person whiplash: 3rd-person role noun + 2nd-person pronoun in same sentence
    has_third_role = any(t.lemma_.lower() in HUMAN_ROLE_LEMMAS and t.pos_ == "NOUN" for t in words)
    has_second_person = any(t.lower_ in SECOND_PERSON_WORDS for t in words)
    person_whiplash = 1 if (has_third_role and has_second_person) else 0

    # Duplicate 'same <noun>' pattern ("The same text always gets the same findings")
    same_noun_count = sum(
        1
        for t in words
        if t.lower_ == "same" and t.head.pos_ in {"NOUN", "PROPN"}
    )

    # Cross-slot title lemma overlap (for UI subtitles/captions)
    title_overlap = 0
    if paired_title_doc is not None:
        title_lemmas = {
            t.lemma_.lower()
            for t in paired_title_doc
            if t.pos_ in {"NOUN", "PROPN", "VERB", "ADJ"} and not t.is_stop
        }
        slot_lemmas = {
            t.lemma_.lower()
            for t in words
            if t.pos_ in {"NOUN", "PROPN", "VERB", "ADJ"} and not t.is_stop
        }
        title_overlap = len(title_lemmas & slot_lemmas)

    return {
        "words": word_count,
        "chars": len(span.text.strip()),
        "clauses": len(finite_heads),
        "coord_clauses": coord_clauses,
        "subord_clauses": subord_clauses,
        "verbs": sum(1 for t in words if t.pos_ in {"VERB", "AUX"}),
        "finite_verbs": sum(
            1 for t in words if t.pos_ in {"VERB", "AUX"} and t.tag_ in {"VBD", "VBP", "VBZ", "MD"}
        ),
        "nouns": sum(1 for t in words if t.pos_ in {"NOUN", "PROPN"}),
        "pronouns": sum(1 for t in words if t.pos_ == "PRON"),
        "root_index": root_index,
        "tree_depth": _subtree_depth(root_tok),
        "tricolons": tricolons,
        "colon_list_words": colon_list_words,
        "colon_list_items": colon_list_items,
        "noun_pile_max": noun_pile_max,
        "anaphor_subject_conj": anaphor_subject_conj,
        "pronoun_starved_conj": pronoun_starved_conj,
        "person_whiplash": person_whiplash,
        "same_noun_count": same_noun_count,
        "title_overlap": title_overlap,
        "_view_lemmas": view_lemma_counts or Counter(),  # type: ignore[dict-item]
        "_view_words": view_word_counts or Counter(),  # type: ignore[dict-item]
    }


def eval_metric_expr(expr: str, metrics: dict[str, Any]) -> bool:
    """Safely evaluate boolean metric expressions like `words >= 18 and coord_clauses >= 2`."""
    parsed = ast.parse(expr, mode="eval")

    def _eval(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id == "true":
                return True
            if node.id == "false":
                return False
            if node.id not in metrics or node.id.startswith("_"):
                raise ValueError(f"Unknown metric {node.id!r}")
            return metrics[node.id]
        if isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                return all(bool(_eval(v)) for v in node.values)
            if isinstance(node.op, ast.Or):
                return any(bool(_eval(v)) for v in node.values)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return not bool(_eval(node.operand))
        if isinstance(node, ast.Compare):
            left = _eval(node.left)
            for op, comp in zip(node.ops, node.comparators):
                right = _eval(comp)
                ok = (
                    (left == right) if isinstance(op, ast.Eq)
                    else (left != right) if isinstance(op, ast.NotEq)
                    else (left < right) if isinstance(op, ast.Lt)
                    else (left <= right) if isinstance(op, ast.LtE)
                    else (left > right) if isinstance(op, ast.Gt)
                    else (left >= right) if isinstance(op, ast.GtE)
                    else False
                )
                if not ok:
                    return False
                left = right
            return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fn = node.func.id
            if len(node.args) != 1 or not isinstance(node.args[0], ast.Constant):
                raise ValueError(f"Function {fn}() expects one string argument")
            key = str(node.args[0].value).lower()
            if fn == "view_lemma_count":
                return int(metrics["_view_lemmas"].get(key, 0))
            if fn == "view_word_count":
                return int(metrics["_view_words"].get(key, 0))
            raise ValueError(f"Unknown metric function {fn!r}")
        raise ValueError(f"Disallowed syntax in metric expression: {ast.dump(node)}")

    return bool(_eval(parsed))
