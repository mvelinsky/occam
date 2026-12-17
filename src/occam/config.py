"""Occam configuration loader: maps file extensions -> parser -> rulepacks."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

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
    model: str = "auto"
    llm: LLMConfig = Field(default_factory=LLMConfig)
    parsers: dict[ParserKind, ParserConfig]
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
        for candidate_name in ("occam.yaml", ".occam.yaml"):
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


def load_config(explicit_config: Path | None = None, start_dir: Path | None = None) -> tuple[OccamConfig, Path]:
    cfg_path = discover_config_path(explicit_config, start_dir)
    raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    return OccamConfig.model_validate(raw), cfg_path
