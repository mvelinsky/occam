"""Pure structural sentence/slot metrics and safe boolean metric expression evaluator."""

from __future__ import annotations

import ast
from collections import Counter
from typing import Any

import occam.dsl  # noqa: F401 — registers Token._ semantic/grammar extensions


_ABBREV_BEATS = frozenset(
    {
        "e.g", "i.e", "vs", "etc", "fig", "sec", "dr", "mr", "mrs", "ms",
        "prof", "inc", "ltd", "co", "st", "no", "vol", "approx", "cf",
    }
)


def _split_period_beats(span: Any) -> list[Any]:
    beats: list[Any] = []
    start = 0
    toks = list(span)
    for idx, t in enumerate(toks):
        if t.text == "." and (idx == len(toks) - 1 or bool(t.whitespace_)):
            prev_words = [x for x in toks[start:idx] if not x.is_punct and not x.is_space]
            if prev_words and prev_words[-1].lower_.rstrip(".") in _ABBREV_BEATS:
                continue
            if len(prev_words) == 1 and prev_words[0].like_num:
                continue
            beats.append(span[start : idx + 1])
            start = idx + 1
    if start < len(toks):
        rem = span[start:]
        if any(not x.is_punct and not x.is_space for x in rem):
            beats.append(rem)
    return beats


def _verbless_beat_words(beat: Any, *, allow_trailing_unpunctuated: bool = False) -> list[Any] | None:
    txt = beat.text.strip()
    if not txt:
        return None
    if not allow_trailing_unpunctuated and not txt.endswith("."):
        return None
    if txt[-1] in {"?", ":", ";", "!"}:
        return None
    w = [t for t in beat if not t.is_punct and not t.is_space]
    if not (1 <= len(w) <= 5):
        return None
    if any(t.pos_ in {"VERB", "AUX"} and t.tag_ in {"VBD", "VBP", "VBZ", "MD"} for t in w):
        return None
    if beat.root.pos_ in {"VERB", "AUX"} and beat.root.tag_ == "VB":
        return None
    if w[-1].like_num or (len(w) == 1 and any(ch.isdigit() for ch in w[0].text)):
        return None
    return w


def _compute_staccato_sents(span: Any, word_count: int) -> int:
    """Count sentences when a slot is 2+ short verbless billboard beats (or 2+ beats + short payoff)."""
    if word_count > 20 or "." not in span.text:
        return 0

    sents = [s for s in span.sents if any(not t.is_punct and not t.is_space for t in s)]
    units = sents if len(sents) >= 3 else _split_period_beats(span)
    if len(units) < 2:
        return 0

    all_verbless: list[list[Any]] = []
    all_ok = True
    for idx, u in enumerate(units):
        w = _verbless_beat_words(u, allow_trailing_unpunctuated=(idx == len(units) - 1))
        if w is None:
            all_ok = False
            break
        all_verbless.append(w)

    if all_ok:
        if len(all_verbless) >= 3:
            return len(all_verbless) if sum(1 for w in all_verbless if len(w) >= 2) >= 2 else 0
        w1, w2 = all_verbless
        if len(w1) < 2 or len(w2) < 2:
            return 0
        lead1, lead2 = w1[0], w2[0]
        has_slogan_lead = bool(lead1._.is_slogan_lead or lead2._.is_slogan_lead)
        has_parallel_lead = (
            lead1.lower_ == lead2.lower_
            or (lead1.pos_ == lead2.pos_ and lead1.pos_ in {"DET", "NUM", "ADP", "ADJ"})
            or (lead1.tag_ == lead2.tag_ == "VBN")
        )
        return 2 if (has_slogan_lead or has_parallel_lead) else 0

    # Also catch 2+ leading 2–4 word verbless beats followed by a short payoff sentence
    # (e.g. "18 elements. true or false. discover where you actually stand.")
    beats = _split_period_beats(span)
    if len(beats) >= 3:
        frag_beats: list[list[Any]] = []
        for b in beats[:-1]:
            w = _verbless_beat_words(b, allow_trailing_unpunctuated=False)
            if w is None or not (2 <= len(w) <= 4):
                break
            frag_beats.append(w)
        if len(frag_beats) >= 2:
            w_last = [t for t in beats[-1] if not t.is_punct and not t.is_space]
            if 1 <= len(w_last) <= 8 and beats[-1].text.strip()[-1] not in {"?", ":", ";"}:
                return len(frag_beats)

    return 0


def _compute_heading_sents(span: Any) -> int:
    """Count whitespace-separated sentences inside a heading, title, or button slot."""
    sents = [s for s in span.sents if any(not t.is_punct and not t.is_space for t in s)]
    if len(sents) <= 1:
        return len(sents)
    count = 1
    for idx in range(len(sents) - 1):
        non_space = [t for t in sents[idx] if not t.is_space]
        if not non_space:
            continue
        last_tok = non_space[-1]
        if last_tok.text in {".", "!", "?"} and bool(last_tok.whitespace_):
            count += 1
    return count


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
    section_words: int = 0,
    section_has_code: int = 0,
    section_has_media: int = 0,
) -> dict[str, int | float]:
    words = [t for t in span if not t.is_punct and not t.is_space]
    word_count = len(words)

    finite_heads = [t for t in words if t._.is_clause_head]

    root_tok = span.root
    coord_clauses = 1 if root_tok.tag_ in {"VBD", "VBP", "VBZ", "MD"} else 0
    anaphor_subject_conj = 0
    pronoun_starved_conj = 0

    for tok in words:
        if tok.dep_ == "conj" and tok.head in finite_heads and tok._.is_clause_head:
            subj_children = [c for c in tok.children if c.dep_ in {"nsubj", "nsubjpass", "expl"}]
            if subj_children:
                coord_clauses += 1
                if subj_children[0]._.is_anaphor_subject:
                    anaphor_subject_conj = 1
                    if tok._.is_noun_starved_verb:
                        pronoun_starved_conj = 1

    subord_clauses = sum(1 for t in words if t.dep_ in {"advcl", "relcl", "ccomp"})

    # Tricolons: flat (A -> conj B, A -> conj C) OR chained (A -> conj B -> conj C) with 'cc'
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
        depth = 0
        commas_after = 0
        has_coord_after = False
        for t in after_tokens:
            if t.text in {"(", "[", "{"}:
                depth += 1
            elif t.text in {")", "]", "}"}:
                depth = max(0, depth - 1)
            elif depth == 0:
                if t.text == ",":
                    commas_after += 1
                elif t.pos_ == "CCONJ":
                    has_coord_after = True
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

    has_third_role = any(t._.is_human_role for t in words)
    has_second_person = any(t._.is_second_person for t in words)
    person_whiplash = 1 if (has_third_role and has_second_person) else 0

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
        "staccato_sents": _compute_staccato_sents(span, word_count),
        "heading_sents": _compute_heading_sents(span),
        "section_words": section_words,
        "section_has_code": section_has_code,
        "section_has_media": section_has_media,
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
