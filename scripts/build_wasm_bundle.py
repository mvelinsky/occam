"""Build self-hosted WebAssembly bundle for `landing/public/wasm/`.

1. Downloads prebuilt `cp312-pyodide_2024_0_wasm32` wheels for spaCy 3.8 + Cython/C++ deps.
2. Packs spaCy's pure-Python helper packages (`catalogue`, `wasabi`, `confection`, `spacy_legacy`,
   `spacy_loggers`, `weasel`, `typer`, `click`, `cloudpathlib`) into a single ~350 KB wheel so the
   browser worker needs zero PyPI roundtrips.
3. Repacks `en_core_web_sm-3.8.0` WITHOUT the unused 6 MB `ner/` component (`exclude=["ner"]`),
   cutting model download size in half (~6.7 MB instead of ~12.8 MB).
4. Packs a lightweight `occam_lint` wheel (~68 KB) containing `src/occam`, `occam.yaml`, and `rules/*.yaml`.
"""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile
import urllib.request
import zipfile

import spacy

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "landing" / "public" / "wasm"

MISAKI_WHEELHOUSE = "https://raw.githubusercontent.com/krmanik/misaki-wasm/main/wheelhouse/pyodide-cp312"

WASM_WHEELS = [
    "murmurhash-1.0.12-cp312-cp312-pyodide_2024_0_wasm32.whl",
    "cymem-2.0.11-cp312-cp312-pyodide_2024_0_wasm32.whl",
    "preshed-3.0.9-cp312-cp312-pyodide_2024_0_wasm32.whl",
    "srsly-2.5.1-cp312-cp312-pyodide_2024_0_wasm32.whl",
    "blis-1.2.0-cp312-cp312-pyodide_2024_0_wasm32.whl",
    "thinc-8.3.4-cp312-cp312-pyodide_2024_0_wasm32.whl",
    "spacy-3.8.6-cp312-cp312-pyodide_2024_0_wasm32.whl",
]

PURE_HELPER_PACKAGES = [
    "catalogue",
    "wasabi",
    "confection",
    "spacy_legacy",
    "spacy_loggers",
    "weasel",
    "typer",
    "click",
    "cloudpathlib",
    "annotated_doc",
    "shellingham",
    "wrapt",
]

PYODIDE_PACKAGES = [
    "numpy",
    "pydantic",
    "pyyaml",
    "packaging",
    "jinja2",
    "setuptools",
    "tqdm",
    "requests",
    "smart_open",
]

PURE_DEPS_WHEEL = "spacy_pure_deps-1.0.0-py3-none-any.whl"
MODEL_WHEEL = "en_core_web_sm-3.8.0-py3-none-any.whl"
OCCAM_WHEEL = "occam_lint-0.1.0-py3-none-any.whl"


def download_wasm_wheels() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name in WASM_WHEELS:
        dest = OUT_DIR / name
        if dest.is_file() and dest.stat().st_size > 1000:
            print(f"  cached {name} ({dest.stat().st_size // 1024} KB)")
            continue
        url = f"{MISAKI_WHEELHOUSE}/{name}"
        print(f"  downloading {name}…")
        req = urllib.request.Request(url, headers={"User-Agent": "occam-wasm-builder"})
        with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as fh:
            shutil.copyfileobj(resp, fh)
        print(f"  saved {name} ({dest.stat().st_size // 1024} KB)")


def build_pure_deps_wheel() -> None:
    dest = OUT_DIR / PURE_DEPS_WHEEL
    site_packages = Path(spacy.__file__).resolve().parents[1]
    print("  building pure-Python spaCy helpers wheel…")

    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for pkg in PURE_HELPER_PACKAGES:
            pkg_dir = site_packages / pkg
            if not pkg_dir.is_dir():
                raise RuntimeError(f"Missing helper package {pkg!r} in {site_packages}")
            for file_path in sorted(pkg_dir.rglob("*")):
                if (
                    file_path.is_file()
                    and "__pycache__" not in file_path.parts
                    and file_path.suffix not in {".pyc", ".so", ".dylib", ".pyd"}
                ):
                    zf.write(file_path, file_path.relative_to(site_packages).as_posix())
            for dist_dir in sorted(site_packages.glob(f"{pkg}-*.dist-info")):
                for file_path in sorted(dist_dir.rglob("*")):
                    if file_path.is_file():
                        zf.write(file_path, file_path.relative_to(site_packages).as_posix())

        zf.writestr(
            "httpx2/__init__.py",
            "class HTTPError(Exception):\n    pass\n",
        )
        zf.writestr(
            "langcodes/tag_parser.py",
            "class LanguageTagError(ValueError):\n    pass\n",
        )
        zf.writestr(
            "langcodes/__init__.py",
            "from . import tag_parser\n\n"
            "def tag_is_valid(tag: str) -> bool:\n"
            "    return bool(tag) and all(p.isalnum() for p in tag.replace('_', '-').split('-'))\n\n"
            "def closest_supported_match(desired: str, supported: list[str], max_distance: int = 9) -> str | None:\n"
            "    if not tag_is_valid(desired):\n"
            "        raise tag_parser.LanguageTagError(desired)\n"
            "    norm = desired.replace('_', '-').lower()\n"
            "    base = norm.split('-')[0]\n"
            "    for cand in supported:\n"
            "        if cand.lower() in (norm, base):\n"
            "            return cand\n"
            "    return None\n",
        )

    print(f"  built {PURE_DEPS_WHEEL} ({dest.stat().st_size // 1024} KB)")


def build_slim_spacy_model_wheel() -> None:
    dest = OUT_DIR / MODEL_WHEEL
    print("  building NER-stripped en_core_web_sm wheel…")
    repo_model = REPO_ROOT / "models" / "en_core_web_sm"
    if (repo_model / "__init__.py").is_file():
        import sys
        models_parent = str(REPO_ROOT / "models")
        if models_parent not in sys.path:
            sys.path.insert(0, models_parent)
    nlp = spacy.load("en_core_web_sm", exclude=["ner"])
    ver = str(nlp.meta.get("version", "3.8.0"))
    pkg_name = "en_core_web_sm"

    with tempfile.TemporaryDirectory() as tmp_str:
        tmp = Path(tmp_str)
        pkg_dir = tmp / pkg_name
        data_dir = pkg_dir / f"{pkg_name}-{ver}"
        data_dir.mkdir(parents=True)
        nlp.to_disk(data_dir)

        meta = json.loads((data_dir / "meta.json").read_text(encoding="utf-8"))
        (pkg_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        (pkg_dir / "__init__.py").write_text(
            "from pathlib import Path\n"
            "from spacy.util import load_model_from_init_py, get_model_meta\n\n"
            "__version__ = get_model_meta(Path(__file__).parent)['version']\n\n"
            "def load(**overrides):\n"
            "    return load_model_from_init_py(__file__, **overrides)\n",
            encoding="utf-8",
        )

        dist_info = tmp / f"{pkg_name}-{ver}.dist-info"
        dist_info.mkdir()
        (dist_info / "METADATA").write_text(
            f"Metadata-Version: 2.1\nName: {pkg_name}\nVersion: {ver}\n",
            encoding="utf-8",
        )
        (dist_info / "WHEEL").write_text(
            "Wheel-Version: 1.0\nGenerator: occam-wasm\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
            encoding="utf-8",
        )
        (dist_info / "RECORD").write_text("", encoding="utf-8")

        with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for file_path in sorted(tmp.rglob("*")):
                if file_path.is_file():
                    zf.write(file_path, file_path.relative_to(tmp).as_posix())

    print(f"  built {MODEL_WHEEL} ({dest.stat().st_size / (1024 * 1024):.2f} MB)")


def build_slim_occam_wheel() -> None:
    dest = OUT_DIR / OCCAM_WHEEL
    print("  building slim occam_lint wheel…")
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for py_file in sorted((REPO_ROOT / "src" / "occam").glob("*.py")):
            zf.write(py_file, f"occam/{py_file.name}")
        zf.write(REPO_ROOT / "occam.yaml", "occam/_bundled/occam.yaml")
        for yaml_file in sorted((REPO_ROOT / "rules").glob("*.yaml")):
            zf.write(yaml_file, f"occam/_bundled/rules/{yaml_file.name}")

        zf.writestr(
            "occam_lint-0.1.0.dist-info/METADATA",
            "Metadata-Version: 2.1\nName: occam-lint\nVersion: 0.1.0\n",
        )
        zf.writestr(
            "occam_lint-0.1.0.dist-info/WHEEL",
            "Wheel-Version: 1.0\nGenerator: occam-wasm\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
        )
        zf.writestr("occam_lint-0.1.0.dist-info/RECORD", "")

    print(f"  built {OCCAM_WHEEL} ({dest.stat().st_size // 1024} KB)")


def write_manifest() -> None:
    all_wheels = [PURE_DEPS_WHEEL, *WASM_WHEELS, MODEL_WHEEL, OCCAM_WHEEL]
    manifest = {
        "pyodideVersion": "0.26.4",
        "pyodideCdn": "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/",
        "pyodidePackages": PYODIDE_PACKAGES,
        "wheels": [
            {"name": name, "bytes": (OUT_DIR / name).stat().st_size}
            for name in all_wheels
        ],
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    print("Preparing Occam WebAssembly bundle in landing/public/wasm/…")
    download_wasm_wheels()
    build_pure_deps_wheel()
    build_slim_spacy_model_wheel()
    build_slim_occam_wheel()
    write_manifest()
    total_mb = sum(p.stat().st_size for p in OUT_DIR.glob("*.whl")) / (1024 * 1024)
    print(f"Done! Total self-hosted WASM + model bundle: {total_mb:.2f} MB")


if __name__ == "__main__":
    main()
