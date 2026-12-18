"""Verify the self-hosted WebAssembly bundle in `landing/public/wasm/` stays synced."""

from __future__ import annotations

import json
from pathlib import Path
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[1]
WASM_DIR = REPO_ROOT / "landing" / "public" / "wasm"


def test_wasm_manifest_and_wheels_exist() -> None:
    manifest_path = WASM_DIR / "manifest.json"
    worker_path = WASM_DIR / "worker.mjs"
    assert manifest_path.is_file(), "Missing landing/public/wasm/manifest.json"
    assert worker_path.is_file(), "Missing landing/public/wasm/worker.mjs"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["pyodideVersion"] == "0.26.4"
    assert len(manifest["wheels"]) >= 9

    for entry in manifest["wheels"]:
        wheel_path = WASM_DIR / entry["name"]
        assert wheel_path.is_file(), f"Missing WASM wheel {entry['name']}"
        assert wheel_path.stat().st_size == entry["bytes"]


def test_wasm_occam_wheel_synced_with_repo_rules_and_sources() -> None:
    occam_wheel = WASM_DIR / "occam_lint-0.1.1-py3-none-any.whl"
    assert occam_wheel.is_file()

    with zipfile.ZipFile(occam_wheel) as zf:
        bundled_cfg = zf.read("occam/_bundled/occam.yaml")
        assert bundled_cfg == (REPO_ROOT / "occam.yaml").read_bytes(), (
            "WASM bundle occam.yaml is stale — run `.venv/bin/python scripts/build_wasm_bundle.py`"
        )

        for rule_file in ("prose.yaml", "typst.yaml", "ui.yaml"):
            bundled_rule = zf.read(f"occam/_bundled/rules/{rule_file}")
            repo_rule = (REPO_ROOT / "rules" / rule_file).read_bytes()
            assert bundled_rule == repo_rule, (
                f"WASM bundle {rule_file} is stale — run `.venv/bin/python scripts/build_wasm_bundle.py`"
            )

        for py_file in (REPO_ROOT / "src" / "occam").glob("*.py"):
            bundled_py = zf.read(f"occam/{py_file.name}")
            assert bundled_py == py_file.read_bytes(), (
                f"WASM bundle {py_file.name} is stale — run `.venv/bin/python scripts/build_wasm_bundle.py`"
            )


def test_slim_spacy_model_wheel_strips_ner() -> None:
    model_wheel = WASM_DIR / "en_core_web_sm-3.8.0-py3-none-any.whl"
    assert model_wheel.is_file()
    # NER-stripped wheel should stay well under 8 MB (stock wheel is ~12.8 MB)
    assert model_wheel.stat().st_size < 8 * 1024 * 1024

    with zipfile.ZipFile(model_wheel) as zf:
        names = zf.namelist()
        assert not any("/ner/" in n for n in names), "NER directory should be stripped from browser model wheel"
        meta = json.loads(zf.read("en_core_web_sm/meta.json").decode("utf-8"))
        assert "ner" not in meta["pipeline"]
        assert "parser" in meta["pipeline"]
        assert "tagger" in meta["pipeline"]
