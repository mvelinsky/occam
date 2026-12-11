"""Human-readable syntax-tree DSL compiler -> spaCy DependencyMatcher patterns."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any


# Built-in human-friendly grammar aliases (no 1993 Penn Treebank memorization required)
TOKEN_ALIASES: dict[str, dict[str, Any]] = {
    "any": {},
    "*": {},
    "word": {"IS_ALPHA": True},
    "punct": {"IS_PUNCT": True},
    "noun": {"POS": {"IN": ["NOUN", "PROPN"]}},
    "common_noun": {"POS": "NOUN"},
    "proper_noun": {"POS": "PROPN"},
    "verb": {"POS": {"IN": ["VERB", "AUX"]}},
    "lexical_verb": {"POS": "VERB"},
    "aux": {"POS": "AUX"},
    "finite_verb": {
        "POS": {"IN": ["VERB", "AUX"]},
        "TAG": {"IN": ["VBD", "VBP", "VBZ", "MD"]},
    },
    "past_verb": {"TAG": "VBD"},
    "action_finite_verb": {
        "POS": "VERB",
        "TAG": {"IN": ["VBD", "VBP", "VBZ"]},
    },
    "participle": {"TAG": {"IN": ["VBN", "VBG"]}},
    "past_participle": {"TAG": "VBN"},
    "gerund": {"TAG": "VBG"},
    "infinitive": {"TAG": "VB"},
    "pronoun": {"POS": "PRON"},
    "adjective": {"POS": "ADJ"},
    "adverb": {"POS": "ADV"},
    "preposition": {"POS": "ADP"},
    "determiner": {"POS": "DET"},
    "conjunction": {"POS": "CCONJ"},
    "subordinator": {"POS": {"IN": ["SCONJ"]}},
    "wh_word": {"TAG": {"IN": ["WRB", "WP", "WP$", "WDT"]}},
    "number": {"LIKE_NUM": True},
    "root": {"DEP": "ROOT"},
    "subject": {"DEP": {"IN": ["nsubj", "nsubjpass", "csubj"]}},
    "passive_subject": {"DEP": "nsubjpass"},
    "object": {"DEP": {"IN": ["dobj", "obj", "pobj"]}},
    "relative_clause": {"DEP": "relcl"},
    "subordinate_clause": {"DEP": {"IN": ["advcl", "ccomp"]}},
    "clause_modifier": {"DEP": {"IN": ["relcl", "acl", "advcl"]}},
    "bare_adverbial_np": {"DEP": "npadvmod"},
}


@dataclass
class _EdgeOp:
    rel_op: str
    dep_filter: list[str] | None = None


_MASTER_TOKEN_RE = re.compile(
    r"""
    \s*(?:
        (?P<lparen>\() |
        (?P<rparen>\)) |
        (?P<op>>>[A-Za-z_|]*|>[A-Za-z_|]*|<<|<|\.\.|\.\*|\.|~\+) |
        (?P<raw>\[[^\]]+\]) |
        (?P<Atom>(?:'[^']*'|"[^"]*"|@[A-Za-z0-9_|-]+|/[A-Za-z0-9_^$.*+?()[\]|\\-]+/|[A-Za-z_*][A-Za-z0-9_]*)(?:\+(?:'[^']*'|"[^"]*"|@[A-Za-z0-9_|-]+|/[A-Za-z0-9_^$.*+?()[\]|\\-]+/|[A-Za-z_*][A-Za-z0-9_]*))*)
    )
    """,
    re.VERBOSE,
)


def _merge_attr(target: dict[str, Any], key: str, value: Any) -> None:
    if key not in target:
        target[key] = value
        return
    existing = target[key]
    if existing == value:
        return
    existing_set = set(existing["IN"]) if isinstance(existing, dict) and "IN" in existing else {existing}
    new_set = set(value["IN"]) if isinstance(value, dict) and "IN" in value else {value}
    inter = sorted(existing_set & new_set)
    target[key] = inter[0] if len(inter) == 1 else {"IN": inter}


def _parse_raw_brackets(raw: str) -> dict[str, Any]:
    """Escape hatch: [POS=VERB & TAG IN (VBN,VBD) & LOWER=rejected]."""
    inner = raw[1:-1].strip()
    if not inner:
        return {}
    attrs: dict[str, Any] = {}
    for part in inner.split("&"):
        clause = part.strip()
        in_match = re.match(r"^([A-Z_]+)\s+IN\s*\(([^)]+)\)$", clause)
        if in_match:
            k, vals = in_match.groups()
            items = [v.strip().strip("'\"") for v in vals.split(",") if v.strip()]
            attrs[k] = {"IN": items}
            continue
        eq_match = re.match(r"^([A-Z_]+)\s*=\s*(.+)$", clause)
        if eq_match:
            k, v = eq_match.groups()
            v = v.strip().strip("'\"")
            if v in {"True", "true"}:
                attrs[k] = True
            elif v in {"False", "false"}:
                attrs[k] = False
            else:
                attrs[k] = v
            continue
        raise ValueError(f"Invalid raw bracket attribute in DSL: {clause!r}")
    return attrs


def _parse_atom_piece(piece: str) -> list[dict[str, Any]]:
    """Return 1+ token attribute dicts (multi-word literals expand into adjacent tokens)."""
    if (piece.startswith("'") and piece.endswith("'")) or (piece.startswith('"') and piece.endswith('"')):
        val = piece[1:-1]
        # Multi-word phrase without alternation: 'the way' -> ['the', 'way']
        if " " in val and "|" not in val:
            words = [w for w in val.split(" ") if w]
            return [{"LOWER": w.lower()} for w in words]
        options = [opt.strip().lower() for opt in val.split("|") if opt.strip()]
        if len(options) == 1:
            return [{"LOWER": options[0]}]
        return [{"LOWER": {"IN": options}}]

    if piece.startswith("@"):
        lemmas = [opt.strip().lower() for opt in piece[1:].split("|") if opt.strip()]
        if len(lemmas) == 1:
            return [{"LEMMA": lemmas[0]}]
        return [{"LEMMA": {"IN": lemmas}}]

    if piece.startswith("/") and piece.endswith("/") and len(piece) >= 2:
        return [{"LOWER": {"REGEX": piece[1:-1]}}]

    if piece in TOKEN_ALIASES:
        return [dict(TOKEN_ALIASES[piece])]

    raise ValueError(
        f"Unknown DSL token selector {piece!r}. "
        f"Use quotes for words ('{piece}'), @lemma, or one of: {', '.join(sorted(TOKEN_ALIASES))}"
    )


def _parse_compound_atom(atom_str: str) -> list[dict[str, Any]]:
    parts = re.findall(
        r"'[^']*'|\"[^\"]*\"|@[A-Za-z0-9_|-]+|/[A-Za-z0-9_^$.*+?()[\]|\\-]+/|[A-Za-z_*][A-Za-z0-9_]*",
        atom_str,
    )
    if len(parts) == 1:
        return _parse_atom_piece(parts[0])

    merged: dict[str, Any] = {}
    for p in parts:
        expanded = _parse_atom_piece(p)
        if len(expanded) != 1:
            raise ValueError(f"Cannot combine multi-word literal {p!r} with '+'")
        for k, v in expanded[0].items():
            _merge_attr(merged, k, v)
    return [merged]


def _parse_op(op_str: str) -> _EdgeOp:
    if op_str.startswith(">>"):
        dep_part = op_str[2:]
        deps = [d for d in dep_part.split("|") if d] if dep_part else None
        return _EdgeOp(rel_op=">>", dep_filter=deps)
    if op_str.startswith(">"):
        dep_part = op_str[1:]
        deps = [d for d in dep_part.split("|") if d] if dep_part else None
        return _EdgeOp(rel_op=">", dep_filter=deps)
    if op_str == "<<":
        return _EdgeOp(rel_op="<<")
    if op_str == "<":
        return _EdgeOp(rel_op="<")
    if op_str == ".":
        return _EdgeOp(rel_op=".")
    if op_str in {"..", ".*"}:
        return _EdgeOp(rel_op=".*")
    if op_str == "~+":
        return _EdgeOp(rel_op="$++")
    raise ValueError(f"Unsupported DSL operator: {op_str!r}")


def compile_tree_dsl(expr: str) -> list[dict[str, Any]]:
    """
    Compile an Occam tree DSL string into a spaCy DependencyMatcher pattern list.

    Examples:
      "relative_clause"
      "past_participle > 'by'"
      "',' . 'the way' .. finite_verb"
      "verb (> 'and|so|but') (>conj verb >nsubj 'ones|rest|those')"
    """
    pos = 0
    tokens: list[tuple[str, Any]] = []
    while pos < len(expr):
        m = _MASTER_TOKEN_RE.match(expr, pos)
        if not m:
            snippet = expr[pos : pos + 24]
            raise ValueError(f"Syntax error in tree DSL near: {snippet!r}")
        pos = m.end()
        if m.group("lparen"):
            tokens.append(("LPAREN", "("))
        elif m.group("rparen"):
            tokens.append(("RPAREN", ")"))
        elif m.group("op"):
            tokens.append(("OP", _parse_op(m.group("op"))))
        elif m.group("raw"):
            tokens.append(("NODE", [_parse_raw_brackets(m.group("raw"))]))
        elif m.group("Atom"):
            tokens.append(("NODE", _parse_compound_atom(m.group("Atom"))))

    if not tokens:
        raise ValueError("Empty tree DSL expression")

    pattern: list[dict[str, Any]] = []
    counter = 0

    def next_id() -> str:
        nonlocal counter
        nid = f"n{counter}"
        counter += 1
        return nid

    def emit_node_chain(
        attrs_list: list[dict[str, Any]],
        left_id: str | None,
        edge: _EdgeOp | None,
    ) -> str:
        curr_left = left_id
        curr_edge = edge
        for idx_a, attrs in enumerate(attrs_list):
            node_attrs = dict(attrs)
            nid = next_id()
            if curr_left is None:
                pattern.append({"RIGHT_ID": nid, "RIGHT_ATTRS": node_attrs})
            else:
                step_edge = curr_edge if idx_a == 0 else _EdgeOp(rel_op=".")
                assert step_edge is not None
                if step_edge.dep_filter:
                    dep_val: Any = (
                        step_edge.dep_filter[0]
                        if len(step_edge.dep_filter) == 1
                        else {"IN": step_edge.dep_filter}
                    )
                    _merge_attr(node_attrs, "DEP", dep_val)
                pattern.append(
                    {
                        "LEFT_ID": curr_left,
                        "REL_OP": step_edge.rel_op,
                        "RIGHT_ID": nid,
                        "RIGHT_ATTRS": node_attrs,
                    }
                )
            curr_left = nid
        assert curr_left is not None
        return curr_left

    idx = 0
    if tokens[idx][0] != "NODE":
        raise ValueError(f"Tree DSL must start with a node selector, got {tokens[idx][1]!r}")
    current_anchor = emit_node_chain(tokens[idx][1], None, None)
    idx += 1

    def parse_continuation(anchor_id: str) -> None:
        nonlocal idx
        curr = anchor_id
        while idx < len(tokens):
            tok_kind, tok_val = tokens[idx]
            if tok_kind == "RPAREN":
                return
            if tok_kind == "LPAREN":
                idx += 1
                parse_continuation(curr)
                if idx >= len(tokens) or tokens[idx][0] != "RPAREN":
                    raise ValueError("Unclosed '(' in tree DSL")
                idx += 1
                continue
            if tok_kind == "OP":
                edge: _EdgeOp = tok_val
                idx += 1
                if idx >= len(tokens) or tokens[idx][0] != "NODE":
                    raise ValueError(f"Expected node selector after operator {edge.rel_op!r}")
                curr = emit_node_chain(tokens[idx][1], curr, edge)
                idx += 1
                continue
            raise ValueError(f"Unexpected token in tree DSL: {tok_val!r}")

    parse_continuation(current_anchor)
    if idx != len(tokens):
        raise ValueError(f"Unexpected trailing tokens in tree DSL starting at {tokens[idx]!r}")

    return pattern


def describe_token_aliases(token: Any) -> list[str]:
    """Return friendly Occam DSL labels that match a spaCy Token (used by `occam explain`)."""
    labels: list[str] = []
    if token.dep_ == "ROOT":
        labels.append("root")
    if token.pos_ in {"NOUN", "PROPN"}:
        labels.append("noun")
    elif token.pos_ in {"VERB", "AUX"}:
        if token.tag_ in {"VBD", "VBP", "VBZ", "MD"}:
            labels.append("finite_verb")
        elif token.tag_ == "VBN":
            labels.append("past_participle")
        elif token.tag_ == "VBG":
            labels.append("gerund")
        elif token.tag_ == "VB":
            labels.append("infinitive")
        else:
            labels.append("verb")
    elif token.pos_ == "PRON":
        labels.append("pronoun")
    elif token.pos_ == "ADJ":
        labels.append("adjective")
    elif token.pos_ == "ADV":
        labels.append("adverb")
    elif token.pos_ == "ADP":
        labels.append("preposition")
    elif token.pos_ == "DET":
        labels.append("determiner")
    elif token.like_num:
        labels.append("number")

    if token.dep_ == "relcl":
        labels.append("relative_clause")
    elif token.dep_ in {"advcl", "ccomp"}:
        labels.append("subordinate_clause")
    elif token.dep_ == "npadvmod":
        labels.append("bare_adverbial_np")
    elif token.dep_ == "nsubjpass":
        labels.append("passive_subject")

    return labels
