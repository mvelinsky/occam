"""Occam CLI: `occam check`, `occam explain`, `occam parse`, `occam rules`, and `occam model`."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any

from occam.daemon import (
    DEFAULT_IDLE_TIMEOUT,
    DaemonError,
    DaemonExecutionError,
    DaemonUnavailableError,
    daemon_request,
    get_daemon_status,
    run_daemon_server,
    start_daemon,
    stop_daemon,
)

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
RED = "\033[31m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
GREEN = "\033[32m"

KNOWN_SUBCOMMANDS = {"check", "parse", "explain", "rules", "model", "synth", "examples"}


def _sev_color(sev: str) -> str:
    if sev == "error":
        return RED
    if sev == "warning":
        return YELLOW
    return CYAN


def _use_daemon(args: argparse.Namespace) -> bool:
    if getattr(args, "no_daemon", False):
        return False
    env_flag = os.environ.get("OCCAM_NO_DAEMON", "").strip().lower()
    return env_flag not in {"1", "true", "yes", "on"}


def _render_pretty(findings: list[dict[str, Any]]) -> str:
    if not findings:
        return f"{GREEN}✓ 0 findings. Razor clean.{RESET}"
    out: list[str] = []
    for f in findings:
        sev = str(f["severity"])
        color = _sev_color(sev)
        out.append(
            f"{BOLD}{f['file']}:{f['line']}:{f['col']}{RESET} "
            f"{color}{sev}{RESET} {BOLD}[{f['rule_id']}]{RESET} "
            f"{DIM}({f['parser']} -> {f['scope']}){RESET}"
        )
        out.append(f"  {f['message']}")
        out.append(
            f"  {DIM}match:{RESET} {color}{f['matched_text']!r}{RESET} in \"{f['context_text']}\""
        )
        if f.get("fix"):
            out.append(f"  {GREEN}razor:{RESET} {f['fix']}")
        out.append("")
    errs = sum(1 for f in findings if f["severity"] == "error")
    warns = sum(1 for f in findings if f["severity"] == "warning")
    infos = sum(1 for f in findings if f["severity"] == "info")
    out.append(
        f"{BOLD}{len(findings)} finding(s){RESET} "
        f"({RED}{errs} errors{RESET}, {YELLOW}{warns} warnings{RESET}, {CYAN}{infos} info{RESET})"
    )
    return "\n".join(out)


def _render_compact(findings: list[dict[str, Any]]) -> str:
    return "\n".join(
        f"{f['file']}:{f['line']}:{f['col']}: {f['severity']} [{f['rule_id']}] {f['message']} ({f['matched_text']!r})"
        for f in findings
    )


def _render_serialized_tree_node(
    node: dict[str, Any],
    prefix: str = "",
    is_last: bool = True,
    is_root: bool = True,
) -> list[str]:
    aliases = node.get("aliases") or []
    alias_str = f" {CYAN}{{{', '.join(aliases)}}}{RESET}" if aliases else ""
    connector = "" if is_root else ("└─" if is_last else "├─")
    edge_str = "" if is_root else f"{YELLOW}>{node['dep']}{RESET} "
    line = (
        f"{prefix}{connector}{edge_str}{BOLD}{node['text']!r}{RESET} "
        f"{DIM}(@{node['lemma']}, POS={node['pos']}, TAG={node['tag']}){RESET}{alias_str}"
    )
    lines = [line]
    children: list[dict[str, Any]] = list(node.get("children") or [])
    next_prefix = prefix + ("" if is_root else ("   " if is_last else "│  "))
    for idx, ch in enumerate(children):
        lines.extend(
            _render_serialized_tree_node(
                ch,
                next_prefix,
                idx == len(children) - 1,
                is_root=False,
            )
        )
    return lines


def _explain_in_process(text: str, model: str | None, config_path: str | None) -> list[dict[str, Any]]:
    from occam.config import load_config
    from occam.daemon import _serialize_tree_node
    from occam.dsl import describe_token_aliases
    from occam.engine import load_spacy_model
    from occam.metrics import compute_span_metrics

    cfg_p = Path(config_path) if config_path else None
    cfg, _ = load_config(cfg_p)
    nlp = load_spacy_model(model or cfg.model)
    doc = nlp(text)
    sentences: list[dict[str, Any]] = []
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
    return sentences


def cmd_explain(args: argparse.Namespace) -> int:
    sentences: list[dict[str, Any]] | None = None
    if _use_daemon(args):
        try:
            resp = daemon_request(
                {
                    "action": "explain",
                    "cwd": str(Path.cwd().resolve()),
                    "text": args.text,
                    "model": args.model,
                    "config": args.config,
                },
                auto_start=True,
                model=args.model,
                config_path=args.config,
                cwd=str(Path.cwd().resolve()),
            )
            sentences = list(resp.get("sentences") or [])
        except DaemonExecutionError as exc:
            print(f"{RED}error:{RESET} {exc}", file=sys.stderr)
            return 2
        except DaemonUnavailableError:
            sentences = None

    if sentences is None:
        try:
            sentences = _explain_in_process(args.text, args.model, args.config)
        except Exception as exc:
            print(f"{RED}error:{RESET} {exc}", file=sys.stderr)
            return 2

    for idx, sent in enumerate(sentences, start=1):
        print(f"{BOLD}Sentence #{idx}:{RESET} {sent['text']}\n")
        for line in _render_serialized_tree_node(sent["tree"]):
            print("  " + line)
        metrics_str = ", ".join(f"{k}={v}" for k, v in sent["metrics"].items())
        print(f"\n  {BOLD}metrics:{RESET} {DIM}{metrics_str}{RESET}\n")
    return 0


def cmd_parse(args: argparse.Namespace) -> int:
    from occam.config import load_config
    from occam.extract import extract_with_parser

    cfg_path = Path(args.config) if args.config else None
    target = Path(args.file).resolve()
    search_dir = target if target.is_dir() else target.parent
    config, config_file = load_config(cfg_path, start_dir=search_dir)
    route = config.parser_for_path(target)
    if route is None:
        print(f"{RED}No parser configured in {config_file} for extension {target.suffix!r}{RESET}")
        return 1
    parser_kind, pconf = route
    slots = extract_with_parser(target, parser_kind, attribute=pconf.attribute)
    print(
        f"{BOLD}File:{RESET} {target}  "
        f"{BOLD}Config:{RESET} {DIM}{config_file}{RESET}  "
        f"{BOLD}Parser:{RESET} {CYAN}{parser_kind}{RESET}  "
        f"{BOLD}Rules:{RESET} {DIM}{', '.join(pconf.rules)}{RESET}\n"
    )
    for s in slots:
        paired = f" {DIM}(title={s.paired_title!r}){RESET}" if s.paired_title else ""
        print(f"  {BOLD}{s.line}:{s.col}{RESET} {YELLOW}[{s.scope}]{RESET}{paired} {s.clean_text}")
    print(f"\n{BOLD}{len(slots)} slot(s) extracted.{RESET}")
    return 0


def cmd_rules(args: argparse.Namespace) -> int:
    from occam.config import load_config, resolve_rule_path
    from occam.engine import load_rule_file, load_rules
    from occam.synth import translate_rule_to_definition

    expand = bool(getattr(args, "expand", False))

    if args.rules:
        specs = load_rules([Path(p) for p in args.rules])
        for r in specs:
            color = _sev_color(r.severity)
            scopes = ", ".join(r.scope)
            print(f"{color}{r.severity:7}{RESET} {BOLD}{r.id:34}{RESET} {DIM}[{scopes}]{RESET}  {r.message}")
            if expand:
                indented = "\n".join("    " + ln for ln in translate_rule_to_definition(r).splitlines())
                print(f"{DIM}{indented}{RESET}\n")
        print(f"\n{BOLD}{len(specs)} rules loaded.{RESET}")
        return 0

    cfg_path = Path(args.config) if args.config else None
    config, config_file = load_config(cfg_path)
    print(f"{BOLD}Config:{RESET} {config_file}\n")
    total = 0
    for parser_kind, pconf in config.parsers.items():
        exts = ", ".join(pconf.extensions)
        print(f"{BOLD}{CYAN}{parser_kind}{RESET} {DIM}({exts}) -> {', '.join(pconf.rules)}{RESET}")
        seen: set[str] = set()
        disabled = set(config.disable) | set(pconf.disable)
        for raw_r in pconf.rules:
            rpath = resolve_rule_path(raw_r, config_file)
            for r in load_rule_file(rpath):
                if r.id in seen or r.id in disabled:
                    continue
                seen.add(r.id)
                total += 1
                color = _sev_color(r.severity)
                scopes = ", ".join(r.scope)
                print(f"  {color}{r.severity:7}{RESET} {BOLD}{r.id:34}{RESET} {DIM}[{scopes}]{RESET}")
                if expand:
                    indented = "\n".join("      " + ln for ln in translate_rule_to_definition(r).splitlines())
                    print(f"{DIM}{indented}{RESET}\n")
        print()
    return 0


def _resolve_specs_without_spacy(
    selectors: list[str] | None,
    rule_files: list[str] | None,
    config_file_arg: str | None,
) -> list[Any]:
    from fnmatch import fnmatch
    from occam.config import load_config, resolve_rule_path
    from occam.engine import load_rule_file, load_rules

    if rule_files:
        specs = load_rules([Path(p) for p in rule_files])
    else:
        cfg_p = Path(config_file_arg) if config_file_arg else None
        config, cfg_file = load_config(cfg_p)
        specs = []
        seen: set[str] = set()
        for pconf in config.parsers.values():
            disabled = set(config.disable) | set(pconf.disable)
            for raw_r in pconf.rules:
                rpath = resolve_rule_path(raw_r, cfg_file)
                for r in load_rule_file(rpath):
                    if r.id in seen or r.id in disabled:
                        continue
                    seen.add(r.id)
                    specs.append(r)

    if not selectors:
        return specs

    return [
        s
        for s in specs
        if any(s.id == sel or fnmatch(s.id, sel) or s.id.endswith(f".{sel}") for sel in selectors)
    ]


def _render_synth_entry_pretty(entry: dict[str, Any]) -> str:
    sev = str(entry["severity"])
    color = _sev_color(sev)
    scopes = ", ".join(entry.get("scope") or [])
    lines = [
        f"{color}{sev}{RESET} {BOLD}[{entry['rule_id']}]{RESET} {DIM}({scopes}){RESET}",
        f"  {DIM}{entry['message']}{RESET}",
    ]
    if entry.get("definition"):
        indented_def = "\n".join("    " + ln for ln in str(entry["definition"]).splitlines())
        lines.append(f"{DIM}{indented_def}{RESET}")
    for ex in entry.get("examples") or []:
        att = ex.get("attempts", 1)
        att_label = "1 attempt" if att == 1 else f"{att} attempts"
        if ex.get("paired_title"):
            lines.append(f"  {DIM}title:{RESET} {ex['paired_title']!r}")
        lines.append(f"  {RED}✗ bad:{RESET}   \"{ex['bad']}\"")
        lines.append(
            f"    {DIM}match:{RESET} {color}{ex['matched_text']!r}{RESET} "
            f"{GREEN}(✓ verified in {att_label}){RESET}"
        )
        lines.append(f"  {GREEN}✓ razor:{RESET} \"{ex['good']}\" {DIM}(✓ 0 findings){RESET}")
    lines.append("")
    return "\n".join(lines)


def cmd_synth(args: argparse.Namespace) -> int:
    from occam.synth import SynthError, translate_rule_to_definition

    selectors = list(args.selectors) if args.selectors else None
    try:
        target_specs = _resolve_specs_without_spacy(selectors, args.rules, args.config)
    except Exception as exc:
        print(f"{RED}error:{RESET} {exc}", file=sys.stderr)
        return 2

    if not target_specs:
        print(f"{RED}error:{RESET} No rules matched selector(s): {selectors}", file=sys.stderr)
        return 2

    if args.definition:
        defs = [
            {
                "rule_id": s.id,
                "severity": s.severity,
                "scope": s.scope,
                "definition": translate_rule_to_definition(s),
            }
            for s in target_specs
        ]
        if args.format == "json":
            print(json.dumps(defs, indent=2))
        elif args.format == "yaml":
            import yaml

            print(yaml.safe_dump(defs, sort_keys=False, allow_unicode=True))
        else:
            for item in defs:
                print(f"{BOLD}{CYAN}=== {item['rule_id']} ==={RESET}")
                print(item["definition"])
                print()
        return 0

    all_results: list[dict[str, Any]] = []
    printed_banner = False
    use_daemon = _use_daemon(args)

    in_proc_ctx: tuple[Any, Any, Any, dict[str, Any]] | None = None

    for spec in target_specs:
        entry: dict[str, Any] | None = None
        spacy_model_name = ""
        llm_meta: dict[str, Any] = {}

        if use_daemon:
            cwd = str(Path.cwd().resolve())
            try:
                resp = daemon_request(
                    {
                        "action": "synth",
                        "cwd": cwd,
                        "selectors": [spec.id],
                        "rules": list(args.rules) if args.rules else None,
                        "config": args.config,
                        "model": args.model,
                        "llm_url": args.llm_url,
                        "llm_model": args.llm_model,
                        "count": args.count,
                        "max_attempts": args.max_attempts,
                        "include_definition": args.show_definition,
                    },
                    auto_start=True,
                    model=args.model,
                    config_path=args.config,
                    cwd=cwd,
                    read_timeout=180.0,
                )
                spacy_model_name = str(resp.get("spacy_model") or "")
                llm_meta = dict(resp.get("llm") or {})
                res_list = list(resp.get("results") or [])
                if res_list:
                    entry = res_list[0]
            except DaemonExecutionError as exc:
                print(f"{RED}error:{RESET} {exc}", file=sys.stderr)
                return 2
            except DaemonUnavailableError:
                use_daemon = False

        if entry is None:
            try:
                if in_proc_ctx is None:
                    from occam.engine import OccamEngine
                    from occam.synth import (
                        make_openai_chat_callable,
                        probe_local_llm,
                        select_rules_for_synth,
                    )

                    rule_paths = [Path(p) for p in args.rules] if args.rules else None
                    cfg_path = Path(args.config) if args.config else None
                    engine = OccamEngine(model_name=args.model, rule_paths=rule_paths, config_path=cfg_path)
                    _, all_compiled = select_rules_for_synth(engine, rule_paths=rule_paths)
                    llm_found = probe_local_llm(
                        base_url=args.llm_url or engine.config.llm.base_url,
                        model=args.llm_model or engine.config.llm.model,
                        auto_start_server=True,
                    )
                    if llm_found is None:
                        raise SynthError(
                            "No local LLM server reachable (checked localhost:1234 LM Studio, :8080 llama-server, :11434 Ollama). "
                            "Start LM Studio / llama-server or pass --llm-url."
                        )
                    chat_fn = make_openai_chat_callable(llm_found["base_url"], llm_found["model"])
                    in_proc_ctx = (engine, all_compiled, chat_fn, llm_found)

                from occam.synth import synthesize_for_rule

                engine, all_compiled, chat_fn, llm_meta = in_proc_ctx
                spacy_model_name = f"{engine.nlp.meta.get('lang', 'en')}_{engine.nlp.meta.get('name', 'sm')}"
                examples = synthesize_for_rule(
                    engine,
                    spec,
                    chat_fn,
                    count=args.count,
                    max_attempts=args.max_attempts,
                    sibling_compiled_rules=all_compiled,
                )
                entry = {
                    "rule_id": spec.id,
                    "severity": spec.severity,
                    "scope": spec.scope,
                    "message": spec.message,
                    "fix": spec.fix,
                    "examples": [ex.to_dict() for ex in examples],
                }
                if args.show_definition:
                    entry["definition"] = translate_rule_to_definition(spec)
            except Exception as exc:
                print(f"{RED}error:{RESET} {exc}", file=sys.stderr)
                return 2

        all_results.append(entry)
        if args.format == "pretty":
            if not printed_banner:
                print(
                    f"{BOLD}Generator:{RESET} {CYAN}{llm_meta.get('model')}{RESET} "
                    f"{DIM}@ {llm_meta.get('base_url')}{RESET}  "
                    f"{BOLD}Verifier:{RESET} {CYAN}{spacy_model_name}{RESET}\n",
                    flush=True,
                )
                printed_banner = True
            print(_render_synth_entry_pretty(entry), end="", flush=True)

    if args.format == "json":
        print(json.dumps(all_results, indent=2))
    elif args.format == "yaml":
        import yaml

        print(yaml.safe_dump(all_results, sort_keys=False, allow_unicode=True))
    elif all_results:
        total_pairs = sum(len(r.get("examples") or []) for r in all_results)
        print(f"{GREEN}✓ {total_pairs} verified example pair(s) across {len(all_results)} rule(s).{RESET}")

    return 0


def _check_in_process(args: argparse.Namespace) -> list[dict[str, Any]]:
    from occam.engine import OccamEngine

    rule_paths = [Path(p) for p in args.rules] if args.rules else None
    cfg_path = Path(args.config) if args.config else None
    engine = OccamEngine(model_name=args.model, rule_paths=rule_paths, config_path=cfg_path)
    payload: list[dict[str, Any]] = []
    for raw_target in args.paths:
        for f in engine.check_path(Path(raw_target)):
            payload.append(
                {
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
            )
    return payload


def cmd_check(args: argparse.Namespace) -> int:
    findings: list[dict[str, Any]] | None = None
    if _use_daemon(args):
        cwd = str(Path.cwd().resolve())
        try:
            resp = daemon_request(
                {
                    "action": "check",
                    "cwd": cwd,
                    "paths": list(args.paths),
                    "model": args.model,
                    "config": args.config,
                    "rules": list(args.rules) if args.rules else None,
                },
                auto_start=True,
                model=args.model,
                config_path=args.config,
                cwd=cwd,
            )
            findings = list(resp.get("findings") or [])
        except DaemonExecutionError as exc:
            print(f"{RED}error:{RESET} {exc}", file=sys.stderr)
            return 2
        except DaemonUnavailableError:
            findings = None

    if findings is None:
        try:
            findings = _check_in_process(args)
        except Exception as exc:
            print(f"{RED}error:{RESET} {exc}", file=sys.stderr)
            return 2

    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "compact":
        out = _render_compact(findings)
        if out:
            print(out)
    else:
        print(_render_pretty(findings))

    has_errors = any(f["severity"] == "error" for f in findings)
    has_warnings = any(f["severity"] == "warning" for f in findings)
    if has_errors or (args.strict and has_warnings):
        return 1
    return 0


def _print_daemon_status(
    status: dict[str, Any] | None,
    *,
    fmt: str = "pretty",
    headline: str | None = None,
    llm_info: dict[str, Any] | None = None,
) -> None:
    if fmt == "json":
        if status is None:
            payload: dict[str, Any] = {"running": False}
            if llm_info is not None:
                payload["llm"] = llm_info
            print(json.dumps(payload, indent=2))
        else:
            out = {"running": True, **{k: v for k, v in status.items() if k != "ok"}}
            if llm_info is not None:
                out["llm"] = llm_info
            print(json.dumps(out, indent=2))
        return

    if status is None:
        print(f"{DIM}○ Occam model daemon is stopped (auto-starts on first check/explain).{RESET}")
    else:
        models = ", ".join(status.get("loaded_models") or []) or status.get("default_model", "none")
        banner = headline or "Occam model daemon running"
        idle_to = status.get("idle_timeout", 0)
        idle_str = f"{status.get('idle_seconds', 0)}s / {idle_to}s" if idle_to else f"{status.get('idle_seconds', 0)}s (no timeout)"
        print(
            f"{GREEN}✓ {banner}{RESET} "
            f"{DIM}(pid {status['pid']} @ {status['host']}:{status['port']}){RESET}"
        )
        print(
            f"  {BOLD}models:{RESET} {CYAN}{models}{RESET}  "
            f"{BOLD}requests:{RESET} {status.get('requests_served', 0)}  "
            f"{BOLD}rulepacks:{RESET} {status.get('cached_rule_files', 0)}  "
            f"{BOLD}uptime:{RESET} {status.get('uptime_seconds', 0)}s  "
            f"{BOLD}idle:{RESET} {DIM}{idle_str}{RESET}"
        )

    if llm_info is not None:
        vram_tag = "loaded in VRAM" if llm_info.get("loaded_in_vram") else "available"
        print(
            f"  {BOLD}local llm:{RESET} {CYAN}{llm_info['model']}{RESET} "
            f"{DIM}@ {llm_info['base_url']} ({vram_tag}){RESET}"
        )


def cmd_model(args: argparse.Namespace) -> int:
    action = args.model_action or "status"
    fmt = getattr(args, "format", "pretty")

    try:
        if action == "status":
            from occam.synth import probe_local_llm

            status = get_daemon_status()
            llm_info = probe_local_llm()
            _print_daemon_status(status, fmt=fmt, llm_info=llm_info)
            return 0

        if action == "start":
            if getattr(args, "foreground", False):
                return run_daemon_server(
                    model=args.model,
                    config_path=args.config,
                    idle_timeout=args.idle_timeout,
                    cwd=str(Path.cwd().resolve()),
                )
            status, newly_started = start_daemon(
                model=args.model,
                config_path=args.config,
                idle_timeout=args.idle_timeout,
                cwd=str(Path.cwd().resolve()),
            )
            headline = "Started Occam model daemon" if newly_started else "Occam model daemon already warm"
            _print_daemon_status(status, fmt=fmt, headline=headline)
            return 0

        if action == "stop":
            stopped = stop_daemon()
            if fmt == "json":
                print(json.dumps(stopped or {"stopped": False}, indent=2))
            elif stopped:
                print(f"{GREEN}✓ Stopped Occam model daemon{RESET} {DIM}(pid {stopped['pid']}){RESET}")
            else:
                print(f"{DIM}○ Occam model daemon was not running.{RESET}")
            return 0

        if action == "restart":
            stop_daemon()
            status, _ = start_daemon(
                model=args.model,
                config_path=args.config,
                idle_timeout=args.idle_timeout,
                cwd=str(Path.cwd().resolve()),
            )
            _print_daemon_status(status, fmt=fmt, headline="Restarted Occam model daemon")
            return 0

    except DaemonError as exc:
        print(f"{RED}error:{RESET} {exc}", file=sys.stderr)
        return 2

    print(f"{RED}Unknown model action: {action!r}{RESET}", file=sys.stderr)
    return 2


def _inject_default_check_subcommand(raw_args: list[str]) -> list[str]:
    idx = 0
    n = len(raw_args)
    while idx < n:
        tok = raw_args[idx]
        if tok in {"-h", "--help"}:
            return raw_args
        if tok == "--no-daemon":
            idx += 1
            continue
        if tok in {"--model", "-c", "--config"}:
            idx += 2
            continue
        if tok.startswith("--model=") or tok.startswith("--config="):
            idx += 1
            continue
        if tok.startswith("-"):
            # Subcommand flag like -r / -f / --strict passed directly to implicit `check`
            return [*raw_args[:idx], "check", *raw_args[idx:]]
        if tok in KNOWN_SUBCOMMANDS:
            return raw_args
        return [*raw_args[:idx], "check", *raw_args[idx:]]
    return raw_args


def main(argv: list[str] | None = None) -> int:
    raw_args = _inject_default_check_subcommand(list(sys.argv[1:] if argv is None else argv))

    parser = argparse.ArgumentParser(
        prog="occam",
        description="Occam: syntax-tree prose, Typst, and UI microcopy linter.",
    )
    parser.add_argument("--model", default=None, help="spaCy model name (e.g. auto, en_core_web_sm, en_core_web_trf)")
    parser.add_argument("-c", "--config", default=None, help="Path to occam.yaml configuration file")
    parser.add_argument(
        "--no-daemon",
        action="store_true",
        help="Run spaCy in-process without starting or reusing the background model daemon",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="Lint files or directories (auto-routes .md, .typ, .tsx, etc.)")
    p_check.add_argument("paths", nargs="+", help="Files or directories to check")
    p_check.add_argument("-r", "--rules", action="append", help="Override YAML rule file or directory")
    p_check.add_argument("-f", "--format", choices=["pretty", "compact", "json"], default="pretty")
    p_check.add_argument("--strict", action="store_true", help="Exit non-zero on warnings as well as errors")
    p_check.set_defaults(func=cmd_check)

    p_parse = sub.add_parser("parse", help="Inspect which parser & slots Occam extracts for a file")
    p_parse.add_argument("file", help="Path to .md, .typ, .tsx, .vue, or .html file")
    p_parse.set_defaults(func=cmd_parse)

    p_explain = sub.add_parser("explain", help="Print the syntax tree, DSL aliases, and metrics for a sentence")
    p_explain.add_argument("text", help="Sentence or UI string to inspect")
    p_explain.set_defaults(func=cmd_explain)

    p_rules = sub.add_parser("rules", help="List active parsers and YAML rules from occam.yaml")
    p_rules.add_argument("-r", "--rules", action="append", help="Inspect a specific YAML rule file")
    p_rules.add_argument(
        "--expand",
        action="store_true",
        help="Translate each YAML rule into its full expanded linguistic & metric definition",
    )
    p_rules.set_defaults(func=cmd_rules)

    p_synth = sub.add_parser(
        "synth",
        aliases=["examples"],
        help="Translate YAML rules into full definitions and synthesize engine-verified examples via local LLM",
    )
    p_synth.add_argument(
        "selectors",
        nargs="*",
        help="Optional rule IDs or globs (e.g. prose.trailing-the-way, prose.*, ui.*). Defaults to all active rules.",
    )
    p_synth.add_argument("-r", "--rules", action="append", help="Override YAML rule file or directory")
    p_synth.add_argument("-n", "--count", type=int, default=1, help="Verified (bad, good) pairs per rule (default: 1)")
    p_synth.add_argument(
        "--max-attempts",
        type=int,
        default=4,
        help="Max closed-loop spaCy repair rounds per rule (default: 4)",
    )
    p_synth.add_argument(
        "-d",
        "--definition",
        action="store_true",
        help="Print only the translated full rule definition(s) without calling an LLM",
    )
    p_synth.add_argument(
        "--show-definition",
        action="store_true",
        help="Print the translated full rule definition alongside synthesized examples",
    )
    p_synth.add_argument("--llm-url", default=None, help="OpenAI-compatible local LLM base URL (default: auto)")
    p_synth.add_argument("--llm-model", default=None, help="Local LLM model ID (default: auto, prefers VRAM-loaded)")
    p_synth.add_argument("-f", "--format", choices=["pretty", "json", "yaml"], default="pretty")
    p_synth.set_defaults(func=cmd_synth)

    p_model = sub.add_parser("model", help="Manage persistent warm spaCy model daemon (start, stop, status, restart)")
    model_sub = p_model.add_subparsers(dest="model_action")

    p_m_status = model_sub.add_parser("status", help="Show running model daemon status")
    p_m_status.add_argument("-f", "--format", choices=["pretty", "json"], default="pretty")

    p_m_start = model_sub.add_parser("start", help="Start the persistent model daemon (idempotent)")
    p_m_start.add_argument(
        "--idle-timeout",
        type=int,
        default=DEFAULT_IDLE_TIMEOUT,
        help=f"Auto-stop after N idle seconds (default: {DEFAULT_IDLE_TIMEOUT}, 0 = never)",
    )
    p_m_start.add_argument("--foreground", action="store_true", help="Run daemon server in foreground")
    p_m_start.add_argument("-f", "--format", choices=["pretty", "json"], default="pretty")

    p_m_stop = model_sub.add_parser("stop", help="Stop the persistent model daemon")
    p_m_stop.add_argument("-f", "--format", choices=["pretty", "json"], default="pretty")

    p_m_restart = model_sub.add_parser("restart", help="Restart the persistent model daemon")
    p_m_restart.add_argument(
        "--idle-timeout",
        type=int,
        default=DEFAULT_IDLE_TIMEOUT,
        help=f"Auto-stop after N idle seconds (default: {DEFAULT_IDLE_TIMEOUT}, 0 = never)",
    )
    p_m_restart.add_argument("-f", "--format", choices=["pretty", "json"], default="pretty")

    p_model.set_defaults(func=cmd_model)

    args = parser.parse_args(raw_args)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
