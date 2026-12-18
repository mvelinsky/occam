"""Human-readable syntax-tree DSL compiler -> spaCy DependencyMatcher patterns."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any

from spacy.tokens import Token


# Semantic / lexical vocabularies backing Occam's high-level DSL token aliases.
HUMAN_ROLE_LEMMAS: frozenset[str] = frozenset(
    {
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
)

NON_HUMAN_ROLE_MODIFIERS: dict[str, frozenset[str]] = {
    "operator": frozenset(
        {
            "spread", "rest", "ternary", "binary", "unary", "bitwise", "logical",
            "boolean", "comparison", "relational", "equality", "assignment",
            "arithmetic", "math", "mathematical", "pipe", "pipeline", "overload",
            "overloaded", "nullish", "coalesce", "coalescing", "chain", "chaining",
            "optional", "comma", "typeof", "instanceof", "delete", "void", "await",
            "new", "in", "index", "subscript", "slice", "range", "regex", "query",
            "search", "filter", "join", "sql", "type", "keyof", "infix", "prefix",
            "postfix", "precedence", "kubernetes", "k8s", "helm", "custom",
        }
    ),
    "editor": frozenset(
        {
            "text", "code", "source", "markdown", "rich", "visual", "wysiwyg",
            "block", "inline", "hex", "vim", "neovim", "emacs", "vscode", "cursor",
            "atom", "sublime", "monaco", "codemirror", "prose", "node", "graph",
            "shader", "level", "video", "audio", "image", "photo", "pdf", "theme",
            "style", "config", "configuration", "default", "external", "local",
            "online", "web", "desktop", "modal", "split",
        }
    ),
    "reader": frozenset(
        {
            "screen", "rss", "feed", "pdf", "file", "stream", "buffered", "buffer",
            "byte", "line", "csv", "json", "xml", "card", "barcode", "qr", "rfid",
            "nfc", "fingerprint", "biometric", "ebook", "news", "mail", "document",
            "memory", "string", "io",
        }
    ),
    "writer": frozenset(
        {
            "file", "stream", "buffered", "buffer", "byte", "line", "csv", "json",
            "xml", "log", "response", "output", "socket", "disk", "wal", "memory",
            "string", "io",
        }
    ),
    "agent": frozenset(
        {
            "user", "http", "https", "ssh", "gpg", "tls", "ssl", "proxy",
            "forwarding", "transfer", "mail", "delivery", "monitoring", "telemetry",
            "logging", "metric", "metrics", "daemon", "host", "node", "build",
            "ci", "runner", "client", "network", "snmp", "jvm", "java",
        }
    ),
    "person": frozenset({"first", "second", "third", "grammatical"}),
    "user": frozenset({"end"}),
}

SECOND_PERSON_WORDS: frozenset[str] = frozenset(
    {"you", "your", "yours", "yourself", "yourselves"}
)

EMPTY_ANAPHOR_WORDS: frozenset[str] = frozenset(
    {"ones", "one", "rest", "those", "that", "it", "they", "this"}
)

SLOGAN_LEAD_WORDS: frozenset[str] = frozenset(
    {"one", "zero", "every", "each", "all", "any", "instant", "pure", "full", "total", "end"}
)


def is_human_role_referent(tok: Any) -> bool:
    """True when `tok` denotes a 3rd-person human role competing with `you`."""
    if tok.pos_ != "NOUN":
        return False
    lemma = tok.lemma_.lower()
    if lemma not in HUMAN_ROLE_LEMMAS:
        return False

    # Attributive/compound modifiers ("user interface", "user session",
    # "operator proposal", "user-facing", "developer-friendly") modify another
    # head word rather than introducing a person referent.
    if tok.dep_ in {"compound", "amod", "nmod", "npadvmod"}:
        return False

    children = list(tok.children)

    # Fixed prepositional phrases ("in person", "per user", "per customer").
    if tok.dep_ == "pobj" and tok.head.lower_ in {"in", "per"}:
        if not any(c.dep_ in {"det", "poss", "amod", "compound"} for c in children):
            return False

    # Possessive-anchored other parties or tools ("your team", "your customer",
    # "your editor", "our admin") are explicitly distinct from `you`.
    if any(c.dep_ == "poss" and c.lower_ in {"your", "my", "our"} for c in children):
        return False

    # Polysemous technical/grammatical head nouns ("spread operator",
    # "code editor", "screen reader", "stream writer", "user agent",
    # "grammatical person", "end user").
    inanimate_mods = NON_HUMAN_ROLE_MODIFIERS.get(lemma)
    if inanimate_mods:
        for child in children:
            if child.dep_ in {"compound", "amod", "nmod", "npadvmod"} and (
                child.lower_ in inanimate_mods or child.lemma_.lower() in inanimate_mods
            ):
                return False

    # Definite singular "the user" / "the customer": in software docs, `you`
    # addresses the developer while "the user" / "the customer" denotes the
    # downstream end-user of the application.
    if lemma in {"user", "customer"} and tok.tag_ == "NN":
        if any(c.dep_ == "det" and c.lower_ == "the" for c in children):
            return False

    return True


def is_second_person(tok: Any) -> bool:
    """True when `tok` is a 2nd-person pronoun (`you`, `your`, `yours`, `yourself`, `yourselves`)."""
    return tok.lower_ in SECOND_PERSON_WORDS


def is_empty_anaphor(tok: Any) -> bool:
    """True when `tok` is an empty pointer word (`ones`, `one`, `rest`, `those`, `that`, `it`, `they`, `this`)."""
    return tok.lower_ in EMPTY_ANAPHOR_WORDS


def is_concrete_noun(tok: Any) -> bool:
    """True when `tok` is a common/proper noun other than an empty pointer word."""
    return tok.pos_ in {"NOUN", "PROPN"} and tok.lower_ not in EMPTY_ANAPHOR_WORDS


def is_clause_head(tok: Any) -> bool:
    """True when `tok` is a finite main/clause-head verb or modal (excluding auxiliary dependents)."""
    return (
        tok.pos_ in {"VERB", "AUX"}
        and tok.tag_ in {"VBD", "VBP", "VBZ", "MD"}
        and tok.dep_ not in {"aux", "auxpass"}
    )


def is_anaphor_subject(tok: Any) -> bool:
    """True when `tok` is a clause subject backed only by an empty pointer or bare pronoun."""
    if tok.dep_ not in {"nsubj", "nsubjpass", "expl"}:
        return False
    if tok.lower_ in EMPTY_ANAPHOR_WORDS:
        return True
    if tok.pos_ == "PRON":
        return not any(is_concrete_noun(st) for st in tok.subtree)
    return False


def is_noun_starved_verb(tok: Any) -> bool:
    """True when `tok` is a finite clause-head verb whose own clause contains zero concrete nouns."""
    if not is_clause_head(tok):
        return False
    subj_children = [c for c in tok.children if c.dep_ in {"nsubj", "nsubjpass", "expl"}]
    start_i = subj_children[0].left_edge.i if subj_children else tok.left_edge.i
    for ct in tok.subtree:
        if ct.i < start_i:
            continue
        if any(anc.dep_ == "conj" and anc != tok and anc.head == tok for anc in ct.ancestors):
            continue
        if is_concrete_noun(ct) and ct.lower_ not in {"eye", "hand"}:
            return False
    return True


def is_slogan_lead(tok: Any) -> bool:
    """True when `tok` opens a sentence with a billboard quantifier/intensifier."""
    if tok.lower_ not in SLOGAN_LEAD_WORDS:
        return False
    sent = tok.sent if tok.doc.has_annotation("SENT_START") else tok.doc[:]
    return all(t.is_punct or t.is_space for t in sent if t.i < tok.i)


def _register_token_extensions() -> None:
    extensions: tuple[tuple[str, Any], ...] = (
        ("is_human_role", is_human_role_referent),
        ("is_second_person", is_second_person),
        ("is_empty_anaphor", is_empty_anaphor),
        ("is_concrete_noun", is_concrete_noun),
        ("is_clause_head", is_clause_head),
        ("is_anaphor_subject", is_anaphor_subject),
        ("is_noun_starved_verb", is_noun_starved_verb),
        ("is_slogan_lead", is_slogan_lead),
    )
    for name, getter in extensions:
        Token.set_extension(name, getter=getter, force=True)


_register_token_extensions()


# Plain-English descriptions for underscore extensions (used by `occam rules --expand` and `occam synth`)
EXTENSION_DESCRIPTIONS: dict[str, str] = {
    "is_human_role": (
        f"referential 3rd-person human role noun (head noun in {', '.join(sorted(HUMAN_ROLE_LEMMAS))}; "
        "excluding compound modifiers like 'user interface'/'operator proposal', inanimate technical senses "
        "like 'spread operator'/'code editor'/'user agent', 'your <role>', and developer-vs-end-user 'the user')"
    ),
    "is_second_person": f"2nd-person pronoun ({', '.join(sorted(SECOND_PERSON_WORDS))})",
    "is_empty_anaphor": f"empty pointer word ({', '.join(sorted(EMPTY_ANAPHOR_WORDS))})",
    "is_concrete_noun": "concrete common or proper noun (excluding empty pointer words)",
    "is_clause_head": "finite clause-head verb or modal (excluding auxiliary dependents)",
    "is_anaphor_subject": (
        "clause subject backed only by an empty pointer/pronoun "
        f"({', '.join(sorted(EMPTY_ANAPHOR_WORDS))}) with no concrete noun"
    ),
    "is_noun_starved_verb": "finite clause-head verb whose own clause contains zero concrete nouns",
    "is_slogan_lead": (
        "sentence-opening billboard quantifier or intensifier "
        f"({', '.join(sorted(SLOGAN_LEAD_WORDS))})"
    ),
}


# Built-in human-friendly grammar & semantic aliases (no 1993 Penn Treebank memorization required)
TOKEN_ALIASES: dict[str, dict[str, Any]] = {
    "any": {},
    "*": {},
    "word": {"IS_ALPHA": True},
    "punct": {"IS_PUNCT": True},
    "noun": {"POS": {"IN": ["NOUN", "PROPN"]}},
    "common_noun": {"POS": "NOUN"},
    "proper_noun": {"POS": "PROPN"},
    "concrete_noun": {"_": {"is_concrete_noun": True}},
    "human_role": {"_": {"is_human_role": True}},
    "verb": {"POS": {"IN": ["VERB", "AUX"]}},
    "lexical_verb": {"POS": "VERB"},
    "aux": {"POS": "AUX"},
    "finite_verb": {
        "POS": {"IN": ["VERB", "AUX"]},
        "TAG": {"IN": ["VBD", "VBP", "VBZ", "MD"]},
    },
    "clause_head": {"_": {"is_clause_head": True}},
    "noun_starved_verb": {"_": {"is_noun_starved_verb": True}},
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
    "second_person": {"_": {"is_second_person": True}},
    "empty_anaphor": {"_": {"is_empty_anaphor": True}},
    "anaphor_subject": {"_": {"is_anaphor_subject": True}},
    "slogan_lead": {"_": {"is_slogan_lead": True}},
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
        (?P<Atom>(?:'[^']*'|"[^"]*"|@[A-Za-z0-9_|-]+|/[A-Za-z0-9_^$.*+?()[\]|\\-]+/|[A-Za-z_*][A-Za-z0-9_]*)(?:\+(?:'[^']*'|\"[^\"]*\"|@[A-Za-z0-9_|-]+|/[A-Za-z0-9_^$.*+?()[\]|\\-]+/|[A-Za-z_*][A-Za-z0-9_]*))*)
    )
    """,
    re.VERBOSE,
)


def _merge_attr(target: dict[str, Any], key: str, value: Any) -> None:
    if key not in target:
        target[key] = dict(value) if isinstance(value, dict) else value
        return
    existing = target[key]
    if existing == value:
        return
    if key == "_" and isinstance(existing, dict) and isinstance(value, dict):
        target[key] = {**existing, **value}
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


def _copy_alias_attrs(alias_attrs: dict[str, Any]) -> dict[str, Any]:
    return {k: (dict(v) if isinstance(v, dict) else v) for k, v in alias_attrs.items()}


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
        return [_copy_alias_attrs(TOKEN_ALIASES[piece])]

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
      "clause_head >conj noun_starved_verb > anaphor_subject"
      "human_role .. second_person"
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
            node_attrs = _copy_alias_attrs(attrs)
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

    if token._.is_human_role:
        labels.append("human_role")
    if token._.is_second_person:
        labels.append("second_person")
    if token._.is_empty_anaphor:
        labels.append("empty_anaphor")
    if token._.is_anaphor_subject:
        labels.append("anaphor_subject")
    if token._.is_noun_starved_verb:
        labels.append("noun_starved_verb")
    if token._.is_slogan_lead:
        labels.append("slogan_lead")

    return labels
