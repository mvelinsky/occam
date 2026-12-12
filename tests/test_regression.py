"""Regression suite for Occam rulepacks and real-world author prose corpus.

Enforces two invariants whenever a rule is added or edited:
1. Every rule in `rules/*.yaml` MUST have a fresh `HIT` test (`bad` triggers `rule.id`)
   and `PASS` test (`good` triggers `0` findings across all active rules).
2. All Substack essay fixtures in `tests/fixtures/substack/*.md` MUST pass with
   `0` findings (`findings == []`).
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from occam.engine import OccamEngine, RuleSpec, load_rules
from occam.extract import extract_markdown
from occam.synth import (
    _build_slots_for_text,
    compute_rule_hash,
    resolve_canonical_slot_kind,
    resolve_examples_output_path,
    rule_needs_multi_slot_view,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
ENGINE = OccamEngine(config_path=REPO_ROOT / "occam.yaml")
SUBSTACK_DIR = Path(__file__).parent / "fixtures" / "substack"
ALL_RULES = load_rules()


@pytest.mark.parametrize("spec", ALL_RULES, ids=lambda s: s.id)
def test_rule_hit(spec: RuleSpec) -> None:
    """Every rule must have at least one fresh `bad` example that triggers `spec.id`."""
    assert spec.examples, (
        f"Rule {spec.id!r} has no HIT/PASS examples in rules/examples.yaml "
        f"(run `occam synth {spec.id}` or add a verified pair)."
    )

    sidecar_path = resolve_examples_output_path(spec)
    raw_sidecar = yaml.safe_load(sidecar_path.read_text(encoding="utf-8")) or {}
    sidecar_entry = (raw_sidecar.get("examples") or {}).get(spec.id)
    assert isinstance(sidecar_entry, dict), f"Rule {spec.id!r} missing from {sidecar_path}"
    saved_hash = sidecar_entry.get("rule_hash")
    current_hash = compute_rule_hash(spec)
    assert saved_hash == current_hash, (
        f"Rule {spec.id!r} changed without refreshing its HIT/PASS examples "
        f"(saved hash {saved_hash} != current {current_hash}; run `occam synth {spec.id}`)."
    )

    concrete_scope, parser_kind, _ = resolve_canonical_slot_kind(spec)
    multi_slot = rule_needs_multi_slot_view(spec)

    for ex in spec.examples:
        bad_slots = _build_slots_for_text(
            ex.bad,
            concrete_scope=concrete_scope,
            parser_kind=parser_kind,
            paired_title=ex.paired_title,
            multi_slot_view=multi_slot,
        )
        findings = ENGINE.check_slots(bad_slots)
        fired_ids = {f.rule_id for f in findings}
        assert spec.id in fired_ids, (
            f"HIT test failed for {spec.id!r}: `bad` example {ex.bad!r} "
            f"did not trigger {spec.id!r} (fired: {sorted(fired_ids)})"
        )


@pytest.mark.parametrize("spec", ALL_RULES, ids=lambda s: s.id)
def test_rule_pass(spec: RuleSpec) -> None:
    """Every rule must have at least one `good` counterfactual that passes with 0 findings."""
    assert spec.examples, (
        f"Rule {spec.id!r} has no HIT/PASS examples in rules/examples.yaml "
        f"(run `occam synth {spec.id}` or add a verified pair)."
    )

    concrete_scope, parser_kind, _ = resolve_canonical_slot_kind(spec)
    multi_slot = rule_needs_multi_slot_view(spec)

    for ex in spec.examples:
        good_slots = _build_slots_for_text(
            ex.good,
            concrete_scope=concrete_scope,
            parser_kind=parser_kind,
            paired_title=ex.paired_title,
            multi_slot_view=multi_slot,
        )
        findings = ENGINE.check_slots(good_slots)
        assert findings == [], (
            f"PASS test failed for {spec.id!r}: `good` example {ex.good!r} "
            f"triggered findings {[(f.rule_id, f.matched_text) for f in findings]}"
        )


@pytest.mark.parametrize(
    "article_path",
    sorted(SUBSTACK_DIR.glob("*.md")),
    ids=lambda p: p.stem,
)
def test_substack_corpus_zero_findings(article_path: Path) -> None:
    """Author's Substack essays must pass all active prose rules with zero findings."""
    text = article_path.read_text(encoding="utf-8")
    slots = extract_markdown(text, article_path.name)
    assert len(slots) >= 10, f"Expected full article slots in {article_path.name}"

    findings = ENGINE.check_slots(slots)
    assert findings == [], (
        f"Regression on {article_path.name}! Expected 0 findings, got {len(findings)}:\n"
        + "\n".join(
            f"  line {f.line} [{f.rule_id}]: {f.matched_text!r} in {f.sentence!r}"
            for f in findings
        )
    )
