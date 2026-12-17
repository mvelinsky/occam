from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
from pathlib import Path
import sys
import threading
import zipfile

import pytest

from occam.cli import main as cli_main
from occam.config import default_config_path, occam_root_dir
from occam.engine import default_rules_dir
from occam.models import (
    _safe_extract_wheel,
    bundled_models_dir,
    download_spacy_model,
    ensure_spacy_model,
    find_installed_model,
)


def _build_fake_model_wheel(dest_dir: Path, model_name: str, version: str) -> Path:
    sub = dest_dir / f"{model_name}-{version}"
    sub.mkdir(parents=True, exist_ok=True)
    whl = sub / f"{model_name}-{version}-py3-none-any.whl"
    with zipfile.ZipFile(whl, "w") as zf:
        zf.writestr(f"{model_name}/__init__.py", f"__version__ = {version!r}\n")
        zf.writestr(
            f"{model_name}/meta.json",
            json.dumps({"lang": "en", "name": model_name.removeprefix("en_"), "version": version}),
        )
        zf.writestr(f"{model_name}-{version}.dist-info/METADATA", f"Name: {model_name}\nVersion: {version}\n")
    return whl


def test_first_start_model_download_and_sys_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    server_root = tmp_path / "releases"
    _build_fake_model_wheel(server_root, "en_core_web_sm", "3.8.0")

    cache_dir = tmp_path / "model_cache"
    monkeypatch.setenv("OCCAM_MODEL_DIR", str(cache_dir))
    monkeypatch.setenv("OCCAM_SPACY_MODEL_VERSION", "3.8.0")

    # Hide site-packages models so Occam behaves like a fresh `uv tool install`
    real_find_spec = importlib.util.find_spec

    def isolated_find_spec(name: str, package: str | None = None):
        if name.startswith("en_core_web_"):
            candidate_init = cache_dir / name / "__init__.py"
            if candidate_init.is_file():
                return importlib.util.spec_from_file_location(name, candidate_init)
            return None
        return real_find_spec(name, package)

    monkeypatch.setattr(importlib.util, "find_spec", isolated_find_spec)

    handler = partial(SimpleHTTPRequestHandler, directory=str(server_root))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        monkeypatch.setenv("OCCAM_MODEL_BASE_URL", f"http://127.0.0.1:{port}")

        assert find_installed_model("auto") is None

        chosen = ensure_spacy_model("auto", quiet=True)
        assert chosen == "en_core_web_sm"
        assert (cache_dir / "en_core_web_sm" / "__init__.py").is_file()
        assert str(cache_dir.resolve()) in sys.path
        assert find_installed_model("auto") == "en_core_web_sm"
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_zip_slip_rejected(tmp_path: Path) -> None:
    bad_whl = tmp_path / "evil.whl"
    with zipfile.ZipFile(bad_whl, "w") as zf:
        zf.writestr("../escape.py", "boom = 1\n")

    staging = tmp_path / "staging"
    staging.mkdir()
    with pytest.raises(RuntimeError, match="Unsafe path"):
        _safe_extract_wheel(bad_whl, staging)


def test_default_bundled_or_repo_paths_exist() -> None:
    root = occam_root_dir()
    assert default_config_path().is_file()
    assert (default_rules_dir() / "prose.yaml").is_file()
    assert (default_rules_dir() / "ui.yaml").is_file()
    assert (default_rules_dir() / "typst.yaml").is_file()
    bundled_sm = bundled_models_dir() / "en_core_web_sm"
    assert (bundled_sm / "__init__.py").is_file()
    assert (bundled_sm / "meta.json").is_file()
    assert not any(p.name == "ner" for p in bundled_sm.rglob("*") if p.is_dir())
    assert root.is_dir()


def test_cli_version_and_model_pull_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exc:
        cli_main(["--version"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "occam" in out

    server_root = tmp_path / "releases"
    _build_fake_model_wheel(server_root, "en_core_web_sm", "3.8.0")
    cache_dir = tmp_path / "pull_cache"
    monkeypatch.setenv("OCCAM_MODEL_DIR", str(cache_dir))
    monkeypatch.setenv("OCCAM_SPACY_MODEL_VERSION", "3.8.0")

    handler = partial(SimpleHTTPRequestHandler, directory=str(server_root))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        monkeypatch.setenv("OCCAM_MODEL_BASE_URL", f"http://127.0.0.1:{port}")
        rc = cli_main(["model", "pull", "en_core_web_sm", "--format", "json"])
        assert rc == 0
        payload = json.loads(capsys.readouterr().out)
        assert payload["model"] == "en_core_web_sm"
        assert Path(payload["path"]).is_dir()
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_unknown_model_download_raises() -> None:
    with pytest.raises(RuntimeError, match="Unknown spaCy model"):
        download_spacy_model("not_a_real_spacy_model", quiet=True)


def test_interactive_first_run_prompt_picks_tiny_or_big(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import io
    import occam.models as models_mod

    server_root = tmp_path / "releases"
    _build_fake_model_wheel(server_root, "en_core_web_sm", "3.8.0")
    _build_fake_model_wheel(server_root, "en_core_web_trf", "3.8.0")

    monkeypatch.setenv("OCCAM_SPACY_MODEL_VERSION", "3.8.0")
    monkeypatch.setattr(models_mod, "_is_interactive_tty", lambda: True)
    monkeypatch.setattr(models_mod, "_has_transformer_runtime", lambda: True)

    handler = partial(SimpleHTTPRequestHandler, directory=str(server_root))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        monkeypatch.setenv("OCCAM_MODEL_BASE_URL", f"http://127.0.0.1:{port}")

        # Case 1: Enter defaults to tiny (`en_core_web_sm`)
        cache_1 = tmp_path / "cache_tiny"
        monkeypatch.setenv("OCCAM_MODEL_DIR", str(cache_1))
        monkeypatch.setattr(
            importlib.util,
            "find_spec",
            lambda name, package=None: (
                importlib.util.spec_from_file_location(name, cache_1 / name / "__init__.py")
                if name.startswith("en_core_web_") and (cache_1 / name / "__init__.py").is_file()
                else None
            ),
        )
        monkeypatch.setattr(sys, "stdin", io.StringIO("\n"))
        assert ensure_spacy_model("auto", quiet=False) == "en_core_web_sm"
        assert (cache_1 / "en_core_web_sm" / "__init__.py").is_file()

        # Case 2: Typing `2` selects big (`en_core_web_trf`)
        cache_2 = tmp_path / "cache_big"
        monkeypatch.setenv("OCCAM_MODEL_DIR", str(cache_2))
        monkeypatch.setattr(
            importlib.util,
            "find_spec",
            lambda name, package=None: (
                importlib.util.spec_from_file_location(name, cache_2 / name / "__init__.py")
                if name.startswith("en_core_web_") and (cache_2 / name / "__init__.py").is_file()
                else None
            ),
        )
        monkeypatch.setattr(sys, "stdin", io.StringIO("2\n"))
        assert ensure_spacy_model("auto", quiet=False) == "en_core_web_trf"
        assert (cache_2 / "en_core_web_trf" / "__init__.py").is_file()
    finally:
        httpd.shutdown()
        httpd.server_close()

