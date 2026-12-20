"""Translate YAML rules into full linguistic definitions and synthesize engine-verified examples."""

from __future__ import annotations

import ast
from dataclasses import asdict, dataclass
from fnmatch import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from typing import Any, Callable

import yaml

from occam.dsl import (
    EXTENSION_DESCRIPTIONS,
    HUMAN_ROLE_LEMMAS,
    SECOND_PERSON_WORDS,
    compile_tree_dsl,
)
from occam.engine import (
    AfterSpec,
    CompiledCondition,
    CompiledRule,
    OccamEngine,
    RuleSpec,
    default_rules_dir,
    examples_sidecar_for_rule_file,
)
from occam.extract import TextSlot, extract_markdown, extract_ui_markup
from occam.metrics import compute_span_metrics

ChatCallable = Callable[[list[dict[str, str]], float], str]

DEFAULT_LOCAL_ENDPOINTS = (
    "http://127.0.0.1:1234",  # LM Studio
    "http://127.0.0.1:8080",  # llama.cpp llama-server
    "http://127.0.0.1:11434",  # Ollama
)


class SynthError(RuntimeError):
    """Raised when local LLM discovery or verified synthesis fails."""


@dataclass
class SynthesizedExample:
    rule_id: str
    scope: str
    parser: str
    bad: str
    good: str
    matched_text: str
    verified: bool
    attempts: int
    paired_title: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        if d["paired_title"] is None:
            del d["paired_title"]
        return d


# ---------------------------------------------------------------------------
# 1. YAML Rule -> Full Linguistic & Structural Definition Decompiler
# ---------------------------------------------------------------------------

_POS_DESCRIPTIONS: dict[str, str] = {
    "NOUN": "common noun",
    "PROPN": "proper noun",
    "VERB": "lexical verb",
    "AUX": "auxiliary or copula verb (is/are/was/can/will/have)",
    "PRON": "pronoun",
    "ADJ": "adjective",
    "ADV": "adverb",
    "ADP": "preposition or particle (of/in/by/for/to/from)",
    "DET": "determiner (the/a/an/this/every)",
    "CCONJ": "coordinating conjunction (and/or/but/so)",
    "SCONJ": "subordinating conjunction (because/if/when/while/although/that)",
}

_TAG_DESCRIPTIONS: dict[str, str] = {
    "VBD": "past-tense finite verb (e.g. wrote, rejected, started)",
    "VBP": "present-tense non-3rd-singular finite verb (e.g. write, check)",
    "VBZ": "present-tense 3rd-singular finite verb (e.g. writes, checks, is)",
    "MD": "modal auxiliary (can, could, will, would, may, might, should, must)",
    "VBN": "past participle (e.g. written, rejected, served)",
    "VBG": "gerund or present participle (-ing verb, e.g. running, recurring)",
    "VB": "base/infinitive verb form",
    "WRB": "wh-adverb (where, when, why, how)",
    "WP": "wh-pronoun (who, what, whom)",
    "WP$": "possessive wh-pronoun (whose)",
    "WDT": "wh-determiner (which, whatever, that)",
}

_DEP_DESCRIPTIONS: dict[str, str] = {
    "ROOT": "main root head of the sentence",
    "nsubj": "active nominal subject",
    "nsubjpass": "passive nominal subject",
    "csubj": "clausal subject",
    "dobj": "direct object",
    "obj": "direct object",
    "pobj": "object of a preposition",
    "relcl": "verb heading a relative clause modifying a noun (e.g. 'the ones [that remain]')",
    "advcl": "verb heading an adverbial subordinate clause (e.g. 'when/because/if it runs')",
    "ccomp": "verb heading a clausal complement",
    "acl": "verb heading a participial/infinitival clause modifying a noun",
    "conj": "coordinated sibling joined by comma or conjunction ('and'/'or'/'but')",
    "npadvmod": "bare noun-phrase adverbial modifier",
}

_METRIC_DEFINITIONS: dict[str, str] = {
    "words": "total count of non-punctuation word tokens in the unit (punctuation like ',' and '.' excluded)",
    "chars": "character length of the trimmed text",
    "clauses": "count of finite clause-head verbs (finite verbs/modals excluding auxiliary dependents)",
    "coord_clauses": (
        "1 (if the sentence root is a finite verb) PLUS the number of coordinated finite clauses "
        "that have their own explicit subject (e.g. 'Clause A runs, and clause B runs, so clause C stops' -> coord_clauses=3)"
    ),
    "subord_clauses": "count of subordinate or relative clause verbs (advcl, relcl, ccomp)",
    "verbs": "total count of VERB and AUX tokens",
    "finite_verbs": "total count of finite verbs and modals (past tense, present tense, or modal auxiliary)",
    "nouns": "total count of common and proper nouns (NOUN, PROPN)",
    "pronouns": "total count of pronouns (PRON)",
    "root_index": "1-based word position of the sentence's syntactic ROOT token",
    "tree_depth": "maximum depth of the dependency tree from ROOT down to a leaf token",
    "tricolons": "count of 3-or-more item coordinated lists joined with 'and' or 'or' (e.g. 'A, B, and C')",
    "colon_list_words": "number of non-punctuation word tokens appearing AFTER the first colon ':' in the sentence",
    "colon_list_items": (
        "number of comma-and list items after a colon ':' (requires ':' followed by at least 2 commas ',' "
        "and a coordinating conjunction 'and'/'or'; equals commas_after_colon + 1, else 0)"
    ),
    "noun_pile_max": "longest contiguous chain of adjacent nouns/compound modifiers in a row",
    "anaphor_subject_conj": (
        "1 if a coordinated finite clause (', and ...') uses an empty pointer/pronoun as its subject "
        "('ones', 'one', 'rest', 'those', 'that', 'it', 'they', 'this'), else 0"
    ),
    "pronoun_starved_conj": (
        "1 if a coordinated finite clause (', and <subject> <verb>...') has an empty pointer/pronoun subject "
        "('they', 'it', 'those', 'ones', 'that', 'this') AND contains ZERO concrete object nouns in that second clause "
        "(e.g. 'Each model produces fewer of them, and they remain harder to spot'), else 0"
    ),
    "person_whiplash": (
        "1 if the SAME sentence contains BOTH a referential 3rd-person human role noun "
        f"(head noun in {', '.join(sorted(HUMAN_ROLE_LEMMAS))}; excluding compound modifiers like "
        "'user interface'/'operator proposal', inanimate technical nouns like 'spread operator'/"
        "'code editor'/'user agent', 'your <role>', and developer-vs-end-user 'the user') "
        f"AND a 2nd-person pronoun ({', '.join(sorted(SECOND_PERSON_WORDS))}), else 0"
    ),
    "same_noun_count": (
        "number of times the exact word 'same' directly modifies a noun in the sentence "
        "(e.g. 'The same input always yields the same output' -> same_noun_count=2)"
    ),
    "staccato_sents": (
        "count of short (1-5 word) verbless period-separated fragments when an entire slot consists of 2+ "
        "staccato billboard beats with zero finite verbs or imperatives (e.g. 'One platform. Every layer. End to end.' -> staccato_sents=3)"
    ),
    "heading_sents": (
        "count of whitespace-separated sentences inside a heading, title, or button slot "
        "(e.g. 'Edited footage. CGI unproven.' -> heading_sents=2, while 'Backbone.Collection' -> heading_sents=1)"
    ),
    "section_words": (
        "total non-punctuation word count in the body/subtitle slots following this heading or UI title "
        "before the next heading/title at the same or higher rank (0 if no body follows)"
    ),
    "section_has_code": (
        "1 if the section under this heading/title contains any fenced code block, indented code block, "
        "inline backtick code, or <pre>/<code> element, else 0"
    ),
    "section_has_media": (
        "1 if the section under this heading/title contains an image, video, audio, figure, canvas, or iframe "
        "(e.g. ![alt](img.png), <img>, <video>, #image(...), #figure(...)), else 0"
    ),
    "title_overlap": (
        "number of shared non-stopword content lemmas (nouns, verbs, adjectives) between this UI subtitle "
        "and its paired card title"
    ),
}


def _as_list(val: Any) -> list[str]:
    if isinstance(val, dict) and "IN" in val:
        return [str(x) for x in val["IN"]]
    return [str(val)]


def _describe_node_attrs(attrs: dict[str, Any]) -> tuple[str, str | None]:
    """Return (full_description, optional_dep_constraint_note)."""
    if not attrs:
        return "any token", None

    parts: list[str] = []
    dep_note: str | None = None

    if "LOWER" in attrs:
        low = attrs["LOWER"]
        if isinstance(low, dict) and "REGEX" in low:
            parts.append(f"token matching regex /{low['REGEX']}/i")
        else:
            opts = _as_list(low)
            if len(opts) == 1:
                parts.append(f'exact word "{opts[0]}"')
            else:
                quoted = ", ".join(f'"{o}"' for o in opts)
                parts.append(f"one of the exact words [{quoted}]")

    if "LEMMA" in attrs:
        opts = _as_list(attrs["LEMMA"])
        if len(opts) == 1:
            parts.append(f'word with base lemma "{opts[0]}" (inflections like plural/tense allowed)')
        else:
            quoted = ", ".join(f'"{o}"' for o in opts)
            parts.append(f"word whose base lemma is one of [{quoted}] (plural/conjugated forms allowed)")

    if "POS" in attrs:
        pos_list = _as_list(attrs["POS"])
        friendly = [_POS_DESCRIPTIONS.get(p, p) for p in pos_list]
        parts.append("POS: " + " or ".join(friendly))

    if "TAG" in attrs:
        tag_list = _as_list(attrs["TAG"])
        if set(tag_list) == {"VBD", "VBP", "VBZ", "MD"}:
            parts.append("conjugated finite verb or modal (present tense, past tense, or modal)")
        elif set(tag_list) == {"VBD", "VBP", "VBZ"}:
            parts.append("conjugated action verb (present or past tense)")
        elif set(tag_list) == {"VBN", "VBG"}:
            parts.append("participle (-ed/-en past participle or -ing participle)")
        elif set(tag_list) == {"WRB", "WP", "WP$", "WDT"}:
            parts.append("wh-word (where, what, who, which, when, why, how, whose)")
        else:
            friendly = [_TAG_DESCRIPTIONS.get(t, t) for t in tag_list]
            parts.append("form: " + " or ".join(friendly))

    if attrs.get("IS_ALPHA") is True:
        parts.append("alphabetic word")
    if attrs.get("IS_PUNCT") is True:
        parts.append("punctuation token")
    if attrs.get("LIKE_NUM") is True:
        parts.append("number or numeric word")

    if isinstance(attrs.get("_"), dict):
        for ext_name, ext_val in attrs["_"].items():
            desc = EXTENSION_DESCRIPTIONS.get(ext_name, ext_name)
            parts.append(desc if ext_val is True else f"not ({desc})")

    if "DEP" in attrs:
        dep_list = _as_list(attrs["DEP"])
        friendly_deps = [_DEP_DESCRIPTIONS.get(d, f"dependency={d}") for d in dep_list]
        dep_desc = " or ".join(friendly_deps)
        dep_note = dep_desc
        if not parts:
            parts.append(f"token acting as {dep_desc}")
        else:
            parts.append(f"acting as {dep_desc}")

    return "; ".join(parts), dep_note


def _describe_rel_op(left_id: str, rel_op: str, right_id: str) -> str:
    if rel_op == ">":
        return (
            f"{right_id} is a DIRECT syntactic child governed by {left_id} "
            f"(note: in English spaCy trees, modifiers like adjectives/determiners/subjects are children of their head noun/verb even when written BEFORE it, e.g. in 'recurring tells', head 'tells' > child 'recurring')"
        )
    if rel_op == ">>":
        return f"{right_id} is anywhere inside {left_id}'s syntactic subtree (descendant of {left_id}, e.g. object or nested modifier)"
    if rel_op == "<":
        return f"{right_id} is the DIRECT syntactic head/parent governing {left_id} (e.g. if {left_id}='you' < {right_id}=verb 'decide', 'you' is subject of 'decide')"
    if rel_op == "<<":
        return f"{left_id} is anywhere inside {right_id}'s syntactic subtree ({right_id} is an ancestor governing {left_id})"
    if rel_op == ".":
        return f"{right_id} IMMEDIATELY follows {left_id} as the very next adjacent token in surface word order"
    if rel_op == ".*":
        return f"{right_id} appears anywhere LATER in the sentence after {left_id} in surface word order"
    if rel_op == "$++":
        return f"{right_id} is a right-hand sibling of {left_id} attached to the same syntactic head"
    return f"{left_id} {rel_op} {right_id}"


def describe_tree_expr(expr: str, *, negated: bool = False) -> str:
    pattern = compile_tree_dsl(expr)
    header = (
        f"Forbidden Syntax-Tree Pattern (MUST NOT match `{expr}`):"
        if negated
        else f"Syntax-Tree Pattern (`{expr}`):"
    )
    lines = [header]
    for step in pattern:
        rid = step["RIGHT_ID"]
        node_desc, _ = _describe_node_attrs(step.get("RIGHT_ATTRS") or {})
        if "LEFT_ID" not in step:
            lines.append(f"  - Anchor {rid}: {node_desc}")
        else:
            lid = step["LEFT_ID"]
            rel_desc = _describe_rel_op(lid, step["REL_OP"], rid)
            lines.append(f"  - Node {rid}: {node_desc}")
            lines.append(f"    Relation: {rel_desc}")
    return "\n".join(lines)


def extract_metric_references(expr: str) -> tuple[list[str], list[tuple[str, str]]]:
    tree = ast.parse(expr, mode="eval")
    names: list[str] = []
    calls: list[tuple[str, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id not in {"true", "false", "view_lemma_count", "view_word_count"}:
            if node.id not in names:
                names.append(node.id)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.args and isinstance(node.args[0], ast.Constant):
                item = (node.func.id, str(node.args[0].value).lower())
                if item not in calls:
                    calls.append(item)
    return names, calls


def describe_metric_expr(expr: str) -> str:
    names, calls = extract_metric_references(expr)
    lines = [f"Structural Metric Formula (`{expr}`):"]
    for name in names:
        meaning = _METRIC_DEFINITIONS.get(name, name)
        lines.append(f"  - `{name}` = {meaning}")
    for fn, arg in calls:
        if fn == "view_lemma_count":
            lines.append(
                f"  - `view_lemma_count('{arg}')` = total occurrences of base lemma '{arg}' across all UI slots in the view"
            )
        elif fn == "view_word_count":
            lines.append(
                f"  - `view_word_count('{arg}')` = total occurrences of exact word '{arg}' across all UI slots in the view"
            )
    return "\n".join(lines)


def resolve_canonical_slot_kind(spec: RuleSpec) -> tuple[str, str, str]:
    """Return (concrete_scope, parser_kind, human_description) for a RuleSpec."""
    first = spec.scope[0] if spec.scope else "prose.body"
    is_typst_rule = spec.id.startswith("typst.") or (
        spec._source_file is not None and spec._source_file.stem == "typst"
    )
    prose_parser = "typst" if is_typst_rule else "markdown"
    if first == "prose.heading":
        return (
            "prose.heading",
            prose_parser,
            "Section or document heading text (plain heading words without leading '#' characters)",
        )
    if first == "prose.caption":
        return (
            "prose.caption",
            "typst",
            "Figure or table caption text (e.g. caption inside #figure(..., caption: [...]))",
        )
    if first.startswith("prose."):
        return (
            "prose.body",
            prose_parser,
            "Technical prose body sentence (realistic documentation, engineering, or paper prose)",
        )
    if first in {"ui.title", "ui.heading"}:
        return (
            "ui.title",
            "ui",
            "Short UI section, card, or chart heading",
        )
    if first in {"ui.kpi", "ui.stat", "ui.badge"}:
        return (
            "ui.kpi",
            "ui",
            "Short UI metric/KPI badge or stat card label (e.g. dashboard counter microcopy)",
        )
    if first in {"ui.subtitle", "ui.caption", "ui.description"}:
        return (
            "ui.subtitle",
            "ui",
            "Short UI section/chart card subtitle or description line",
        )
    if first == "ui.button":
        return (
            "ui.button",
            "ui",
            "Interactive CTA button or action link label (e.g. 'Save changes', 'Export CSV')",
        )
    if first.startswith("ui.") and "*" not in first:
        return (
            first,
            "ui",
            f"UI `{first}` microcopy slot",
        )
    if first.startswith("ui."):
        return (
            "ui.card",
            "ui",
            "UI microcopy string on a dashboard card, filter bar, or helper hint",
        )
    return ("prose.body", "markdown", "Prose sentence")


def rule_needs_paired_title(spec: RuleSpec) -> bool:
    for cond in [*spec.all, *spec.any]:
        if cond.metric and "title_overlap" in cond.metric:
            return True
    return False


def rule_needs_multi_slot_view(spec: RuleSpec) -> bool:
    for cond in [*spec.all, *spec.any]:
        if cond.metric and ("view_lemma_count" in cond.metric or "view_word_count" in cond.metric):
            return True
    return False


def translate_rule_to_definition(spec: RuleSpec) -> str:
    concrete_scope, parser_kind, scope_desc = resolve_canonical_slot_kind(spec)
    lines = [
        f"Rule ID: {spec.id}",
        f"Severity: {spec.severity}",
        f"Target Slot Scope: {', '.join(spec.scope)} (canonical slot: `{concrete_scope}` via `{parser_kind}` parser)",
        f"Slot Context: {scope_desc}",
        f"Problem Description: {spec.message}",
    ]
    if spec.level == "slot":
        lines.append("Evaluation Unit: entire single-paragraph slot at once (keep all sentences on one line without '\\n').")
    if spec.min_consecutive >= 2:
        lines.append(
            f"Sequence Requirement (min_consecutive={spec.min_consecutive}): `bad` MUST contain AT LEAST "
            f"{spec.min_consecutive} IMMEDIATELY ADJACENT period-separated sentences on the SAME line "
            f"(e.g. 'Sentence one. Sentence two.'), and EVERY sentence in that consecutive run must satisfy the conditions below."
        )
    if spec.after is not None:
        lines.append(
            "Sequence Requirement (`after`): `bad` MUST contain TWO IMMEDIATELY ADJACENT period-separated sentences "
            "on the SAME line ('Setup sentence. Payoff sentence.'): Sentence #1 MUST satisfy the `after` setup condition "
            "and Sentence #2 MUST satisfy this rule's main conditions."
        )
    if spec.fix:
        lines.append(f"Razor Fix Guidance: {spec.fix}")
    if spec.allow:
        lines.append(
            f"Allow-List Exceptions (MUST NOT appear in bad example or rule is suppressed): {', '.join(repr(a) for a in spec.allow)}"
        )

    if isinstance(spec.after, str):
        lines.append(f"\nPRECEDING SENTENCE #1 (`after`) MUST trigger rule `{spec.after}`.")
    elif isinstance(spec.after, AfterSpec):
        lines.append("\nPRECEDING SENTENCE #1 (`after` setup) MUST satisfy:")
        for idx, cond in enumerate(spec.after.all, start=1):
            body = (
                describe_tree_expr(cond.tree, negated=False)
                if cond.tree is not None
                else describe_tree_expr(cond.not_tree, negated=True)
                if cond.not_tree is not None
                else describe_metric_expr(cond.metric or "")
            )
            indented = "\n".join("  " + ln for ln in body.splitlines())
            lines.append(f"  [After Required #{idx}]\n{indented}")
        for idx, cond in enumerate(spec.after.any, start=1):
            body = (
                describe_tree_expr(cond.tree, negated=False)
                if cond.tree is not None
                else describe_tree_expr(cond.not_tree, negated=True)
                if cond.not_tree is not None
                else describe_metric_expr(cond.metric or "")
            )
            indented = "\n".join("  " + ln for ln in body.splitlines())
            lines.append(f"  [After Option #{idx}]\n{indented}")

    if spec.all:
        lines.append("\nALL of these required conditions MUST hold simultaneously:")
        for idx, cond in enumerate(spec.all, start=1):
            body = (
                describe_tree_expr(cond.tree, negated=False)
                if cond.tree is not None
                else describe_tree_expr(cond.not_tree, negated=True)
                if cond.not_tree is not None
                else describe_metric_expr(cond.metric or "")
            )
            indented = "\n".join("  " + ln for ln in body.splitlines())
            lines.append(f"  [Required #{idx}]\n{indented}")

    if spec.any:
        lines.append("\nAT LEAST ONE of these alternative conditions MUST hold:")
        for idx, cond in enumerate(spec.any, start=1):
            body = (
                describe_tree_expr(cond.tree, negated=False)
                if cond.tree is not None
                else describe_tree_expr(cond.not_tree, negated=True)
                if cond.not_tree is not None
                else describe_metric_expr(cond.metric or "")
            )
            indented = "\n".join("  " + ln for ln in body.splitlines())
            lines.append(f"  [Option #{idx}]\n{indented}")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 2. Local LLM Auto-Discovery & OpenAI-Compatible HTTP Client (stdlib only)
# ---------------------------------------------------------------------------


def _http_get_json(url: str, timeout: float = 2.0) -> dict[str, Any] | None:
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data if isinstance(data, dict) else None
    except (OSError, ValueError, urllib.error.URLError):
        return None


def _is_embedding_model(model_id: str, model_meta: dict[str, Any] | None = None) -> bool:
    if model_meta and model_meta.get("type") == "embeddings":
        return True
    low = model_id.lower()
    return "embed" in low or "bge-" in low or "nomic-embed" in low


def _try_autostart_lms_server() -> bool:
    lms_bin = shutil.which("lms")
    if not lms_bin:
        home_lms = Path.home() / ".lmstudio" / "bin" / "lms"
        if home_lms.is_file():
            lms_bin = str(home_lms)
    if not lms_bin:
        return False
    try:
        subprocess.run(
            [lms_bin, "server", "start"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=8,
            check=False,
        )
        return _http_get_json("http://127.0.0.1:1234/v1/models", timeout=2.0) is not None
    except (OSError, subprocess.SubprocessError):
        return False


def probe_local_llm(
    base_url: str | None = None,
    model: str | None = None,
    *,
    auto_start_server: bool = False,
) -> dict[str, Any] | None:
    """Return {'base_url': ..., 'model': ..., 'loaded_in_vram': bool} if a local LLM is reachable."""
    env_url = os.environ.get("OCCAM_LLM_URL", "").strip()
    env_model = os.environ.get("OCCAM_LLM_MODEL", "").strip()

    eff_url = base_url if (base_url and base_url != "auto") else (env_url or None)
    eff_model = model if (model and model != "auto") else (env_model or None)

    candidates = [eff_url.rstrip("/")] if eff_url else list(DEFAULT_LOCAL_ENDPOINTS)

    for endpoint in candidates:
        clean = endpoint[:-3] if endpoint.endswith("/v1") else endpoint
        # 1. Check LM Studio native /api/v0/models to prefer an already-VRAM-loaded model
        v0 = _http_get_json(f"{clean}/api/v0/models", timeout=1.5)
        if v0 and isinstance(v0.get("data"), list):
            entries = [m for m in v0["data"] if isinstance(m, dict) and not _is_embedding_model(str(m.get("id", "")), m)]
            if eff_model:
                loaded = any(m.get("id") == eff_model and m.get("state") == "loaded" for m in entries)
                return {"base_url": clean, "model": eff_model, "loaded_in_vram": loaded}
            loaded_entries = [m for m in entries if m.get("state") == "loaded"]
            if loaded_entries:
                return {"base_url": clean, "model": str(loaded_entries[0]["id"]), "loaded_in_vram": True}
            if entries:
                return {"base_url": clean, "model": str(entries[0]["id"]), "loaded_in_vram": False}

        # 2. Standard OpenAI-compatible /v1/models (llama-server, Ollama, vLLM, etc.)
        v1 = _http_get_json(f"{clean}/v1/models", timeout=1.5)
        if v1 and isinstance(v1.get("data"), list):
            ids = [
                str(m["id"])
                for m in v1["data"]
                if isinstance(m, dict) and m.get("id") and not _is_embedding_model(str(m["id"]), m)
            ]
            if eff_model:
                return {"base_url": clean, "model": eff_model, "loaded_in_vram": True}
            if ids:
                return {"base_url": clean, "model": ids[0], "loaded_in_vram": True}

    if auto_start_server and not eff_url and _try_autostart_lms_server():
        return probe_local_llm(base_url="http://127.0.0.1:1234", model=eff_model, auto_start_server=False)

    return None


def make_openai_chat_callable(base_url: str, model: str, timeout: float = 60.0) -> ChatCallable:
    clean_base = base_url.rstrip("/")
    if clean_base.endswith("/v1"):
        clean_base = clean_base[:-3]
    endpoint = f"{clean_base}/v1/chat/completions"

    def _chat(messages: list[dict[str, str]], temperature: float) -> str:
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 900,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        headers = {"Content-Type": "application/json", "Accept": "application/json"}

        for attempt_without_kwargs in (False, True):
            if attempt_without_kwargs:
                payload.pop("chat_template_kwargs", None)
            req = urllib.request.Request(
                endpoint,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                msg = body["choices"][0]["message"]
                content = str(msg.get("content") or "")
                return content
            except urllib.error.HTTPError as exc:
                if exc.code == 400 and not attempt_without_kwargs:
                    continue
                detail = ""
                try:
                    detail = exc.read().decode("utf-8", errors="replace")[:300]
                except OSError:
                    pass
                raise SynthError(f"Local LLM HTTP {exc.code} from {endpoint}: {detail}") from exc
            except (OSError, KeyError, IndexError, ValueError, urllib.error.URLError) as exc:
                raise SynthError(f"Failed calling local LLM at {endpoint}: {exc}") from exc

        raise SynthError(f"Local LLM call rejected by {endpoint}")

    return _chat


# ---------------------------------------------------------------------------
# 3. Closed-Loop Inevitable Verifier & Diagnostic Repair Engine
# ---------------------------------------------------------------------------

_THINK_TAG_RE = re.compile(r"<think>[\s\S]*?</think>", re.IGNORECASE)
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.IGNORECASE)


def _extract_json_candidates(raw_text: str) -> list[dict[str, str]]:
    cleaned = _THINK_TAG_RE.sub("", raw_text).strip()
    fence = _CODE_FENCE_RE.search(cleaned)
    if fence:
        cleaned = fence.group(1).strip()

    parsed: Any = None
    for candidate_str in (
        cleaned,
        cleaned[cleaned.find("{") : cleaned.rfind("}") + 1] if "{" in cleaned and "}" in cleaned else "",
        cleaned[cleaned.find("[") : cleaned.rfind("]") + 1] if "[" in cleaned and "]" in cleaned else "",
    ):
        if not candidate_str:
            continue
        try:
            parsed = json.loads(candidate_str)
            break
        except json.JSONDecodeError:
            continue

    if parsed is None:
        return []

    items: list[Any]
    if isinstance(parsed, dict):
        if isinstance(parsed.get("candidates"), list):
            items = parsed["candidates"]
        elif "bad" in parsed and "good" in parsed:
            items = [parsed]
        else:
            items = []
    elif isinstance(parsed, list):
        items = parsed
    else:
        items = []

    out: list[dict[str, str]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        bad = str(item.get("bad") or "").strip()
        good = str(item.get("good") or "").strip()
        title = str(item.get("title") or "").strip()
        if bad and good and bad != good:
            rec = {"bad": bad, "good": good}
            if title:
                rec["title"] = title
            out.append(rec)
    return out


def _build_slots_for_text(
    text: str,
    *,
    concrete_scope: str,
    parser_kind: str,
    paired_title: str | None = None,
    multi_slot_view: bool = False,
) -> list[TextSlot]:
    if parser_kind == "markdown" and "\n" in text:
        md_slots = extract_markdown(text, "synth_view")
        if md_slots:
            return md_slots
    if parser_kind == "ui" and "data-occam" in text and "<" in text:
        ui_slots = extract_ui_markup(text, "synth_view")
        if ui_slots:
            return ui_slots

    parts = [p.strip() for p in text.split("|") if p.strip()] if multi_slot_view and "|" in text else [text.strip()]
    return [
        TextSlot(
            text=part,
            clean_text=part,
            scope=concrete_scope,
            file="synth_view",
            line=idx + 1,
            col=1,
            parser=parser_kind,
            paired_title=paired_title,
        )
        for idx, part in enumerate(parts)
        if part
    ]


def _describe_single_cond(cond: CompiledCondition) -> str:
    if cond.spec.tree is not None:
        return f"tree `{cond.spec.tree}`"
    if cond.spec.not_tree is not None:
        return f"not_tree `{cond.spec.not_tree}`"
    return f"metric `{cond.spec.metric}`"


def _diagnose_bad_miss(
    engine: OccamEngine,
    crule: CompiledRule,
    bad_slots: list[TextSlot],
) -> str:
    full_text = " | ".join(s.clean_text for s in bad_slots)
    low = full_text.lower()
    for allowed in crule.allow_lower:
        if allowed in low:
            return f"Suppressed by allow-list substring {allowed!r}; remove {allowed!r}."

    from collections import Counter

    docs = list(engine.nlp.pipe(s.clean_text for s in bad_slots))
    paired_doc = engine.nlp(bad_slots[0].paired_title) if bad_slots and bad_slots[0].paired_title else None
    v_lemmas: Counter[str] = Counter()
    v_words: Counter[str] = Counter()
    for doc in docs:
        for tok in doc:
            if not tok.is_punct and not tok.is_space:
                v_lemmas[tok.lemma_.lower()] += 1
                v_words[tok.lower_] += 1

    lines: list[str] = []
    referenced_metrics: set[str] = set()
    after_cond_specs = (
        [*crule.spec.after.all, *crule.spec.after.any]
        if isinstance(crule.spec.after, AfterSpec)
        else []
    )
    for c in [*crule.spec.all, *crule.spec.any, *after_cond_specs]:
        if c.metric:
            m_names, _ = extract_metric_references(c.metric)
            referenced_metrics.update(m_names)

    for slot, doc in zip(bad_slots, docs):
        is_multi_sent_rule = crule.spec.min_consecutive >= 2 or crule.spec.after is not None
        units = (
            [doc[:]]
            if not is_multi_sent_rule and (crule.spec.level == "slot" or slot.scope.startswith("ui."))
            else [s for s in doc.sents if s.text.strip()]
        )
        if crule.spec.min_consecutive >= 2 and len(units) < crule.spec.min_consecutive:
            lines.append(
                f"  [FAIL] Sequence length: found {len(units)} sentence(s), but `min_consecutive: {crule.spec.min_consecutive}` "
                f"requires {crule.spec.min_consecutive}+ period-separated sentences on the same line."
            )
        if crule.spec.after is not None and len(units) < 2:
            lines.append(
                f"  [FAIL] Sequence length: found {len(units)} sentence(s), but `after` requires 2 adjacent "
                f"period-separated sentences ('Setup sentence. Payoff sentence.') on the same line."
            )
        for u_idx, unit in enumerate(units, start=1):
            metrics = compute_span_metrics(
                unit,
                paired_title_doc=paired_doc,
                view_lemma_counts=v_lemmas,
                view_word_counts=v_words,
            )
            lines.append(f"  Unit #{u_idx}: {unit.text.strip()!r}")
            if crule.after_all_conds or crule.after_any_conds:
                for cond in crule.after_all_conds:
                    ok, snip = cond.evaluate(unit, metrics)
                    mark = "PASS" if ok else "FAIL"
                    extra = f" (matched {snip!r})" if snip else ""
                    lines.append(f"    [{mark}] after-required {_describe_single_cond(cond)}{extra}")
                for cond in crule.after_any_conds:
                    ok, snip = cond.evaluate(unit, metrics)
                    mark = "PASS" if ok else "FAIL"
                    extra = f" (matched {snip!r})" if snip else ""
                    lines.append(f"    [{mark}] after-option {_describe_single_cond(cond)}{extra}")
            for cond in crule.all_conds:
                ok, snip = cond.evaluate(unit, metrics)
                mark = "PASS" if ok else "FAIL"
                extra = f" (matched {snip!r})" if snip else ""
                lines.append(f"    [{mark}] required {_describe_single_cond(cond)}{extra}")
            if crule.any_conds:
                for cond in crule.any_conds:
                    ok, snip = cond.evaluate(unit, metrics)
                    mark = "PASS" if ok else "FAIL"
                    extra = f" (matched {snip!r})" if snip else ""
                    lines.append(f"    [{mark}] option {_describe_single_cond(cond)}{extra}")

            shown_keys = sorted(referenced_metrics | {"words", "clauses", "finite_verbs"})
            m_summary = ", ".join(f"{k}={metrics[k]}" for k in shown_keys if k in metrics)
            lines.append(f"    Computed metrics: {m_summary}")
            has_tree_cond = any(
                c.spec.tree is not None or c.spec.not_tree is not None
                for c in [*crule.all_conds, *crule.any_conds]
            )
            if has_tree_cond:
                tok_summary = " ".join(
                    f"{t.text}[@{t.lemma_},{t.pos_},{t.tag_},>{t.dep_}<-{t.head.text}]"
                    for t in unit
                    if not t.is_space
                )
                lines.append(f"    spaCy parse: {tok_summary}")
    return "\n".join(lines)


def _build_initial_messages(
    spec: RuleSpec,
    sibling_rules: list[RuleSpec],
    *,
    batch_size: int,
) -> list[dict[str, str]]:
    definition = translate_rule_to_definition(spec)
    needs_title = rule_needs_paired_title(spec)
    multi_view = rule_needs_multi_slot_view(spec)

    other_rules = [r for r in sibling_rules if r.id != spec.id]
    sibling_note = ""
    if other_rules:
        bullets = "\n".join(f"  - [{r.id}]: {r.message}" for r in other_rules[:8])
        sibling_note = (
            "\nClean `good` rewrites MUST also pass these other rules active on the same slot scope:\n"
            + bullets
            + "\n"
        )

    schema_fields = (
        '{"title": "Card Title", "bad": "violating subtitle...", "good": "clean subtitle..."}'
        if needs_title
        else '{"bad": "Every item A | Every item B | Every item C", "good": "Item A | Item B | Item C"}'
        if multi_view
        else '{"bad": "violating text...", "good": "clean razor rewrite..."}'
    )

    extra_instructions = ""
    if needs_title:
        extra_instructions = (
            "\n- Include a realistic UI card `title` (2-4 words). `bad` MUST repeat at least one content word/lemma "
            "from `title` (without adding finite verbs), and `good` MUST be a concise noun phrase with ZERO words overlapping `title` and ZERO verbs."
        )
    elif multi_view:
        extra_instructions = (
            "\n- Separate 3 short UI card strings with ` | ` so all 3 slots belong to the same UI view and trigger the view-wide count on `bad`, while `good` removes the repeated word across all 3 slots."
        )
    elif spec.scope and spec.scope[0] == "prose.heading":
        extra_instructions = (
            "\n- Both `bad` and `good` are bare heading titles (do NOT prefix with `#` or `##`). "
            "`good` should be 1-3 crisp standalone nouns."
        )
    elif any(c.metric and "finite_verbs == 0" in c.metric for c in spec.all):
        extra_instructions = (
            "\n- `bad` MUST be a verbless noun-phrase fragment (ZERO conjugated verbs — do NOT append a main verb like 'is', 'show', or 'operated')."
        )

    system_msg = (
        "You are a linguistic test-case synthesizer for Occam, a deterministic spaCy dependency-tree linter. "
        "Given the exact compiled definition of a rule, write natural, realistic examples (about software, systems, ML papers, or product UI) "
        "where `bad` inevitably triggers the target rule and `good` is the crisp rewrite that triggers zero rules. "
        "Respond with valid JSON only."
    )

    user_msg = (
        f"Here is the full expanded rule definition compiled from YAML:\n\n"
        f"{definition}\n"
        f"{sibling_note}\n"
        f"Generate {batch_size} distinct, natural candidate pairs.{extra_instructions}\n"
        f"Return ONLY a JSON object in this exact shape:\n"
        f'{{"candidates": [{schema_fields}]}}'
    )
    return [
        {"role": "system", "content": system_msg},
        {"role": "user", "content": user_msg},
    ]


def synthesize_for_rule(
    engine: OccamEngine,
    spec: RuleSpec,
    chat_fn: ChatCallable,
    *,
    count: int = 1,
    max_attempts: int = 6,
    sibling_compiled_rules: list[CompiledRule] | None = None,
) -> list[SynthesizedExample]:
    concrete_scope, parser_kind, _ = resolve_canonical_slot_kind(spec)
    target_crule = CompiledRule(spec, engine.nlp.vocab)

    if sibling_compiled_rules is not None:
        scope_rules = [r for r in sibling_compiled_rules if r.matches_scope(concrete_scope)]
    else:
        parser_rules = engine.rules_for_parser(parser_kind)  # type: ignore[arg-type]
        scope_rules = [r for r in parser_rules if r.matches_scope(concrete_scope)]
    if all(r.spec.id != spec.id for r in scope_rules):
        scope_rules = [target_crule, *scope_rules]

    needs_title = rule_needs_paired_title(spec)
    multi_view = rule_needs_multi_slot_view(spec)
    batch_size = max(2, count + 1)

    base_messages = _build_initial_messages(
        spec,
        [r.spec for r in scope_rules],
        batch_size=batch_size,
    )
    messages = list(base_messages)

    verified: list[SynthesizedExample] = []
    seen_bad: set[str] = set()
    last_diagnostics: list[str] = []

    for attempt in range(1, max_attempts + 1):
        temp = min(0.8, 0.25 + 0.15 * (attempt - 1))
        raw_reply = chat_fn(messages, temp)
        candidates = _extract_json_candidates(raw_reply)

        attempt_failures: list[str] = []

        if not candidates:
            attempt_failures.append(
                "Response was not valid JSON with `candidates` containing non-empty `bad` and `good` strings."
            )

        for cand in candidates:
            bad_txt = cand["bad"].lstrip("#").strip() if concrete_scope == "prose.heading" else cand["bad"]
            good_txt = cand["good"].lstrip("#").strip() if concrete_scope == "prose.heading" else cand["good"]
            paired_title = cand.get("title") if needs_title else None

            if needs_title and not paired_title:
                attempt_failures.append(f"Candidate {bad_txt!r} omitted required `title` field.")
                continue

            norm_key = bad_txt.lower()
            if norm_key in seen_bad:
                continue

            bad_slots = _build_slots_for_text(
                bad_txt,
                concrete_scope=concrete_scope,
                parser_kind=parser_kind,
                paired_title=paired_title,
                multi_slot_view=multi_view,
            )
            good_slots = _build_slots_for_text(
                good_txt,
                concrete_scope=concrete_scope,
                parser_kind=parser_kind,
                paired_title=paired_title,
                multi_slot_view=multi_view,
            )
            if not bad_slots or not good_slots:
                continue

            bad_findings = engine.check_slots(bad_slots, override_rules=[target_crule])
            target_hits = [f for f in bad_findings if f.rule_id == spec.id]

            good_findings = engine.check_slots(good_slots, override_rules=scope_rules)

            if target_hits and not good_findings:
                seen_bad.add(norm_key)
                verified.append(
                    SynthesizedExample(
                        rule_id=spec.id,
                        scope=concrete_scope,
                        parser=parser_kind,
                        bad=bad_txt,
                        good=good_txt,
                        matched_text=target_hits[0].matched_text,
                        verified=True,
                        attempts=attempt,
                        paired_title=paired_title,
                    )
                )
                if len(verified) >= count:
                    return verified
                continue

            # Build exact compiler feedback for why this candidate failed
            diag_parts = [f"Candidate failed verification: bad={bad_txt!r} | good={good_txt!r}"]
            if not target_hits:
                diag_parts.append(f"  1) `bad` DID NOT trigger `{spec.id}`:")
                diag_parts.append(_diagnose_bad_miss(engine, target_crule, bad_slots))
            if good_findings:
                diag_parts.append("  2) `good` WAS NOT CLEAN — it triggered:")
                for gf in good_findings:
                    diag_parts.append(
                        f"    - [{gf.rule_id}] matched {gf.matched_text!r}: {gf.message} (fix: {gf.fix})"
                    )
            attempt_failures.append("\n".join(diag_parts))

        last_diagnostics = attempt_failures[:2]
        still_needed = count - len(verified)
        feedback = "\n\n".join(last_diagnostics)
        messages = [
            *base_messages,
            {"role": "assistant", "content": raw_reply},
            {
                "role": "user",
                "content": (
                    f"Occam's spaCy verifier rejected the candidates above. Exact parse & metric diagnostics:\n\n"
                    f"{feedback}\n\n"
                    f"Fix the exact failed condition(s) above (overshoot word/item thresholds comfortably so you aren't short by 1 token) "
                    f"and return {max(2, still_needed + 1)} new JSON candidates in `{{\"candidates\": [...]}}`."
                ),
            },
        ]

    detail = "\n".join(last_diagnostics) if last_diagnostics else "No valid candidates produced."
    raise SynthError(
        f"Could not verify {count} example(s) for {spec.id!r} after {max_attempts} attempts "
        f"(got {len(verified)}).\nLast diagnostic:\n{detail}"
    )


def select_rules_for_synth(
    engine: OccamEngine,
    selectors: list[str] | None = None,
    rule_paths: list[Path] | None = None,
) -> tuple[list[RuleSpec], list[CompiledRule]]:
    """Collect target RuleSpecs matching optional ID/glob selectors plus all compiled context rules."""
    from occam.engine import load_rules

    all_compiled: list[CompiledRule] = []
    seen_ids: set[str] = set()

    if rule_paths:
        specs = load_rules(rule_paths)
        all_compiled = [CompiledRule(s, engine.nlp.vocab) for s in specs]
    else:
        specs = []
        for pkind in engine.config.parsers:
            for crule in engine.rules_for_parser(pkind):  # type: ignore[arg-type]
                if crule.spec.id not in seen_ids:
                    seen_ids.add(crule.spec.id)
                    all_compiled.append(crule)
                    specs.append(crule.spec)

    if not selectors:
        return specs, all_compiled

    matched: list[RuleSpec] = []
    for spec in specs:
        if any(
            spec.id == sel or fnmatch(spec.id, sel) or spec.id.endswith(f".{sel}")
            for sel in selectors
        ):
            matched.append(spec)
    return matched, all_compiled


# ---------------------------------------------------------------------------
# 4. Persistent `examples.yaml` Storage, Rule Hashing, and Cache Verification
# ---------------------------------------------------------------------------


def compute_rule_hash(spec: RuleSpec) -> str:
    payload: dict[str, Any] = {
        "id": spec.id,
        "scope": list(spec.scope),
        "level": spec.level,
        "once_per_file": spec.once_per_file,
        "all": [{"tree": c.tree, "not_tree": c.not_tree, "metric": c.metric} for c in spec.all],
        "any": [{"tree": c.tree, "not_tree": c.not_tree, "metric": c.metric} for c in spec.any],
        "allow": list(spec.allow),
    }
    if spec.min_consecutive != 1:
        payload["min_consecutive"] = spec.min_consecutive
    if spec.after is not None:
        if isinstance(spec.after, str):
            payload["after"] = spec.after
        else:
            payload["after"] = {
                "all": [{"tree": c.tree, "not_tree": c.not_tree, "metric": c.metric} for c in spec.after.all],
                "any": [{"tree": c.tree, "not_tree": c.not_tree, "metric": c.metric} for c in spec.after.any],
            }
    encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
    return hashlib.sha1(encoded).hexdigest()[:12]


def resolve_examples_output_path(spec: RuleSpec, explicit_output: Path | None = None) -> Path:
    if explicit_output is not None:
        return explicit_output.resolve()
    if spec._source_file is not None:
        return examples_sidecar_for_rule_file(spec._source_file)
    return default_rules_dir() / "examples.yaml"


def verify_example_pair(
    engine: OccamEngine,
    spec: RuleSpec,
    bad_txt: str,
    good_txt: str,
    *,
    paired_title: str | None = None,
    sibling_compiled_rules: list[CompiledRule] | None = None,
) -> str | None:
    """Return `matched_text` if `bad_txt` fires `spec.id` and `good_txt` fires 0 rules, else None."""
    concrete_scope, parser_kind, _ = resolve_canonical_slot_kind(spec)
    target_crule = CompiledRule(spec, engine.nlp.vocab)

    if sibling_compiled_rules is not None:
        scope_rules = [r for r in sibling_compiled_rules if r.matches_scope(concrete_scope)]
    else:
        parser_rules = engine.rules_for_parser(parser_kind)  # type: ignore[arg-type]
        scope_rules = [r for r in parser_rules if r.matches_scope(concrete_scope)]
    if all(r.spec.id != spec.id for r in scope_rules):
        scope_rules = [target_crule, *scope_rules]

    multi_view = rule_needs_multi_slot_view(spec)
    bad_slots = _build_slots_for_text(
        bad_txt,
        concrete_scope=concrete_scope,
        parser_kind=parser_kind,
        paired_title=paired_title,
        multi_slot_view=multi_view,
    )
    good_slots = _build_slots_for_text(
        good_txt,
        concrete_scope=concrete_scope,
        parser_kind=parser_kind,
        paired_title=paired_title,
        multi_slot_view=multi_view,
    )
    if not bad_slots or not good_slots:
        return None

    bad_findings = engine.check_slots(bad_slots, override_rules=[target_crule])
    target_hits = [f for f in bad_findings if f.rule_id == spec.id]
    if not target_hits:
        return None

    good_findings = engine.check_slots(good_slots, override_rules=scope_rules)
    if good_findings:
        return None

    return target_hits[0].matched_text


def get_valid_cached_examples(
    engine: OccamEngine,
    spec: RuleSpec,
    *,
    count: int = 1,
    sibling_compiled_rules: list[CompiledRule] | None = None,
    output_path: Path | None = None,
) -> list[SynthesizedExample] | None:
    target_file = resolve_examples_output_path(spec, output_path)
    if not target_file.is_file():
        return None
    try:
        raw = yaml.safe_load(target_file.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return None
    if not isinstance(raw, dict):
        return None
    examples_map = raw.get("examples")
    if not isinstance(examples_map, dict):
        return None
    entry = examples_map.get(spec.id)
    if not isinstance(entry, dict) or entry.get("rule_hash") != compute_rule_hash(spec):
        return None
    items = entry.get("items")
    if not isinstance(items, list) or len(items) < count:
        return None

    concrete_scope, parser_kind, _ = resolve_canonical_slot_kind(spec)
    verified: list[SynthesizedExample] = []
    for item in items[:count]:
        if not isinstance(item, dict):
            return None
        bad = str(item.get("bad") or "").strip()
        good = str(item.get("good") or "").strip()
        title = str(item.get("title") or item.get("paired_title") or "").strip() or None
        if not bad or not good:
            return None
        matched = verify_example_pair(
            engine,
            spec,
            bad,
            good,
            paired_title=title,
            sibling_compiled_rules=sibling_compiled_rules,
        )
        if matched is None:
            return None
        verified.append(
            SynthesizedExample(
                rule_id=spec.id,
                scope=concrete_scope,
                parser=parser_kind,
                bad=bad,
                good=good,
                matched_text=matched,
                verified=True,
                attempts=0,
                paired_title=title,
            )
        )
    return verified


def save_rule_examples(
    spec: RuleSpec,
    examples: list[SynthesizedExample],
    output_path: Path | None = None,
) -> Path:
    target_file = resolve_examples_output_path(spec, output_path)
    target_file.parent.mkdir(parents=True, exist_ok=True)

    existing_examples: dict[str, Any] = {}
    if target_file.is_file():
        try:
            loaded = yaml.safe_load(target_file.read_text(encoding="utf-8")) or {}
            if isinstance(loaded, dict) and isinstance(loaded.get("examples"), dict):
                existing_examples = dict(loaded["examples"])
        except (OSError, yaml.YAMLError):
            existing_examples = {}

    serialized_items: list[dict[str, str]] = []
    for ex in examples:
        rec: dict[str, str] = {}
        if ex.paired_title:
            rec["title"] = ex.paired_title
        rec["bad"] = ex.bad
        rec["good"] = ex.good
        rec["matched_text"] = ex.matched_text
        serialized_items.append(rec)

    existing_examples[spec.id] = {
        "rule_hash": compute_rule_hash(spec),
        "items": serialized_items,
    }

    header = (
        "# Auto-generated and engine-verified by `occam synth`.\n"
        "# Loaded automatically by `occam rules` and `occam check`.\n\n"
    )
    body = yaml.safe_dump(
        {"examples": existing_examples},
        sort_keys=False,
        allow_unicode=True,
        width=100,
    )
    tmp = target_file.parent / f".{target_file.name}.{os.getpid()}.tmp"
    tmp.write_text(header + body, encoding="utf-8")
    os.replace(tmp, target_file)
    return target_file

