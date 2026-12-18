"""Occam configuration loader: maps file extensions -> parser -> rulepacks."""

from __future__ import annotations

from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any, Iterable, Literal

from pydantic import BaseModel, Field
import yaml


ParserKind = Literal["markdown", "typst", "ui"]


class ParserConfig(BaseModel):
    extensions: list[str]
    rules: list[str] = Field(default_factory=list)
    attribute: str = "data-occam"
    disable: list[str] = Field(default_factory=list)


class LLMConfig(BaseModel):
    base_url: str = "auto"
    model: str = "auto"


class OccamConfig(BaseModel):
    inherit: bool = True
    model: str = "auto"
    llm: LLMConfig = Field(default_factory=LLMConfig)
    parsers: dict[ParserKind, ParserConfig] = Field(default_factory=dict)
    rules: list[dict[str, Any]] = Field(default_factory=list)
    disable: list[str] = Field(default_factory=list)
    ignore: list[str] = Field(
        default_factory=lambda: ["node_modules", ".venv", "dist", "build", "target"]
    )

    def parser_for_path(self, path: Path) -> tuple[ParserKind, ParserConfig] | None:
        ext = path.suffix.lower()
        for kind, pconf in self.parsers.items():
            normalized = [e.lower() if e.startswith(".") else f".{e.lower()}" for e in pconf.extensions]
            if ext in normalized:
                return kind, pconf
        return None


def is_rule_disabled(rule_id: str, disabled: Iterable[str]) -> bool:
    """Return True if `rule_id` matches any exact ID or glob pattern in `disabled`."""
    for pat in disabled:
        if rule_id == pat or fnmatchcase(rule_id, pat):
            return True
    return False


def occam_root_dir() -> Path:
    bundled = Path(__file__).resolve().parent / "_bundled"
    if (bundled / "occam.yaml").is_file():
        return bundled
    return Path(__file__).resolve().parents[2]


def default_config_path() -> Path:
    return occam_root_dir() / "occam.yaml"


def discover_config_path(explicit: Path | None = None, start_dir: Path | None = None) -> Path:
    if explicit is not None:
        return explicit.resolve()
    search = (start_dir or Path.cwd()).resolve()
    for directory in (search, *search.parents):
        for candidate_name in ("occam.yaml", "occam.yml", ".occam.yaml", ".occam.yml"):
            candidate = directory / candidate_name
            if candidate.is_file():
                return candidate
    return default_config_path()


def resolve_rule_path(raw_rule_path: str, config_file: Path) -> Path:
    p = Path(raw_rule_path)
    if p.is_absolute() and p.exists():
        return p
    # 1. Relative to the config file directory
    local_candidate = (config_file.parent / p).resolve()
    if local_candidate.exists():
        return local_candidate
    # 2. Fallback to built-in Occam root (so project occam.yaml can reference `rules/prose.yaml`)
    builtin_candidate = (occam_root_dir() / p).resolve()
    if builtin_candidate.exists():
        return builtin_candidate
    raise FileNotFoundError(f"Rule file not found: {raw_rule_path!r} (referenced in {config_file})")


def _dedupe_list(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def _merge_raw_configs(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged: dict[str, Any] = dict(base)
    merged["inherit"] = True

    if "model" in override:
        merged["model"] = override["model"]
    if isinstance(override.get("llm"), dict):
        merged["llm"] = {**(base.get("llm") or {}), **override["llm"]}
    if "disable" in override:
        merged["disable"] = _dedupe_list([*(base.get("disable") or []), *(override.get("disable") or [])])
    if "rules" in override:
        merged["rules"] = [*(base.get("rules") or []), *(override.get("rules") or [])]
    if "ignore" in override:
        merged["ignore"] = _dedupe_list([*(base.get("ignore") or []), *(override.get("ignore") or [])])

    base_parsers = dict(base.get("parsers") or {})
    override_parsers = override.get("parsers") or {}
    merged_parsers: dict[str, Any] = {}
    for kind, bp in base_parsers.items():
        merged_parsers[kind] = dict(bp)
    for kind, op in override_parsers.items():
        if not isinstance(op, dict):
            continue
        if kind in merged_parsers:
            bp = merged_parsers[kind]
            entry = dict(bp)
            if "extensions" in op:
                entry["extensions"] = list(op["extensions"])
            if "attribute" in op:
                entry["attribute"] = op["attribute"]
            if "rules" in op:
                entry["rules"] = _dedupe_list([*(bp.get("rules") or []), *(op.get("rules") or [])])
            if "disable" in op:
                entry["disable"] = _dedupe_list([*(bp.get("disable") or []), *(op.get("disable") or [])])
            merged_parsers[kind] = entry
        else:
            merged_parsers[kind] = dict(op)
    merged["parsers"] = merged_parsers
    return merged


def load_config(explicit_config: Path | None = None, start_dir: Path | None = None) -> tuple[OccamConfig, Path]:
    cfg_path = discover_config_path(explicit_config, start_dir)
    raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raise ValueError(f"Expected YAML mapping in {cfg_path}")

    default_path = default_config_path().resolve()
    inherit = raw.get("inherit", True)
    if inherit and cfg_path.resolve() != default_path and default_path.is_file():
        base_raw = yaml.safe_load(default_path.read_text(encoding="utf-8")) or {}
        if isinstance(base_raw, dict):
            raw = _merge_raw_configs(base_raw, raw)

    return OccamConfig.model_validate(raw), cfg_path
