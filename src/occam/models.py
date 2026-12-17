"""Auto-download and user-cache management for spaCy language models.

`uv tool install` creates isolated virtualenvs without `pip`, and PyPI forbids
direct `@ https://...` wheel URLs in package dependencies. When no spaCy model
is installed yet, Occam prompts on interactive terminals (tiny `en_core_web_sm`
vs big `en_core_web_trf`), downloads Explosion's official model wheel from
`github.com/explosion/spacy-models` into `~/.cache/occam/models`, and adds that
directory to `sys.path`.
"""

from __future__ import annotations

from contextlib import contextmanager
import hashlib
import hmac
import importlib
import importlib.metadata
import importlib.util
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
from typing import Iterator
import urllib.error
import urllib.parse
import urllib.request
import zipfile

from occam.config import occam_root_dir

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows
    fcntl = None  # type: ignore[assignment]

DEFAULT_FALLBACK_MODEL = "en_core_web_sm"
AUTO_CANDIDATES = ("en_core_web_trf", "en_core_web_md", "en_core_web_sm")

KNOWN_SPACY_MODELS: dict[str, tuple[str, str]] = {
    "en_core_web_sm": ("~13 MB", ""),
    "en_core_web_md": ("~40 MB", ""),
    "en_core_web_trf": (
        "~460 MB",
        'en_core_web_trf requires spacy-transformers. Install with: uv tool install "occam-lint[trf]"',
    ),
}

DEFAULT_RELEASE_BASE = "https://github.com/explosion/spacy-models/releases/download"

# Official SHA-256 digests from Explosion's spacy-models GitHub release notes.
KNOWN_MODEL_SHA256: dict[tuple[str, str], str] = {
    ("en_core_web_sm", "3.8.0"): "1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85",
    ("en_core_web_md", "3.8.0"): "5e6329fe3fecedb1d1a02c3ea2172ee0fede6cea6e4aefb6a02d832dba78a310",
    ("en_core_web_trf", "3.8.0"): "272a31e9d8530d1e075351d30a462d7e80e31da23574f1b274e200f3fff35bf5",
}

_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def _ensure_owned_dir(path: Path, *, mode: int | None = None) -> Path:
    if path.is_symlink():
        raise OSError(f"Refusing symlink directory: {path}")
    if mode is not None:
        path.mkdir(parents=True, exist_ok=True, mode=mode)
    else:
        path.mkdir(parents=True, exist_ok=True)
    st = path.lstat()
    if not stat.S_ISDIR(st.st_mode):
        raise OSError(f"Expected directory at {path}")
    if hasattr(os, "getuid") and st.st_uid != os.getuid():
        raise OSError(f"Refusing directory not owned by current user: {path}")
    return path.resolve()


def _validate_model_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme == "https" and host:
        return url
    if parsed.scheme == "http" and host in _LOOPBACK_HOSTS:
        return url
    raise RuntimeError(
        f"Refusing unsafe model download URL {url!r} (only https:// or loopback http:// is allowed)"
    )


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def model_cache_dir() -> Path:
    explicit = os.environ.get("OCCAM_MODEL_DIR", "").strip()
    if explicit:
        path = Path(explicit).expanduser().resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

    xdg = os.environ.get("XDG_CACHE_HOME", "").strip()
    candidates: list[tuple[Path, bool]] = []
    if xdg:
        candidates.append((Path(xdg).expanduser() / "occam" / "models", False))
    candidates.append((Path.home() / ".cache" / "occam" / "models", False))
    uid = os.getuid() if hasattr(os, "getuid") else 0
    candidates.append((Path(tempfile.gettempdir()) / f"occam-models-{uid}", True))

    for cand, is_shared_tmp in candidates:
        try:
            if is_shared_tmp:
                return _ensure_owned_dir(cand, mode=0o700)
            resolved = cand.resolve()
            resolved.mkdir(parents=True, exist_ok=True)
            return resolved
        except OSError:
            continue
    raise RuntimeError("Unable to create a writable Occam model cache directory")


def bundled_models_dir() -> Path:
    return occam_root_dir() / "models"


def register_model_cache_path() -> Path:
    cache_dir = model_cache_dir()
    changed = False
    for extra_dir in (cache_dir, bundled_models_dir()):
        if not extra_dir.is_dir():
            continue
        extra_str = str(extra_dir)
        if extra_str not in sys.path:
            sys.path.append(extra_str)
            changed = True
    if changed:
        importlib.invalidate_caches()
    return cache_dir


def _has_transformer_runtime() -> bool:
    return (
        importlib.util.find_spec("spacy_transformers") is not None
        or importlib.util.find_spec("spacy_curated_transformers") is not None
    )


def _ensure_transformer_runtime(*, quiet: bool = False) -> None:
    if _has_transformer_runtime():
        return

    _, trf_hint = KNOWN_SPACY_MODELS["en_core_web_trf"]
    uv_bin = shutil.which("uv")
    has_pip = importlib.util.find_spec("pip") is not None
    if uv_bin is None and not has_pip:
        raise RuntimeError(trf_hint)

    if not quiet:
        print(
            "\033[2m○ Installing transformer runtime (spacy-transformers + PyTorch)…\033[0m",
            file=sys.stderr,
            flush=True,
        )

    cmd = (
        [uv_bin, "pip", "install", "--python", sys.executable, "spacy-transformers>=1.3.5"]
        if uv_bin is not None
        else [sys.executable, "-m", "pip", "install", "spacy-transformers>=1.3.5"]
    )
    out_stream = subprocess.DEVNULL if quiet else sys.stderr
    try:
        subprocess.run(cmd, stdout=out_stream, stderr=out_stream, check=True)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(trf_hint) from exc

    importlib.invalidate_caches()
    if not _has_transformer_runtime():
        raise RuntimeError(trf_hint)


def _compatible_model_version() -> str:
    override = os.environ.get("OCCAM_SPACY_MODEL_VERSION", "").strip()
    if override:
        return override
    try:
        raw_ver = importlib.metadata.version("spacy")
        parts = raw_ver.split(".")
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            return f"{parts[0]}.{parts[1]}.0"
    except importlib.metadata.PackageNotFoundError:
        pass
    return "3.8.0"


def model_wheel_url(model_name: str, version: str | None = None) -> str:
    ver = version or _compatible_model_version()
    base = os.environ.get("OCCAM_MODEL_BASE_URL", DEFAULT_RELEASE_BASE).rstrip("/")
    return f"{base}/{model_name}-{ver}/{model_name}-{ver}-py3-none-any.whl"


def find_installed_model(preferred: str | None = None) -> str | None:
    """Return the best already-installed spaCy model without importing `spacy`."""
    register_model_cache_path()
    is_auto = preferred is None or preferred == "auto"
    candidates: tuple[str, ...] = AUTO_CANDIDATES if is_auto else (preferred,)

    for name in candidates:
        if Path(name).exists():
            return name
        if name == "en_core_web_trf" and is_auto and not _has_transformer_runtime():
            continue
        try:
            if importlib.util.find_spec(name) is not None:
                return name
        except (ModuleNotFoundError, ValueError):
            continue
    return None


def _is_interactive_tty() -> bool:
    if os.environ.get("CI") or os.environ.get("OCCAM_NONINTERACTIVE"):
        return False
    return bool(sys.stdin and sys.stderr and sys.stdin.isatty() and sys.stderr.isatty())


def _prompt_first_run_model() -> str:
    print(
        "\n\033[1mNo spaCy model installed yet.\033[0m "
        "\033[2m(downloaded once from github.com/explosion/spacy-models)\033[0m\n"
        "  \033[1m[1] tiny\033[0m — en_core_web_sm  (~13 MB, instant CPU) \033[2m[default]\033[0m\n"
        "  \033[1m[2] big \033[0m — en_core_web_trf (~460 MB + PyTorch, sharpest syntax trees)",
        file=sys.stderr,
        flush=True,
    )
    print("Download which model? [1/2, Enter=1]: ", end="", file=sys.stderr, flush=True)
    try:
        choice = sys.stdin.readline()
    except KeyboardInterrupt as exc:
        print("", file=sys.stderr)
        raise RuntimeError("Model download cancelled") from exc

    answer = choice.strip().lower()
    if answer in {"2", "big", "trf", "en_core_web_trf"}:
        return "en_core_web_trf"
    return DEFAULT_FALLBACK_MODEL


@contextmanager
def _download_lock(cache_dir: Path) -> Iterator[None]:
    lock_path = cache_dir / ".download.lock"
    fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            if fcntl is not None:
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _safe_extract_wheel(wheel_path: Path, staging_dir: Path) -> None:
    root = staging_dir.resolve()
    with zipfile.ZipFile(wheel_path) as zf:
        for member in zf.infolist():
            dest = (root / member.filename).resolve()
            if dest != root and not dest.is_relative_to(root):
                raise RuntimeError(f"Unsafe path in model archive: {member.filename!r}")
        zf.extractall(root)


def download_spacy_model(
    model_name: str = DEFAULT_FALLBACK_MODEL,
    *,
    quiet: bool = False,
    force: bool = False,
) -> Path:
    if model_name not in KNOWN_SPACY_MODELS:
        known = ", ".join(KNOWN_SPACY_MODELS)
        raise RuntimeError(
            f"Unknown spaCy model {model_name!r}. Supported auto-download models: {known}"
        )

    size_hint, _ = KNOWN_SPACY_MODELS[model_name]
    if model_name == "en_core_web_trf":
        _ensure_transformer_runtime(quiet=quiet)

    cache_dir = register_model_cache_path()
    with _download_lock(cache_dir):
        pkg_dir = cache_dir / model_name
        if not force and (pkg_dir / "__init__.py").is_file():
            importlib.invalidate_caches()
            return pkg_dir

        ver = _compatible_model_version()
        url = _validate_model_url(model_wheel_url(model_name, ver))
        custom_base = os.environ.get("OCCAM_MODEL_BASE_URL", "").strip()
        explicit_sha = os.environ.get("OCCAM_MODEL_SHA256", "").strip().lower()
        expected_sha256 = explicit_sha or (
            KNOWN_MODEL_SHA256.get((model_name, ver)) if not custom_base else None
        )
        if not quiet:
            print(
                f"\033[2m○ Downloading spaCy model {model_name}-{ver} ({size_hint}) from Explosion GitHub releases…\033[0m",
                file=sys.stderr,
                flush=True,
            )

        tmp_root = Path(tempfile.mkdtemp(prefix=f".{model_name}-", dir=str(cache_dir)))
        try:
            wheel_file = tmp_root / f"{model_name}-{ver}.whl"
            req = urllib.request.Request(url, headers={"User-Agent": "occam-lint"})
            try:
                with urllib.request.urlopen(req, timeout=300) as resp, open(wheel_file, "wb") as out_fh:
                    shutil.copyfileobj(resp, out_fh)
            except urllib.error.URLError as exc:
                raise RuntimeError(
                    f"Failed downloading spaCy model {model_name} from {url}: {exc}"
                ) from exc

            if expected_sha256:
                actual_sha256 = _sha256_file(wheel_file)
                if not hmac.compare_digest(actual_sha256, expected_sha256):
                    raise RuntimeError(
                        f"SHA-256 mismatch for {model_name}-{ver}: expected {expected_sha256}, got {actual_sha256}"
                    )

            staging = tmp_root / "unpacked"
            staging.mkdir(parents=True, exist_ok=True)
            try:
                _safe_extract_wheel(wheel_file, staging)
            except zipfile.BadZipFile as exc:
                raise RuntimeError(f"Downloaded model archive for {model_name} is corrupt") from exc

            extracted_pkg = staging / model_name
            if not (extracted_pkg / "__init__.py").is_file():
                raise RuntimeError(f"Model archive did not contain {model_name}/__init__.py")

            for old_dist in cache_dir.glob(f"{model_name}-*.dist-info"):
                shutil.rmtree(old_dist, ignore_errors=True)
            if pkg_dir.exists():
                shutil.rmtree(pkg_dir)

            os.replace(extracted_pkg, pkg_dir)
            for new_dist in staging.glob(f"{model_name}-*.dist-info"):
                target_dist = cache_dir / new_dist.name
                if target_dist.exists():
                    shutil.rmtree(target_dist, ignore_errors=True)
                os.replace(new_dist, target_dist)
        finally:
            shutil.rmtree(tmp_root, ignore_errors=True)

        register_model_cache_path()
        importlib.invalidate_caches()
        if not quiet:
            print(f"\033[32m✓\033[0m Installed {model_name}-{ver}", file=sys.stderr, flush=True)
        return pkg_dir


def ensure_spacy_model(preferred: str | None = None, *, quiet: bool = False) -> str:
    """Ensure a compatible spaCy model is installed, prompting or downloading on first start."""
    found = find_installed_model(preferred)
    if found is not None:
        return found

    is_auto = preferred is None or preferred == "auto"
    if is_auto and not quiet and _is_interactive_tty():
        target = _prompt_first_run_model()
    else:
        target = DEFAULT_FALLBACK_MODEL if is_auto else preferred

    download_spacy_model(target, quiet=quiet)
    return target
