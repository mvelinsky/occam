"""Rule loader, occam.yaml parser routing, and spaCy execution engine."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator
import spacy
from spacy.matcher import DependencyMatcher
import yaml

from occam.config import OccamConfig, ParserKind, load_config, resolve_rule_path
from occam.dsl import compile_tree_dsl
from occam.extract import TextSlot, extract_with_parser
from occam.metrics import compute_span_metrics, eval_metric_expr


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


class RuleSpec(BaseModel):
    id: str
    scope: list[str] = Field(default_factory=lambda: ["prose.*"])
    severity: Literal["error", "warning", "info"] = "warning"
    level: Literal["sentence", "slot"] = "sentence"
    once_per_file: bool = False
    tree: str | None = None
    metric: str | None = None
    any: list[ConditionSpec] = Field(default_factory=list)
    all: list[ConditionSpec] = Field(default_factory=list)
    allow: list[str] = Field(default_factory=list)
    message: str
    fix: str | None = None

    @model_validator(mode="after")
    def _normalize_conditions(self) -> "RuleSpec":
        if self.tree and not self.all and not self.any:
            self.all = [ConditionSpec(tree=self.tree)]
            self.tree = None
        elif self.metric and not self.all and not self.any:
            self.all = [ConditionSpec(metric=self.metric)]
            self.metric = None
        elif self.tree and self.metric:
            self.all.extend([ConditionSpec(tree=self.tree), ConditionSpec(metric=self.metric)])
            self.tree = None
            self.metric = None
        if not self.all and not self.any:
            raise ValueError(f"Rule {self.id!r} must specify tree, metric, any, or all")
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
        self.allow_lower = [a.lower() for a in spec.allow]

    def matches_scope(self, slot_scope: str) -> bool:
        return any(fnmatch(slot_scope, pat) for pat in self.spec.scope)


def resolve_spacy_model_name(preferred: str | None = None) -> str:
    if preferred and preferred != "auto":
        candidates = [preferred]
    else:
        candidates = ["en_core_web_trf", "en_core_web_md", "en_core_web_sm"]
    for name in candidates:
        if spacy.util.is_package(name) or Path(name).exists():
            return name
    # Fallback return first candidate so load_spacy_model tries spacy.load directly
    return candidates[0]


def load_spacy_model(preferred: str | None = None) -> Any:
    if preferred and preferred != "auto":
        candidates = [preferred]
    else:
        candidates = ["en_core_web_trf", "en_core_web_md", "en_core_web_sm"]
    for name in candidates:
        try:
            return spacy.load(name, exclude=["ner"])
        except OSError:
            continue
    raise RuntimeError(
        "No spaCy English model installed. Run: uv sync"
    )


def default_rules_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "rules"


def load_rule_file(path: Path) -> list[RuleSpec]:
    specs: list[RuleSpec] = []
    if path.is_dir():
        for child in sorted(path.glob("*.yaml")):
            raw = yaml.safe_load(child.read_text(encoding="utf-8")) or {}
            parsed = RuleFileSpec.model_validate(raw if isinstance(raw, dict) else {"rules": raw})
            specs.extend(parsed.rules)
    else:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        parsed = RuleFileSpec.model_validate(raw if isinstance(raw, dict) else {"rules": raw})
        specs.extend(parsed.rules)
    return specs


def load_rules(rule_paths: list[Path] | None = None) -> list[RuleSpec]:
    paths = rule_paths if rule_paths else sorted(default_rules_dir().glob("*.yaml"))
    specs: list[RuleSpec] = []
    seen_ids: set[str] = set()
    for p in paths:
        for spec in load_rule_file(p):
            if spec.id not in seen_ids:
                specs.append(spec)
                seen_ids.add(spec.id)
    return specs


RuleCache = dict[Path, tuple[tuple[int, int], list[CompiledRule]]]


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
        sig = (st.st_mtime_ns, st.st_size)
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
            files = sorted(p.glob("*.yaml")) if p.is_dir() else [p]
            for f in files:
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

        disabled = set(self.config.disable) | set(pconf.disable)
        active: list[CompiledRule] = []
        seen: set[str] = set()
        for raw_path in pconf.rules:
            rpath = resolve_rule_path(raw_path, self.config_file)
            for crule in self._compile_file(rpath):
                if crule.spec.id in disabled or crule.spec.id in seen:
                    continue
                active.append(crule)
                seen.add(crule.spec.id)
        return active

    def check_slots(
        self,
        slots: list[TextSlot],
        override_rules: list[CompiledRule] | None = None,
    ) -> list[Finding]:
        if not slots:
            return []

        docs = list(self.nlp.pipe(slot.clean_text for slot in slots))
        title_docs: dict[str, Any] = {}
        unique_titles = {s.paired_title for s in slots if s.paired_title}
        if unique_titles:
            ordered = list(unique_titles)
            for t_str, t_doc in zip(ordered, self.nlp.pipe(ordered)):
                title_docs[t_str] = t_doc

        file_lemma_counts: dict[str, Counter[str]] = {}
        file_word_counts: dict[str, Counter[str]] = {}
        for slot, doc in zip(slots, docs):
            lc = file_lemma_counts.setdefault(slot.file, Counter())
            wc = file_word_counts.setdefault(slot.file, Counter())
            for tok in doc:
                if not tok.is_punct and not tok.is_space:
                    lc[tok.lemma_.lower()] += 1
                    wc[tok.lower_] += 1

        findings: list[Finding] = []
        fired_once: set[tuple[str, str]] = set()

        for slot, doc in zip(slots, docs):
            paired_doc = title_docs.get(slot.paired_title) if slot.paired_title else None
            v_lemmas = file_lemma_counts[slot.file]
            v_words = file_word_counts[slot.file]
            active_rules = (
                override_rules
                if override_rules is not None
                else self.rules_for_parser(slot.parser)  # type: ignore[arg-type]
            )

            for rule in active_rules:
                if not rule.matches_scope(slot.scope):
                    continue
                if rule.spec.once_per_file and (slot.file, rule.spec.id) in fired_once:
                    continue

                units = (
                    [doc[:]]
                    if rule.spec.level == "slot" or slot.scope.startswith("ui.")
                    else list(doc.sents)
                )

                for unit in units:
                    unit_text = unit.text.strip()
                    if not unit_text:
                        continue
                    lower_unit = unit_text.lower()
                    if any(allowed in lower_unit for allowed in rule.allow_lower):
                        continue

                    metrics = compute_span_metrics(
                        unit,
                        paired_title_doc=paired_doc,
                        view_lemma_counts=v_lemmas,
                        view_word_counts=v_words,
                    )

                    snippets: list[str] = []
                    ok_all = True
                    for cond in rule.all_conds:
                        matched, snip = cond.evaluate(unit, metrics)
                        if not matched:
                            ok_all = False
                            break
                        if snip:
                            snippets.append(snip)

                    if not ok_all:
                        continue

                    ok_any = True
                    if rule.any_conds:
                        ok_any = False
                        for cond in rule.any_conds:
                            matched, snip = cond.evaluate(unit, metrics)
                            if matched:
                                ok_any = True
                                if snip:
                                    snippets.append(snip)
                                break

                    if not ok_any:
                        continue

                    highlight = snippets[0] if snippets else unit_text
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
                            matched_text=highlight,
                            context_text=unit_text,
                        )
                    )
                    if rule.spec.once_per_file:
                        fired_once.add((slot.file, rule.spec.id))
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
