"""Persistent warm model daemon for Occam (`occam model start|stop|status|restart`).

Keeps spaCy pipelines and compiled YAML rulepacks warm in a background process
listening on loopback TCP (`127.0.0.1:<ephemeral_port>`) authenticated with a
per-user secret token in `<state_dir>/daemon.json`.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import socketserver
import stat
import subprocess
import sys
import tempfile
import time
from typing import Any, Iterator

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows
    fcntl = None  # type: ignore[assignment]

DEFAULT_IDLE_TIMEOUT = 1800  # 30 minutes (0 disables idle auto-shutdown)
PROTOCOL_VERSION = 1


class DaemonError(RuntimeError):
    """Base error for Occam daemon operations."""


class DaemonUnavailableError(DaemonError):
    """Raised when the daemon process cannot be spawned or reached."""


class DaemonExecutionError(DaemonError):
    """Raised when the daemon handled a request and reported an error."""


def _ensure_owned_state_dir(path: Path) -> Path:
    if path.is_symlink():
        raise OSError(f"Refusing symlink state directory: {path}")
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    st = path.lstat()
    if not stat.S_ISDIR(st.st_mode):
        raise OSError(f"Expected directory at {path}")
    if hasattr(os, "getuid") and st.st_uid != os.getuid():
        raise OSError(f"Refusing state directory not owned by current user: {path}")
    return path.resolve()


def resolve_state_dir(explicit: Path | None = None) -> Path:
    if explicit is not None:
        d = explicit.expanduser().resolve()
        d.mkdir(parents=True, exist_ok=True, mode=0o700)
        return d

    env_dir = os.environ.get("OCCAM_STATE_DIR")
    if env_dir:
        d = Path(env_dir).expanduser().resolve()
        d.mkdir(parents=True, exist_ok=True, mode=0o700)
        return d

    uid = os.getuid() if hasattr(os, "getuid") else 0
    candidates = [
        (Path(tempfile.gettempdir()) / f"occam-{uid}", True),
        (Path(__file__).resolve().parents[2] / ".occam", False),
    ]
    for cand, is_shared_tmp in candidates:
        try:
            if is_shared_tmp:
                return _ensure_owned_state_dir(cand)
            cand.mkdir(parents=True, exist_ok=True, mode=0o700)
            return cand
        except OSError:
            continue
    raise DaemonError("Unable to create a writable Occam daemon state directory")


def _state_file(state_dir: Path) -> Path:
    return state_dir / "daemon.json"


def _lock_file(state_dir: Path) -> Path:
    return state_dir / "daemon.lock"


def _log_file(state_dir: Path) -> Path:
    return state_dir / "daemon.log"


def compute_code_hash() -> str:
    pkg_dir = Path(__file__).resolve().parent
    h = hashlib.sha1()
    for py_file in sorted(pkg_dir.glob("*.py")):
        try:
            st = py_file.stat()
            h.update(f"{py_file.name}:{st.st_mtime_ns}:{st.st_size}\n".encode("utf-8"))
        except OSError:
            continue
    return h.hexdigest()[:16]


@contextmanager
def _lifecycle_lock(state_dir: Path) -> Iterator[None]:
    lock_path = _lock_file(state_dir)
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


def _read_state(state_dir: Path) -> dict[str, Any] | None:
    sf = _state_file(state_dir)
    if not sf.is_file():
        return None
    try:
        data = json.loads(sf.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None
        return data
    except (OSError, json.JSONDecodeError):
        return None


def _write_state_atomic(state_dir: Path, payload: dict[str, Any]) -> None:
    sf = _state_file(state_dir)
    tmp = state_dir / f"daemon.json.{os.getpid()}.tmp"
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    os.replace(tmp, sf)


def _remove_state_if_pid(state_dir: Path, pid: int) -> None:
    cur = _read_state(state_dir)
    if cur and cur.get("pid") == pid:
        _state_file(state_dir).unlink(missing_ok=True)


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _send_raw_rpc(
    state: dict[str, Any],
    request: dict[str, Any],
    *,
    connect_timeout: float = 0.75,
    read_timeout: float = 30.0,
) -> dict[str, Any]:
    host = str(state["host"])
    port = int(state["port"])
    payload = dict(request)
    payload["token"] = state["token"]
    payload["v"] = PROTOCOL_VERSION

    with socket.create_connection((host, port), timeout=connect_timeout) as sock:
        sock.settimeout(read_timeout)
        encoded = (json.dumps(payload) + "\n").encode("utf-8")
        sock.sendall(encoded)
        sock.shutdown(socket.SHUT_WR)
        with sock.makefile("r", encoding="utf-8") as rfile:
            line = rfile.readline()
    if not line:
        raise EOFError("Empty response from Occam daemon")
    resp = json.loads(line)
    if not isinstance(resp, dict):
        raise DaemonError("Malformed response from Occam daemon")
    return resp


def get_daemon_status(state_dir: Path | None = None) -> dict[str, Any] | None:
    sdir = resolve_state_dir(state_dir)
    state = _read_state(sdir)
    if state is None:
        return None
    try:
        resp = _send_raw_rpc(
            state,
            {"action": "status"},
            connect_timeout=0.5,
            read_timeout=2.0,
        )
        if resp.get("ok"):
            resp["state_dir"] = str(sdir)
            resp["stale_code"] = state.get("code_hash") != compute_code_hash()
            return resp
    except (OSError, EOFError, KeyError, ValueError, json.JSONDecodeError):
        pid = int(state.get("pid", 0) or 0)
        if not _pid_alive(pid):
            _state_file(sdir).unlink(missing_ok=True)
    return None


def _stop_unlocked(sdir: Path) -> dict[str, Any] | None:
    state = _read_state(sdir)
    if state is None:
        return None

    pid = int(state.get("pid", 0) or 0)
    shut_down_cleanly = False
    try:
        resp = _send_raw_rpc(
            state,
            {"action": "shutdown"},
            connect_timeout=0.5,
            read_timeout=2.0,
        )
        shut_down_cleanly = bool(resp.get("ok"))
    except (OSError, EOFError, KeyError, ValueError, json.JSONDecodeError):
        pass

    if pid > 0 and _pid_alive(pid):
        deadline = time.monotonic() + 3.0
        sent_term = False
        while time.monotonic() < deadline and _pid_alive(pid):
            if not shut_down_cleanly and not sent_term:
                try:
                    os.kill(pid, signal.SIGTERM)
                except ProcessLookupError:
                    break
                sent_term = True
            time.sleep(0.03)
        if _pid_alive(pid):
            try:
                os.kill(pid, signal.SIGTERM)
                time.sleep(0.1)
            except ProcessLookupError:
                pass

    _state_file(sdir).unlink(missing_ok=True)
    if not shut_down_cleanly and pid > 0 and not _pid_alive(pid):
        # Had a state file; report the PID we cleaned up
        return {"stopped": True, "pid": pid}
    if shut_down_cleanly or pid > 0:
        return {"stopped": True, "pid": pid}
    return None


def stop_daemon(state_dir: Path | None = None) -> dict[str, Any] | None:
    sdir = resolve_state_dir(state_dir)
    with _lifecycle_lock(sdir):
        return _stop_unlocked(sdir)


def start_daemon(
    *,
    model: str | None = None,
    config_path: str | None = None,
    idle_timeout: int = DEFAULT_IDLE_TIMEOUT,
    cwd: str | None = None,
    state_dir: Path | None = None,
) -> tuple[dict[str, Any], bool]:
    """Ensure the background daemon is running and warm. Returns (status, newly_started)."""
    sdir = resolve_state_dir(state_dir)
    effective_cwd = str(Path(cwd).resolve()) if cwd else str(Path.cwd().resolve())
    expected_hash = compute_code_hash()

    with _lifecycle_lock(sdir):
        state = _read_state(sdir)
        if state is not None:
            if state.get("code_hash") == expected_hash:
                try:
                    if model or config_path:
                        warm_resp = _send_raw_rpc(
                            state,
                            {
                                "action": "warm",
                                "cwd": effective_cwd,
                                "model": model,
                                "config": config_path,
                            },
                            connect_timeout=0.75,
                            read_timeout=20.0,
                        )
                        if not warm_resp.get("ok"):
                            raise DaemonExecutionError(str(warm_resp.get("error", "Warm failed")))
                    status_resp = _send_raw_rpc(
                        state,
                        {"action": "status"},
                        connect_timeout=0.75,
                        read_timeout=2.0,
                    )
                    if status_resp.get("ok"):
                        status_resp["state_dir"] = str(sdir)
                        return status_resp, False
                except (OSError, EOFError, KeyError, ValueError, json.JSONDecodeError):
                    pass
            # Either dead or running stale Python code -> stop before starting fresh
            _stop_unlocked(sdir)

        # Ensure a spaCy model is downloaded in the foreground before detaching the daemon
        # so first-run downloads print clear stderr progress and never race the startup timeout.
        effective_model = model
        if not effective_model:
            try:
                from occam.config import load_config

                cfg, _ = load_config(
                    explicit_config=Path(config_path) if config_path else None,
                    start_dir=Path(effective_cwd),
                )
                effective_model = cfg.model
            except Exception:
                effective_model = "auto"
        try:
            from occam.models import ensure_spacy_model

            ensure_spacy_model(effective_model)
        except RuntimeError as exc:
            raise DaemonUnavailableError(str(exc)) from exc

        log_path = _log_file(sdir)
        cmd = [
            sys.executable,
            "-m",
            "occam.daemon",
            "--serve",
            "--state-dir",
            str(sdir),
            "--idle-timeout",
            str(idle_timeout),
            "--cwd",
            effective_cwd,
        ]
        if model:
            cmd.extend(["--model", model])
        if config_path:
            cmd.extend(["--config", config_path])

        env = os.environ.copy()
        env["OCCAM_STATE_DIR"] = str(sdir)

        popen_kwargs: dict[str, Any] = {}
        if os.name == "nt":
            popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        else:
            popen_kwargs["start_new_session"] = True

        with open(log_path, "wb") as log_fh:
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=log_fh,
                stderr=subprocess.STDOUT,
                cwd=effective_cwd,
                env=env,
                **popen_kwargs,
            )

        started_mono = time.monotonic()
        deadline = started_mono + 20.0
        show_spinner = bool(getattr(sys.stderr, "isatty", lambda: False)())
        spinner_frames = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")
        spinner_shown = False
        last_draw = 0.0
        frame_idx = 0
        model_label = effective_model if effective_model and effective_model != "auto" else "spaCy"

        def _clear_spinner() -> None:
            if spinner_shown:
                try:
                    sys.stderr.write("\r\033[2K")
                    sys.stderr.flush()
                except OSError:
                    pass

        try:
            while time.monotonic() < deadline:
                exit_code = proc.poll()
                if exit_code is not None:
                    tail = ""
                    try:
                        tail = log_path.read_text(encoding="utf-8", errors="replace").strip()[-800:]
                    except OSError:
                        pass
                    detail = f": {tail}" if tail else ""
                    raise DaemonUnavailableError(
                        f"Occam model daemon exited during startup (code {exit_code}){detail}"
                    )

                new_state = _read_state(sdir)
                if new_state and new_state.get("pid") == proc.pid:
                    try:
                        status_resp = _send_raw_rpc(
                            new_state,
                            {"action": "status"},
                            connect_timeout=0.5,
                            read_timeout=2.0,
                        )
                        if status_resp.get("ok"):
                            status_resp["state_dir"] = str(sdir)
                            return status_resp, True
                    except (OSError, EOFError, ValueError, json.JSONDecodeError):
                        pass

                now = time.monotonic()
                elapsed = now - started_mono
                if show_spinner and elapsed >= 0.25 and (now - last_draw) >= 0.1:
                    frame = spinner_frames[frame_idx % len(spinner_frames)]
                    frame_idx += 1
                    last_draw = now
                    spinner_shown = True
                    try:
                        sys.stderr.write(
                            f"\r\033[2K\033[2m{frame} Warming Occam daemon ({model_label})… {elapsed:.1f}s\033[0m"
                        )
                        sys.stderr.flush()
                    except OSError:
                        show_spinner = False

                time.sleep(0.025)

            proc.terminate()
            raise DaemonUnavailableError("Timed out waiting for Occam model daemon to become ready")
        finally:
            _clear_spinner()


def daemon_request(
    request: dict[str, Any],
    *,
    auto_start: bool = True,
    model: str | None = None,
    config_path: str | None = None,
    cwd: str | None = None,
    state_dir: Path | None = None,
    read_timeout: float = 30.0,
) -> dict[str, Any]:
    sdir = resolve_state_dir(state_dir)
    expected_hash = compute_code_hash()
    state = _read_state(sdir)

    if state is not None and state.get("code_hash") == expected_hash:
        try:
            resp = _send_raw_rpc(state, request, read_timeout=read_timeout)
            if resp.get("ok"):
                return resp
            err_msg = str(resp.get("error", "Unknown daemon error"))
            if err_msg != "Unauthorized daemon token":
                raise DaemonExecutionError(err_msg)
        except DaemonExecutionError:
            raise
        except (OSError, EOFError, KeyError, ValueError, json.JSONDecodeError):
            pass

    if not auto_start:
        raise DaemonUnavailableError("Occam model daemon is not running")

    start_daemon(
        model=model,
        config_path=config_path,
        cwd=cwd,
        state_dir=sdir,
    )
    fresh_state = _read_state(sdir)
    if fresh_state is None:
        raise DaemonUnavailableError("Occam model daemon state file missing after start")
    try:
        resp = _send_raw_rpc(fresh_state, request, read_timeout=read_timeout)
    except (OSError, EOFError, ValueError, json.JSONDecodeError) as exc:
        raise DaemonUnavailableError(f"Failed communicating with Occam model daemon: {exc}") from exc
    if not resp.get("ok"):
        raise DaemonExecutionError(str(resp.get("error", "Unknown daemon error")))
    return resp


# ---------------------------------------------------------------------------
# Foreground Daemon Server Implementation (imports spaCy lazily)
# ---------------------------------------------------------------------------


def _serialize_tree_node(tok: Any, describe_fn: Any) -> dict[str, Any]:
    children = [c for c in tok.children if not c.is_space]
    return {
        "text": tok.text,
        "lemma": tok.lemma_,
        "pos": tok.pos_,
        "tag": tok.tag_,
        "dep": tok.dep_,
        "aliases": describe_fn(tok),
        "children": [_serialize_tree_node(ch, describe_fn) for ch in children],
    }


class _DaemonRuntime:
    def __init__(self) -> None:
        from occam.engine import RuleCache

        self.models: dict[str, Any] = {}
        self.rule_caches: dict[str, RuleCache] = {}
        self.default_model: str = "auto"

    def get_model(self, preferred: str | None = None) -> tuple[str, Any, Any]:
        from occam.engine import load_spacy_model, resolve_spacy_model_name

        candidate = resolve_spacy_model_name(preferred)
        if candidate in self.models:
            return candidate, self.models[candidate], self.rule_caches[candidate]

        nlp = load_spacy_model(preferred)
        actual_name = f"{nlp.meta.get('lang', 'en')}_{nlp.meta.get('name', candidate)}"
        if actual_name in self.models:
            nlp = self.models[actual_name]
        else:
            self.models[actual_name] = nlp
            self.rule_caches[actual_name] = {}
        if candidate != actual_name:
            self.models[candidate] = nlp
            self.rule_caches[candidate] = self.rule_caches[actual_name]
        return actual_name, nlp, self.rule_caches[actual_name]

    def loaded_model_names(self) -> list[str]:
        seen_ids: set[int] = set()
        names: list[str] = []
        for name, nlp in self.models.items():
            if id(nlp) not in seen_ids:
                seen_ids.add(id(nlp))
                actual = f"{nlp.meta.get('lang', 'en')}_{nlp.meta.get('name', name)}"
                names.append(actual)
        return names

    def cached_rule_file_count(self) -> int:
        seen_caches: set[int] = set()
        total = 0
        for cache in self.rule_caches.values():
            if id(cache) not in seen_caches:
                seen_caches.add(id(cache))
                total += len(cache)
        return total


class _OccamTCPServer(socketserver.TCPServer):
    allow_reuse_address = True
    request_queue_size = 32

    def __init__(
        self,
        server_address: tuple[str, int],
        handler_cls: type[socketserver.BaseRequestHandler],
        *,
        token: str,
        runtime: _DaemonRuntime,
        idle_timeout: int,
    ) -> None:
        super().__init__(server_address, handler_cls)
        self.token = token
        self.runtime = runtime
        self.idle_timeout = idle_timeout
        self.started_at = time.time()
        self.last_active_mono = time.monotonic()
        self.requests_served = 0
        self.should_shutdown = False
        self.timeout = 1.0


class _OccamRPCRequestHandler(socketserver.StreamRequestHandler):
    server: _OccamTCPServer

    def handle(self) -> None:
        self.connection.settimeout(30.0)
        raw_line = self.rfile.readline(4 * 1024 * 1024)
        if not raw_line:
            return
        try:
            req = json.loads(raw_line.decode("utf-8"))
            if not isinstance(req, dict):
                raise ValueError("Request payload must be a JSON object")
            resp = self._dispatch(req)
        except Exception as exc:
            resp = {
                "ok": False,
                "error_type": type(exc).__name__,
                "error": str(exc),
            }
        out = (json.dumps(resp) + "\n").encode("utf-8")
        self.wfile.write(out)
        self.wfile.flush()

    def _dispatch(self, req: dict[str, Any]) -> dict[str, Any]:
        provided_token = str(req.get("token", ""))
        if not hmac.compare_digest(provided_token, self.server.token):
            return {"ok": False, "error": "Unauthorized daemon token"}

        action = req.get("action")
        srv = self.server

        if action == "status":
            host, port = srv.server_address
            return {
                "ok": True,
                "pid": os.getpid(),
                "host": host,
                "port": port,
                "uptime_seconds": round(time.time() - srv.started_at, 2),
                "idle_seconds": round(time.monotonic() - srv.last_active_mono, 2),
                "idle_timeout": srv.idle_timeout,
                "requests_served": srv.requests_served,
                "loaded_models": srv.runtime.loaded_model_names(),
                "default_model": srv.runtime.default_model,
                "cached_rule_files": srv.runtime.cached_rule_file_count(),
            }

        if action == "shutdown":
            srv.should_shutdown = True
            return {"ok": True, "pid": os.getpid()}

        srv.last_active_mono = time.monotonic()
        srv.requests_served += 1

        if action == "warm":
            from occam.config import load_config

            cwd = Path(req.get("cwd") or Path.cwd())
            raw_cfg = req.get("config")
            cfg_path = (Path(raw_cfg) if Path(raw_cfg).is_absolute() else (cwd / raw_cfg)) if raw_cfg else None
            cfg, _ = load_config(cfg_path, start_dir=cwd)
            effective_model = req.get("model") or cfg.model
            actual_name, _, _ = srv.runtime.get_model(effective_model)
            return {
                "ok": True,
                "model": actual_name,
                "loaded_models": srv.runtime.loaded_model_names(),
            }

        if action == "check":
            from occam.config import load_config
            from occam.engine import OccamEngine

            cwd = Path(req.get("cwd") or Path.cwd())
            raw_paths: list[str] = list(req.get("paths") or [])
            raw_cfg = req.get("config")
            cfg_path = (Path(raw_cfg) if Path(raw_cfg).is_absolute() else (cwd / raw_cfg)) if raw_cfg else None
            raw_rules = req.get("rules")
            rule_paths = (
                [(Path(r) if Path(r).is_absolute() else (cwd / r)) for r in raw_rules]
                if raw_rules
                else None
            )

            if raw_paths:
                first_p = Path(raw_paths[0])
                phys_first = first_p if first_p.is_absolute() else (cwd / first_p)
                try:
                    if phys_first.exists():
                        resolved_first = phys_first.resolve()
                        start_dir = resolved_first if resolved_first.is_dir() else resolved_first.parent
                    else:
                        start_dir = cwd
                except OSError:
                    start_dir = cwd
            else:
                start_dir = cwd

            cfg, _ = load_config(cfg_path, start_dir=start_dir)
            effective_model = req.get("model") or cfg.model
            actual_name, nlp, rule_cache = srv.runtime.get_model(effective_model)

            engine = OccamEngine(
                model_name=actual_name,
                rule_paths=rule_paths,
                config_path=cfg_path,
                start_dir=start_dir,
                nlp=nlp,
                rule_cache=rule_cache,
            )

            findings = []
            for rp in raw_paths:
                for f in engine.check_target(rp, base_dir=cwd):
                    finding_dict: dict[str, Any] = {
                        "rule_id": f.rule_id,
                        "severity": f.severity,
                        "file": f.file,
                        "line": f.line,
                        "col": f.col,
                        "scope": f.scope,
                        "parser": f.parser,
                        "message": f.message,
                        "fix": f.fix,
                        "matched_text": f.matched_text,
                        "context_text": f.context_text,
                    }
                    if f.example:
                        finding_dict["example"] = f.example
                    findings.append(finding_dict)
            return {
                "ok": True,
                "model": actual_name,
                "findings": findings,
            }

        if action == "explain":
            from occam.config import load_config
            from occam.dsl import describe_token_aliases
            from occam.metrics import compute_span_metrics

            cwd = Path(req.get("cwd") or Path.cwd())
            raw_cfg = req.get("config")
            cfg_path = (Path(raw_cfg) if Path(raw_cfg).is_absolute() else (cwd / raw_cfg)) if raw_cfg else None
            cfg, _ = load_config(cfg_path, start_dir=cwd)
            effective_model = req.get("model") or cfg.model
            actual_name, nlp, _ = srv.runtime.get_model(effective_model)

            doc = nlp(str(req.get("text", "")))
            sentences = []
            for sent in doc.sents:
                metrics = {
                    k: v
                    for k, v in compute_span_metrics(sent).items()
                    if not k.startswith("_")
                }
                sentences.append(
                    {
                        "text": sent.text.strip(),
                        "tree": _serialize_tree_node(sent.root, describe_token_aliases),
                        "metrics": metrics,
                    }
                )
            return {
                "ok": True,
                "model": actual_name,
                "sentences": sentences,
            }

        if action == "synth":
            from occam.config import load_config
            from occam.engine import OccamEngine
            from occam.synth import (
                SynthError,
                get_valid_cached_examples,
                make_openai_chat_callable,
                probe_local_llm,
                resolve_examples_output_path,
                save_rule_examples,
                select_rules_for_synth,
                synthesize_for_rule,
                translate_rule_to_definition,
            )

            cwd = Path(req.get("cwd") or Path.cwd())
            raw_cfg = req.get("config")
            cfg_path = (Path(raw_cfg) if Path(raw_cfg).is_absolute() else (cwd / raw_cfg)) if raw_cfg else None
            raw_rules = req.get("rules")
            rule_paths = (
                [(Path(r) if Path(r).is_absolute() else (cwd / r)) for r in raw_rules]
                if raw_rules
                else None
            )
            raw_out = req.get("output")
            output_path = (
                (Path(raw_out) if Path(raw_out).is_absolute() else (cwd / raw_out))
                if raw_out
                else None
            )

            cfg, _ = load_config(cfg_path, start_dir=cwd)
            effective_model = req.get("model") or cfg.model
            actual_name, nlp, rule_cache = srv.runtime.get_model(effective_model)

            engine = OccamEngine(
                model_name=actual_name,
                rule_paths=rule_paths,
                config_path=cfg_path,
                start_dir=cwd,
                nlp=nlp,
                rule_cache=rule_cache,
            )

            selectors: list[str] | None = req.get("selectors") or None
            target_specs, all_compiled = select_rules_for_synth(engine, selectors=selectors, rule_paths=rule_paths)
            if not target_specs:
                raise SynthError(f"No rules matched selector(s): {selectors}")

            count = int(req.get("count") or 1)
            max_attempts = int(req.get("max_attempts") or 6)
            include_def = bool(req.get("include_definition"))
            save = bool(req.get("save", True))
            force = bool(req.get("force", False))

            llm_info: dict[str, Any] | None = None
            chat_fn = None

            results = []
            for spec in target_specs:
                cached = (
                    None
                    if force
                    else get_valid_cached_examples(
                        engine,
                        spec,
                        count=count,
                        sibling_compiled_rules=all_compiled,
                        output_path=output_path,
                    )
                )
                if cached is not None:
                    examples = cached
                    was_cached = True
                    saved_file = str(resolve_examples_output_path(spec, output_path))
                else:
                    if chat_fn is None:
                        llm_info = probe_local_llm(
                            base_url=req.get("llm_url") or cfg.llm.base_url,
                            model=req.get("llm_model") or cfg.llm.model,
                            auto_start_server=True,
                        )
                        if llm_info is None:
                            raise SynthError(
                                "No local LLM server reachable (checked localhost:1234 LM Studio, :8080 llama-server, :11434 Ollama). "
                                "Start LM Studio / llama-server or pass --llm-url."
                            )
                        chat_fn = make_openai_chat_callable(llm_info["base_url"], llm_info["model"])

                    examples = synthesize_for_rule(
                        engine,
                        spec,
                        chat_fn,
                        count=count,
                        max_attempts=max_attempts,
                        sibling_compiled_rules=all_compiled,
                    )
                    was_cached = False
                    saved_file = str(save_rule_examples(spec, examples, output_path)) if save else None

                entry: dict[str, Any] = {
                    "rule_id": spec.id,
                    "severity": spec.severity,
                    "scope": spec.scope,
                    "message": spec.message,
                    "fix": spec.fix,
                    "cached": was_cached,
                    "saved_to": saved_file,
                    "examples": [ex.to_dict() for ex in examples],
                }
                if include_def:
                    entry["definition"] = translate_rule_to_definition(spec)
                results.append(entry)

            return {
                "ok": True,
                "spacy_model": actual_name,
                "llm": llm_info or {},
                "results": results,
            }

        return {"ok": False, "error": f"Unknown daemon action: {action!r}"}


def run_daemon_server(
    *,
    state_dir: Path | None = None,
    model: str | None = None,
    config_path: str | None = None,
    idle_timeout: int = DEFAULT_IDLE_TIMEOUT,
    cwd: str | None = None,
) -> int:
    from occam.config import load_config

    sdir = resolve_state_dir(state_dir)
    base_cwd = Path(cwd).resolve() if cwd else Path.cwd().resolve()
    cfg_p = (
        (Path(config_path) if Path(config_path).is_absolute() else (base_cwd / config_path))
        if config_path
        else None
    )
    cfg, _ = load_config(cfg_p, start_dir=base_cwd)
    initial_model_pref = model or cfg.model

    runtime = _DaemonRuntime()
    actual_model, _, _ = runtime.get_model(initial_model_pref)
    runtime.default_model = actual_model

    token = secrets.token_hex(24)
    server = _OccamTCPServer(
        ("127.0.0.1", 0),
        _OccamRPCRequestHandler,
        token=token,
        runtime=runtime,
        idle_timeout=idle_timeout,
    )
    host, port = server.server_address
    pid = os.getpid()

    def _handle_sig(_signum: int, _frame: Any) -> None:
        server.should_shutdown = True

    signal.signal(signal.SIGTERM, _handle_sig)
    signal.signal(signal.SIGINT, _handle_sig)

    _write_state_atomic(
        sdir,
        {
            "v": PROTOCOL_VERSION,
            "pid": pid,
            "host": host,
            "port": port,
            "token": token,
            "started_at": server.started_at,
            "idle_timeout": idle_timeout,
            "default_model": actual_model,
            "code_hash": compute_code_hash(),
        },
    )

    try:
        while not server.should_shutdown:
            server.handle_request()
            if idle_timeout > 0 and (time.monotonic() - server.last_active_mono) >= idle_timeout:
                break
    finally:
        server.server_close()
        _remove_state_if_pid(sdir, pid)

    return 0


def _daemon_cli_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m occam.daemon")
    parser.add_argument("--serve", action="store_true", required=True)
    parser.add_argument("--state-dir", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--config", default=None)
    parser.add_argument("--idle-timeout", type=int, default=DEFAULT_IDLE_TIMEOUT)
    parser.add_argument("--cwd", default=None)
    args = parser.parse_args(argv)
    return run_daemon_server(
        state_dir=Path(args.state_dir) if args.state_dir else None,
        model=args.model,
        config_path=args.config,
        idle_timeout=args.idle_timeout,
        cwd=args.cwd,
    )


if __name__ == "__main__":
    sys.exit(_daemon_cli_main())
