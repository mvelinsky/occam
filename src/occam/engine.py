"""Rule loader, occam.yaml parser routing, and spaCy execution engine."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path
import re
from typing import Any, Literal

from pydantic import BaseModel, Field, PrivateAttr, model_validator
import spacy
from spacy.matcher import DependencyMatcher
import yaml

from occam.config import (
    OccamConfig,
    ParserKind,
    is_rule_disabled,
    load_config,
    occam_root_dir,
    resolve_rule_path,
)
from occam.dsl import compile_tree_dsl
from occam.extract import TextSlot, extract_with_parser
from occam.metrics import compute_span_metrics, eval_metric_expr
from occam.models import ensure_spacy_model, find_installed_model, register_model_cache_path


class ConditionSpec(BaseModel):
    tree: str | None = None
    metric: str | None = None
    not_tree: str | None = None

    @model_validator(mode="after")
    def _check_one(self) -> "ConditionSpec":
        provided = [x for x in (self.tree, self.metric, self.not_tree) if x is not None]
        if len(provided) != 1:
            raise ValueError("Each condition item must define exactly one of: tree, metric, not_tree")
        return self


class RuleExampleSpec(BaseModel):
    bad: str
    good: str
    matched_text: str | None = None
    paired_title: str | None = None

    def to_brief_dict(self) -> dict[str, str]:
        out = {"bad": self.bad, "good": self.good}
        if self.matched_text:
            out["matched_text"] = self.matched_text
        if self.paired_title:
            out["paired_title"] = self.paired_title
        return out


class AfterSpec(BaseModel):
    tree: str | None = None
    not_tree: str | None = None
    metric: str | None = None
    any: list[ConditionSpec] = Field(default_factory=list)
    all: list[ConditionSpec] = Field(default_factory=list)

    @model_validator(mode="after")
    def _normalize_conditions(self) -> "AfterSpec":
        if self.tree is not None:
            self.all.append(ConditionSpec(tree=self.tree))
            self.tree = None
        if self.not_tree is not None:
            self.all.append(ConditionSpec(not_tree=self.not_tree))
            self.not_tree = None
        if self.metric is not None:
            self.all.append(ConditionSpec(metric=self.metric))
            self.metric = None
        if not self.all and not self.any:
            raise ValueError("`after` block must specify tree, not_tree, metric, any, or all")
        return self


class RuleSpec(BaseModel):
    id: str
    scope: list[str] = Field(default_factory=lambda: ["prose.*"])
    severity: Literal["error", "warning", "info"] = "warning"
    level: Literal["sentence", "slot"] = "sentence"
    once_per_file: bool = False
    min_consecutive: int = Field(default=1, ge=1)
    after: str | AfterSpec | None = None
    tree: str | None = None
    not_tree: str | None = None
    metric: str | None = None
    any: list[ConditionSpec] = Field(default_factory=list)
    all: list[ConditionSpec] = Field(default_factory=list)
    allow: list[str] = Field(default_factory=list)
    message: str
    fix: str | None = None
    examples: list[RuleExampleSpec] = Field(default_factory=list)
    _source_file: Path | None = PrivateAttr(default=None)

    @model_validator(mode="after")
    def _normalize_conditions(self) -> "RuleSpec":
        if self.tree is not None:
            self.all.append(ConditionSpec(tree=self.tree))
            self.tree = None
        if self.not_tree is not None:
            self.all.append(ConditionSpec(not_tree=self.not_tree))
            self.not_tree = None
        if self.metric is not None:
            self.all.append(ConditionSpec(metric=self.metric))
            self.metric = None
        if not self.all and not self.any:
            raise ValueError(f"Rule {self.id!r} must specify tree, metric, any, or all")
        if self.min_consecutive > 1 and self.after is not None:
            raise ValueError(f"Rule {self.id!r} cannot combine min_consecutive > 1 with after")
        if self.level == "slot" and (self.min_consecutive > 1 or self.after is not None):
            raise ValueError(f"Rule {self.id!r} cannot combine level='slot' with min_consecutive or after")
        if isinstance(self.after, str):
            self.after = self.after.strip()
            if not self.after:
                raise ValueError(f"Rule {self.id!r} has empty `after` rule ID")
        return self


class RuleFileSpec(BaseModel):
    rules: list[RuleSpec]


@dataclass
class Finding:
    rule_id: str
    severity: str
    file: str
    line: int
    col: int
    scope: str
    parser: str
    message: str
    fix: str | None
    matched_text: str
    context_text: str
    example: dict[str, str] | None = None


class CompiledCondition:
    def __init__(self, spec: ConditionSpec, nlp_vocab: Any, key_prefix: str) -> None:
        self.spec = spec
        self.matcher: DependencyMatcher | None = None
        self.negated = False
        if spec.tree is not None or spec.not_tree is not None:
            expr = spec.tree if spec.tree is not None else spec.not_tree
            assert expr is not None
            self.negated = spec.not_tree is not None
            pattern = compile_tree_dsl(expr)
            self.matcher = DependencyMatcher(nlp_vocab)
            self.matcher.add(key_prefix, [pattern])

    def evaluate(self, span: Any, metrics: dict[str, Any]) -> tuple[bool, str | None]:
        if self.matcher is not None:
            doc = span.as_doc()
            matches = self.matcher(doc)
            if self.negated:
                return (len(matches) == 0, None)
            if not matches:
                return (False, None)
            _, token_ids = matches[0]
            lo, hi = min(token_ids), max(token_ids)
            if hi - lo <= 6:
                snippet = doc[lo : hi + 1].text
            else:
                snippet = " … ".join(doc[idx].text for idx in sorted(set(token_ids)))
            return (True, snippet)

        assert self.spec.metric is not None
        ok = eval_metric_expr(self.spec.metric, metrics)
        return (ok, None)


def _eval_condition_lists(
    all_conds: list[CompiledCondition],
    any_conds: list[CompiledCondition],
    unit: Any,
    metrics: dict[str, Any],
) -> tuple[bool, str | None]:
    snippets: list[str] = []
    for cond in all_conds:
        matched, snip = cond.evaluate(unit, metrics)
        if not matched:
            return (False, None)
        if snip:
            snippets.append(snip)

    if any_conds:
        ok_any = False
        for cond in any_conds:
            matched, snip = cond.evaluate(unit, metrics)
            if matched:
                ok_any = True
                if snip:
                    snippets.append(snip)
                break
        if not ok_any:
            return (False, None)

    return (True, snippets[0] if snippets else unit.text.strip())


class CompiledRule:
    def __init__(self, spec: RuleSpec, nlp_vocab: Any) -> None:
        self.spec = spec
        self.all_conds = [
            CompiledCondition(c, nlp_vocab, f"{spec.id}_all_{i}")
            for i, c in enumerate(spec.all)
        ]
        self.any_conds = [
            CompiledCondition(c, nlp_vocab, f"{spec.id}_any_{i}")
            for i, c in enumerate(spec.any)
        ]
        self.after_rule_id: str | None = spec.after if isinstance(spec.after, str) else None
        self.after_all_conds = (
            [CompiledCondition(c, nlp_vocab, f"{spec.id}_after_all_{i}") for i, c in enumerate(spec.after.all)]
            if isinstance(spec.after, AfterSpec)
            else []
        )
        self.after_any_conds = (
            [CompiledCondition(c, nlp_vocab, f"{spec.id}_after_any_{i}") for i, c in enumerate(spec.after.any)]
            if isinstance(spec.after, AfterSpec)
            else []
        )
        self.allow_lower = [a.lower() for a in spec.allow]

    def matches_scope(self, slot_scope: str) -> bool:
        return any(fnmatch(slot_scope, pat) for pat in self.spec.scope)

    def is_allowed(self, text: str) -> bool:
        if not self.allow_lower:
            return False
        low = text.lower()
        return any(allowed in low for allowed in self.allow_lower)

    def evaluate_unit(self, unit: Any, metrics: dict[str, Any]) -> tuple[bool, str | None]:
        return _eval_condition_lists(self.all_conds, self.any_conds, unit, metrics)

    def evaluate_after_unit(self, unit: Any, metrics: dict[str, Any]) -> tuple[bool, str | None]:
        return _eval_condition_lists(self.after_all_conds, self.after_any_conds, unit, metrics)


def resolve_spacy_model_name(preferred: str | None = None) -> str:
    found = find_installed_model(preferred)
    if found is not None:
        return found
    if preferred and preferred != "auto":
        return preferred
    return "en_core_web_sm"


def load_spacy_model(preferred: str | None = None) -> Any:
    register_model_cache_path()
    is_auto = preferred is None or preferred == "auto"
    candidates = ["en_core_web_trf", "en_core_web_md", "en_core_web_sm"] if is_auto else [preferred]
    for name in candidates:
        try:
            return spacy.load(name, exclude=["ner"])
        except (OSError, ImportError, ValueError):
            if not is_auto and name == "en_core_web_trf":
                try:
                    import spacy_transformers  # noqa: F401
                except ImportError as exc:
                    raise RuntimeError(
                        'en_core_web_trf requires spacy-transformers. Install with: uv tool install "occam-lint[trf]"'
                    ) from exc
            continue

    downloaded = ensure_spacy_model(preferred)
    return spacy.load(downloaded, exclude=["ner"])


def default_rules_dir() -> Path:
    return occam_root_dir() / "rules"


def is_examples_sidecar(path: Path) -> bool:
    return path.name == "examples.yaml" or path.name.endswith(".examples.yaml")


def examples_sidecar_for_rule_file(rule_file: Path) -> Path:
    return rule_file.resolve().parent / "examples.yaml"


def load_examples_sidecar(sidecar_path: Path) -> dict[str, list[RuleExampleSpec]]:
    if not sidecar_path.is_file():
        return {}
    raw = yaml.safe_load(sidecar_path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        return {}
    entries = raw.get("examples", raw)
    if not isinstance(entries, dict):
        return {}
    out: dict[str, list[RuleExampleSpec]] = {}
    for rule_id, val in entries.items():
        items_raw = val.get("items") if isinstance(val, dict) else val
        if not isinstance(items_raw, list):
            continue
        parsed_items: list[RuleExampleSpec] = []
        for item in items_raw:
            if isinstance(item, dict) and item.get("bad") and item.get("good"):
                parsed_items.append(
                    RuleExampleSpec(
                        bad=str(item["bad"]),
                        good=str(item["good"]),
                        matched_text=str(item["matched_text"]) if item.get("matched_text") else None,
                        paired_title=str(item.get("title") or item.get("paired_title"))
                        if (item.get("title") or item.get("paired_title"))
                        else None,
                    )
                )
        if parsed_items:
            out[str(rule_id)] = parsed_items
    return out


def _load_single_rule_yaml(yaml_file: Path, sidecar_cache: dict[Path, dict[str, list[RuleExampleSpec]]]) -> list[RuleSpec]:
    resolved = yaml_file.resolve()
    raw = yaml.safe_load(resolved.read_text(encoding="utf-8")) or {}
    parsed = RuleFileSpec.model_validate(raw if isinstance(raw, dict) else {"rules": raw})
    sidecar = examples_sidecar_for_rule_file(resolved)
    if sidecar not in sidecar_cache:
        sidecar_cache[sidecar] = load_examples_sidecar(sidecar)
    sidecar_map = sidecar_cache[sidecar]
    for spec in parsed.rules:
        spec._source_file = resolved
        if not spec.examples and spec.id in sidecar_map:
            spec.examples = list(sidecar_map[spec.id])
    return parsed.rules


def load_rule_file(path: Path) -> list[RuleSpec]:
    specs: list[RuleSpec] = []
    sidecar_cache: dict[Path, dict[str, list[RuleExampleSpec]]] = {}
    if path.is_dir():
        for child in sorted(path.glob("*.yaml")):
            if is_examples_sidecar(child):
                continue
            specs.extend(_load_single_rule_yaml(child, sidecar_cache))
    elif not is_examples_sidecar(path):
        specs.extend(_load_single_rule_yaml(path, sidecar_cache))
    return specs


def load_rules(rule_paths: list[Path] | None = None) -> list[RuleSpec]:
    paths = (
        rule_paths
        if rule_paths
        else [p for p in sorted(default_rules_dir().glob("*.yaml")) if not is_examples_sidecar(p)]
    )
    specs: list[RuleSpec] = []
    seen_ids: set[str] = set()
    for p in paths:
        for spec in load_rule_file(p):
            if spec.id not in seen_ids:
                specs.append(spec)
                seen_ids.add(spec.id)
    return specs


_HEADING_SCOPES: frozenset[str] = frozenset({"prose.heading", "ui.title", "ui.heading"})
_UPPER_ACRONYMS: frozenset[str] = frozenset({
    "AI", "API", "AST", "AWS", "CD", "CGI", "CI", "CLI", "CPU", "CSS", "CSV",
    "DB", "DNS", "DOM", "DSL", "FAQ", "GCP", "GPU", "HTML", "HTTP", "HTTPS",
    "ID", "IDE", "IO", "IP", "JSON", "JSX", "JWT", "KGB", "KPI", "LLM", "MD",
    "OK", "ORM", "OS", "PDF", "PR", "RAM", "REST", "RGB", "RPC", "SDK", "SLA",
    "SQL", "SSH", "SSL", "SSO", "SSR", "SVG", "TCP", "TLS", "TSX", "UDP", "UI",
    "URI", "URL", "USB", "UTC", "UUID", "UX", "VM", "VPC", "WASM", "XML", "YAML",
})
_ALPHA_RUN_RE = re.compile(r"[A-Za-z]+")


def normalize_all_caps_for_nlp(text: str) -> str:
    """Sentence-case screaming ALL-CAPS display strings while preserving exact char offsets."""
    alpha_runs = _ALPHA_RUN_RE.findall(text)
    multi = [w for w in alpha_runs if len(w) >= 2]
    if len(multi) < 2 or not all(w.isupper() for w in alpha_runs):
        return text

    chars = list(text)
    sent_start = True
    pos = 0
    n = len(text)
    while pos < n:
        m = _ALPHA_RUN_RE.search(text, pos)
        if m is None:
            break
        between = text[pos : m.start()]
        if any(ch in ".!?:;\n" for ch in between):
            sent_start = True
        word = m.group(0)
        if word == "I" or word in _UPPER_ACRONYMS:
            replacement = word
        elif sent_start:
            replacement = word[0] + word[1:].lower()
        else:
            replacement = word.lower()
        if len(replacement) == len(word):
            chars[m.start() : m.end()] = list(replacement)
        sent_start = False
        pos = m.end()

    out = "".join(chars)
    return out if len(out) == len(text) else text


def _restore_orig_case(snippet: str, norm_src: str, orig_src: str) -> str:
    if norm_src == orig_src or not snippet:
        return snippet
    idx = norm_src.find(snippet)
    if idx != -1:
        return orig_src[idx : idx + len(snippet)]
    if " … " in snippet:
        cursor = 0
        restored: list[str] = []
        for part in snippet.split(" … "):
            p_idx = norm_src.find(part, cursor)
            if p_idx != -1:
                restored.append(orig_src[p_idx : p_idx + len(part)])
                cursor = p_idx + len(part)
            else:
                restored.append(part)
        return " … ".join(restored)
    return snippet


_NON_PROSE_SECTION_SCOPES = frozenset({"ui.kpi", "ui.stat", "ui.badge", "ui.button", "ui.label"})


def _compute_slot_section_words(slots: list[TextSlot], word_counts: list[int]) -> list[int]:
    n = len(slots)
    out = [0] * n
    for i, slot in enumerate(slots):
        if slot.scope not in _HEADING_SCOPES:
            continue
        has_level = "level" in slot.meta
        cur_level = int(slot.meta["level"]) if has_level else 0
        total = 0
        for j in range(i + 1, n):
            other = slots[j]
            if other.file != slot.file:
                break
            if has_level:
                if other.scope in _HEADING_SCOPES and (
                    "level" not in other.meta or int(other.meta["level"]) <= cur_level
                ):
                    break
                if other.scope not in _HEADING_SCOPES and other.scope not in _NON_PROSE_SECTION_SCOPES:
                    total += word_counts[j]
            else:
                if other.scope in _HEADING_SCOPES:
                    break
                if other.scope not in _NON_PROSE_SECTION_SCOPES:
                    total += word_counts[j]
        out[i] = total
    return out


def spec_matches_parser(spec: RuleSpec, parser_kind: ParserKind) -> bool:
    """Return True if at least one scope pattern on `spec` can match slots from `parser_kind`."""
    prefix = "ui." if parser_kind == "ui" else "prose."
    for pat in spec.scope:
        if pat in {"*", "*.*"} or pat.startswith(prefix):
            return True
    return False


RuleCache = dict[Path, tuple[tuple[int, int, int, int], list[CompiledRule]]]


class OccamEngine:
    def __init__(
        self,
        model_name: str | None = None,
        rule_paths: list[Path] | None = None,
        config_path: Path | None = None,
        start_dir: Path | None = None,
        nlp: Any | None = None,
        rule_cache: RuleCache | None = None,
    ) -> None:
        self.explicit_config_path = config_path
        self.config, self.config_file = load_config(config_path, start_dir=start_dir)
        effective_model = model_name or self.config.model
        self.nlp = nlp if nlp is not None else load_spacy_model(effective_model)
        self.explicit_rule_paths = rule_paths

        # Cache compiled rules by resolved file path + (mtime_ns, size) so edits hot-reload
        self._file_cache: RuleCache = rule_cache if rule_cache is not None else {}

    def _compile_file(self, path: Path) -> list[CompiledRule]:
        resolved = path.resolve()
        st = resolved.stat()
        sidecar = examples_sidecar_for_rule_file(resolved)
        if sidecar.is_file():
            sc_st = sidecar.stat()
            sig = (st.st_mtime_ns, st.st_size, sc_st.st_mtime_ns, sc_st.st_size)
        else:
            sig = (st.st_mtime_ns, st.st_size, 0, 0)
        cached = self._file_cache.get(resolved)
        if cached is not None and cached[0] == sig:
            return cached[1]
        specs = load_rule_file(resolved)
        compiled = [CompiledRule(s, self.nlp.vocab) for s in specs]
        self._file_cache[resolved] = (sig, compiled)
        return compiled

    def _compile_explicit_rules(self, rule_paths: list[Path]) -> list[CompiledRule]:
        compiled: list[CompiledRule] = []
        seen_ids: set[str] = set()
        for p in rule_paths:
            files = [c for c in sorted(p.glob("*.yaml")) if not is_examples_sidecar(c)] if p.is_dir() else [p]
            for f in files:
                if is_examples_sidecar(f):
                    continue
                for crule in self._compile_file(f):
                    if crule.spec.id not in seen_ids:
                        compiled.append(crule)
                        seen_ids.add(crule.spec.id)
        return compiled

    def rules_for_parser(self, parser_kind: ParserKind) -> list[CompiledRule]:
        if self.explicit_rule_paths is not None:
            return self._compile_explicit_rules(self.explicit_rule_paths)

        pconf = self.config.parsers.get(parser_kind)
        if pconf is None:
            return []

        disabled = [*self.config.disable, *pconf.disable]
        active: list[CompiledRule] = []
        seen: set[str] = set()
        for raw_path in pconf.rules:
            rpath = resolve_rule_path(raw_path, self.config_file)
            for crule in self._compile_file(rpath):
                if (
                    is_rule_disabled(crule.spec.id, disabled)
                    or crule.spec.id in seen
                    or not spec_matches_parser(crule.spec, parser_kind)
                ):
                    continue
                active.append(crule)
                seen.add(crule.spec.id)
        for raw_inline in self.config.rules:
            spec = RuleSpec.model_validate(raw_inline)
            if (
                is_rule_disabled(spec.id, disabled)
                or spec.id in seen
                or not spec_matches_parser(spec, parser_kind)
            ):
                continue
            active.append(CompiledRule(spec, self.nlp.vocab))
            seen.add(spec.id)
        return active

    def _lookup_after_rule(self, rule_id: str, active_by_id: dict[str, CompiledRule]) -> CompiledRule | None:
        if rule_id in active_by_id:
            return active_by_id[rule_id]
        for pkind in self.config.parsers:
            for crule in self.rules_for_parser(pkind):  # type: ignore[arg-type]
                if crule.spec.id == rule_id:
                    return crule
        for spec in load_rules(self.explicit_rule_paths):
            if spec.id == rule_id:
                return CompiledRule(spec, self.nlp.vocab)
        return None

    def check_slots(
        self,
        slots: list[TextSlot],
        override_rules: list[CompiledRule] | None = None,
    ) -> list[Finding]:
        if not slots:
            return []

        norm_texts = [
            normalize_all_caps_for_nlp(slot.clean_text)
            if (slot.scope in _HEADING_SCOPES or slot.scope.startswith("ui."))
            else slot.clean_text
            for slot in slots
        ]
        docs = list(self.nlp.pipe(norm_texts))
        title_docs: dict[str, Any] = {}
        unique_titles = {s.paired_title for s in slots if s.paired_title}
        if unique_titles:
            ordered = list(unique_titles)
            norm_titles = [normalize_all_caps_for_nlp(t) for t in ordered]
            for t_str, t_doc in zip(ordered, self.nlp.pipe(norm_titles)):
                title_docs[t_str] = t_doc

        file_lemma_counts: dict[str, Counter[str]] = {}
        file_word_counts: dict[str, Counter[str]] = {}
        slot_word_counts: list[int] = []
        for slot, doc in zip(slots, docs):
            lc = file_lemma_counts.setdefault(slot.file, Counter())
            wc = file_word_counts.setdefault(slot.file, Counter())
            w_cnt = 0
            for tok in doc:
                if not tok.is_punct and not tok.is_space:
                    lc[tok.lemma_.lower()] += 1
                    wc[tok.lower_] += 1
                    w_cnt += 1
            slot_word_counts.append(w_cnt)

        slot_sec_words = _compute_slot_section_words(slots, slot_word_counts)

        findings: list[Finding] = []
        fired_once: set[tuple[str, str]] = set()

        for slot_idx, (slot, doc, norm_src) in enumerate(zip(slots, docs, norm_texts)):
            orig_src = slot.clean_text
            sec_words = slot_sec_words[slot_idx]
            sec_has_code = int(slot.meta.get("has_code", 0))
            sec_has_media = int(slot.meta.get("has_media", 0))
            paired_doc = title_docs.get(slot.paired_title) if slot.paired_title else None
            v_lemmas = file_lemma_counts[slot.file]
            v_words = file_word_counts[slot.file]
            active_rules = (
                override_rules
                if override_rules is not None
                else self.rules_for_parser(slot.parser)  # type: ignore[arg-type]
            )
            active_by_id = {r.spec.id: r for r in active_rules}
            sent_cache: list[tuple[Any, dict[str, Any]]] | None = None

            def get_sents_with_metrics() -> list[tuple[Any, dict[str, Any]]]:
                nonlocal sent_cache
                if sent_cache is None:
                    sent_cache = [
                        (
                            s,
                            compute_span_metrics(
                                s,
                                paired_title_doc=paired_doc,
                                view_lemma_counts=v_lemmas,
                                view_word_counts=v_words,
                                section_words=sec_words,
                                section_has_code=sec_has_code,
                                section_has_media=sec_has_media,
                            ),
                        )
                        for s in doc.sents
                        if s.text.strip()
                    ]
                return sent_cache

            def emit_finding(rule: CompiledRule, matched_text: str, context_text: str) -> bool:
                findings.append(
                    Finding(
                        rule_id=rule.spec.id,
                        severity=rule.spec.severity,
                        file=slot.file,
                        line=slot.line,
                        col=slot.col,
                        scope=slot.scope,
                        parser=slot.parser,
                        message=rule.spec.message,
                        fix=rule.spec.fix,
                        matched_text=_restore_orig_case(matched_text, norm_src, orig_src),
                        context_text=_restore_orig_case(context_text, norm_src, orig_src),
                        example=rule.spec.examples[0].to_brief_dict() if rule.spec.examples else None,
                    )
                )
                if rule.spec.once_per_file:
                    fired_once.add((slot.file, rule.spec.id))
                    return True
                return False

            for rule in active_rules:
                if not rule.matches_scope(slot.scope):
                    continue
                if rule.spec.once_per_file and (slot.file, rule.spec.id) in fired_once:
                    continue

                # 1. Consecutive same-rule run (`min_consecutive >= 2`)
                if rule.spec.min_consecutive >= 2:
                    sents_m = get_sents_with_metrics()
                    run_sents: list[Any] = []
                    stopped = False
                    for sent, m in sents_m:
                        if not rule.is_allowed(sent.text) and rule.evaluate_unit(sent, m)[0]:
                            run_sents.append(sent)
                        else:
                            if len(run_sents) >= rule.spec.min_consecutive:
                                combo = doc[run_sents[0].start : run_sents[-1].end].text.strip()
                                if emit_finding(rule, combo, combo):
                                    stopped = True
                                    break
                            run_sents = []
                    if not stopped and len(run_sents) >= rule.spec.min_consecutive:
                        combo = doc[run_sents[0].start : run_sents[-1].end].text.strip()
                        emit_finding(rule, combo, combo)
                    continue

                # 2. Adjacent setup -> payoff sentence pair (`after`)
                if rule.spec.after is not None:
                    sents_m = get_sents_with_metrics()
                    if len(sents_m) < 2:
                        continue
                    ref_rule = (
                        self._lookup_after_rule(rule.after_rule_id, active_by_id)
                        if rule.after_rule_id is not None
                        else None
                    )
                    if rule.after_rule_id is not None and ref_rule is None:
                        continue
                    for idx in range(1, len(sents_m)):
                        prev_s, prev_m = sents_m[idx - 1]
                        curr_s, curr_m = sents_m[idx]
                        if rule.is_allowed(prev_s.text) or rule.is_allowed(curr_s.text):
                            continue
                        if not rule.evaluate_unit(curr_s, curr_m)[0]:
                            continue
                        prev_ok = (
                            (not ref_rule.is_allowed(prev_s.text) and ref_rule.evaluate_unit(prev_s, prev_m)[0])
                            if ref_rule is not None
                            else rule.evaluate_after_unit(prev_s, prev_m)[0]
                        )
                        if prev_ok:
                            combo = doc[prev_s.start : curr_s.end].text.strip()
                            if emit_finding(rule, combo, combo):
                                break
                    continue

                # 3. Standard single-unit evaluation (`sentence` or `slot`)
                if rule.spec.level == "slot" or slot.scope.startswith("ui."):
                    full_span = doc[:]
                    unit_text = full_span.text.strip()
                    if not unit_text or rule.is_allowed(unit_text):
                        continue
                    metrics = compute_span_metrics(
                        full_span,
                        paired_title_doc=paired_doc,
                        view_lemma_counts=v_lemmas,
                        view_word_counts=v_words,
                        section_words=sec_words,
                        section_has_code=sec_has_code,
                        section_has_media=sec_has_media,
                    )
                    ok, highlight = rule.evaluate_unit(full_span, metrics)
                    if ok:
                        emit_finding(rule, highlight or unit_text, unit_text)
                else:
                    for sent, metrics in get_sents_with_metrics():
                        unit_text = sent.text.strip()
                        if rule.is_allowed(unit_text):
                            continue
                        ok, highlight = rule.evaluate_unit(sent, metrics)
                        if ok:
                            if emit_finding(rule, highlight or unit_text, unit_text):
                                break

        return findings

    def extract_path(self, target: Path, base_dir: Path | None = None) -> list[TextSlot]:
        phys_target = target if target.is_absolute() or base_dir is None else (base_dir / target)
        resolved_target = phys_target.resolve()
        search_dir = resolved_target if resolved_target.is_dir() else resolved_target.parent
        self.config, self.config_file = load_config(self.explicit_config_path, start_dir=search_dir)
        ignore_set = set(self.config.ignore)
        files: list[tuple[Path, str]] = []
        is_single_file = phys_target.is_file()
        if is_single_file:
            files.append((phys_target, str(target)))
        elif phys_target.is_dir():
            all_exts: set[str] = set()
            for pconf in self.config.parsers.values():
                for ext in pconf.extensions:
                    clean_ext = ext if ext.startswith(".") else f".{ext}"
                    all_exts.add(clean_ext.lower())
            for ext in sorted(all_exts):
                for phys_child in sorted(phys_target.rglob(f"*{ext}")):
                    rel = phys_child.relative_to(phys_target)
                    if any(part.startswith(".") or part in ignore_set for part in rel.parts):
                        continue
                    files.append((phys_child, str(target / rel)))

        slots: list[TextSlot] = []
        for phys_file, display_file in files:
            route = self.config.parser_for_path(phys_file)
            if route is None:
                continue
            parser_kind, pconf = route
            slots.extend(
                extract_with_parser(
                    phys_file,
                    parser_kind,
                    attribute=pconf.attribute,
                    display_path=display_file,
                )
            )
        return slots

    def check_path(self, target: Path, base_dir: Path | None = None) -> list[Finding]:
        slots = self.extract_path(target, base_dir=base_dir)
        return self.check_slots(slots)

    def check_target(self, raw_target: str, base_dir: Path | None = None) -> list[Finding]:
        """Check an existing file/directory path, `-` (stdin), or an inline text snippet."""
        if raw_target == "-":
            import sys

            return self._check_inline_text(sys.stdin.read(), label="<stdin>")

        target = Path(raw_target)
        phys = target if target.is_absolute() or base_dir is None else (base_dir / target)
        try:
            exists = phys.exists()
        except OSError:
            # Very long inline paragraphs raise ENAMETOOLONG on `Path.exists()`
            exists = False

        if exists:
            return self.check_path(target, base_dir=base_dir)

        if not any(ch.isspace() for ch in raw_target):
            raise FileNotFoundError(f"Path not found: {raw_target!r}")

        return self._check_inline_text(raw_target, label="<inline>")

    def _check_inline_text(self, text: str, label: str = "<inline>") -> list[Finding]:
        import re as _re
        from occam.playground import UI_LINE_SCOPES, detect_mode, extract as extract_inline

        mode = detect_mode(text)
        if mode == "markdown" and _re.match(
            rf"^\s*(?:{'|'.join(sorted(UI_LINE_SCOPES))})\s*:\s+\S",
            text,
        ):
            mode = "ui"
        slots, _ = extract_inline(text, mode, "subtitle")
        for s in slots:
            s.file = label
        return self.check_slots(slots)
