#!/usr/bin/env python3
"""Generate `landing/app/utils/patterns-catalog.ts` from `rules/*.yaml` + `rules/examples.yaml`.

Runs Occam's local `spaCy` engine (`en_core_web_sm`) so the static Nuxt landing page
always bakes in the latest rules, examples, and dependency-tree arc diagrams at build time.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from occam.engine import load_rule_file  # noqa: E402
from occam.playground import Playground  # noqa: E402

OUT_FILE = REPO_ROOT / "landing" / "app" / "utils" / "patterns-catalog.ts"

PACK_FILES: tuple[tuple[str, Path], ...] = (
    ("prose", REPO_ROOT / "rules" / "prose.yaml"),
    ("ui", REPO_ROOT / "rules" / "ui.yaml"),
    ("typst", REPO_ROOT / "rules" / "typst.yaml"),
)

TS_HEADER = """\
// Auto-generated from OccamEngine + rules/*.yaml + rules/examples.yaml
// Run `python scripts/build_patterns_catalog.py` to regenerate.
import type { Token } from './occam-types'

export interface PatternCondition {
  group?: 'all' | 'any' | 'after'
  kind: 'tree' | 'not_tree' | 'metric'
  expr: string
  values?: Record<string, number>
}

export interface SyntaxPattern {
  id: string
  pack: 'prose' | 'ui' | 'typst'
  severity: 'error' | 'warning' | 'info'
  scope: string[]
  level?: 'sentence' | 'slot'
  minConsecutive?: number
  message: string
  fix: string
  bad: string
  good: string
  matchedText: string
  pairedTitle?: string
  tokens: Token[]
  matchedTokens: number[]
  conditions: PatternCondition[]
}

export const SYNTAX_PATTERNS: SyntaxPattern[] = """


def _matched_text_from_tokens(tokens: list[dict], matched_ids: list[int]) -> str:
    if not matched_ids:
        return ""
    lo, hi = min(matched_ids), max(matched_ids)
    by_i = {t["i"]: t for t in tokens}
    parts = []
    for idx in range(lo, hi + 1):
        tok = by_i.get(idx)
        if tok is not None:
            parts.append(tok["text"] + (tok["ws"] if idx < hi else ""))
    return "".join(parts).strip()


def build_catalog() -> list[dict]:
    pg = Playground(model="en_core_web_sm")
    patterns: list[dict] = []
    seen_ids: set[str] = set()

    for pack, rule_file in PACK_FILES:
        if not rule_file.is_file():
            continue
        for spec in load_rule_file(rule_file):
            if spec.id in seen_ids:
                continue
            seen_ids.add(spec.id)
            if not spec.examples:
                continue
            ex = spec.examples[0]
            bad_text = str(ex.bad).strip()
            good_text = str(ex.good).strip()
            paired_title = str(ex.paired_title).strip() if getattr(ex, "paired_title", None) else None

            explained = pg.explain(bad_text, rule_id=spec.id, paired_title=paired_title)
            tokens = [
                {
                    "i": t["i"],
                    "text": t["text"],
                    "ws": t["ws"],
                    "lemma": t["lemma"],
                    "pos": t["pos"],
                    "tag": t["tag"],
                    "dep": t["dep"],
                    "head": t["head"],
                    "aliases": [],
                }
                for t in explained.get("tokens", [])
            ]

            raw_conds = explained.get("conditions", [])
            passing_conds = [c for c in raw_conds if c.get("passed")]
            chosen_conds = passing_conds or raw_conds

            matched_ids = sorted(
                {
                    int(idx)
                    for c in chosen_conds
                    if c.get("kind") == "tree"
                    for idx in (c.get("tokens") or [])
                }
            )
            conditions: list[dict] = []
            for c in chosen_conds:
                entry: dict = {"kind": c["kind"], "expr": c["expr"]}
                if c.get("group") == "after":
                    entry["group"] = "after"
                if c["kind"] == "metric" and c.get("values"):
                    entry["values"] = c["values"]
                conditions.append(entry)

            matched_text = (
                str(getattr(ex, "matched_text", "") or "").strip()
                or _matched_text_from_tokens(tokens, matched_ids)
                or bad_text
            )

            item: dict = {
                "id": spec.id,
                "pack": pack,
                "severity": spec.severity,
                "scope": list(spec.scope),
                "message": spec.message,
                "fix": spec.fix or "",
                "bad": bad_text,
                "good": good_text,
                "matchedText": matched_text,
            }
            if spec.level == "slot":
                item["level"] = "slot"
            if spec.min_consecutive >= 2:
                item["minConsecutive"] = spec.min_consecutive
            if paired_title:
                item["pairedTitle"] = paired_title
            item["tokens"] = tokens
            item["matchedTokens"] = matched_ids
            item["conditions"] = conditions
            patterns.append(item)

    return patterns


def main() -> int:
    patterns = build_catalog()
    OUT_FILE.write_text(TS_HEADER + json.dumps(patterns, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Generated {OUT_FILE.relative_to(REPO_ROOT)} ({len(patterns)} patterns)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
