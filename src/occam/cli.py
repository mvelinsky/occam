"""Occam CLI: `occam check`, `occam explain`, `occam parse`, `occam rules`, and `occam model`."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

from occam import __version__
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
UNDERLINE = "\033[4m"
RED = "\033[31m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
GREEN = "\033[32m"

KNOWN_SUBCOMMANDS = {"check", "parse", "explain", "rules", "model", "synth", "examples", "ui"}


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


def _find_highlight_spans(ctx: str, mt: str) -> tuple[list[tuple[int, int]], bool]:
    """Locate `mt` inside single-line `ctx`; return `(spans, is_whole_unit)`."""
    if not mt or mt == ctx:
        return ([(0, len(ctx))], True)

    if " … " not in mt:
        idx = ctx.find(mt)
        if idx == -1:
            idx = ctx.lower().find(mt.lower())
        if idx != -1:
            return ([(idx, idx + len(mt))], False)
        return ([(0, len(ctx))], True)

    spans: list[tuple[int, int]] = []
    cursor = 0
    for piece in (p for p in mt.split(" … ") if p):
        s_idx = -1
        if piece[0].isalnum() and piece[-1].isalnum():
            m = re.search(rf"\b{re.escape(piece)}\b", ctx[cursor:], flags=re.IGNORECASE)
            if m is not None:
                s_idx = cursor + m.start()
        if s_idx == -1:
            s_idx = ctx.find(piece, cursor)
        if s_idx == -1:
            s_idx = ctx.lower().find(piece.lower(), cursor)
        if s_idx != -1:
            end = s_idx + len(piece)
            spans.append((s_idx, end))
            cursor = end

    if not spans:
        return ([(0, len(ctx))], True)
    return (spans, False)


def _highlight_context(context_text: str, matched_text: str, color: str, max_width: int = 150) -> str:
    ctx = " ".join(str(context_text).split())
    mt = " ".join(str(matched_text).split())
    if not ctx:
        return ""

    spans, is_whole = _find_highlight_spans(ctx, mt)
    first_s, last_e = spans[0][0], spans[-1][1]

    win_lo, win_hi = 0, len(ctx)
    if len(ctx) > max_width:
        if last_e - first_s >= max_width:
            win_lo = first_s
            win_hi = min(len(ctx), first_s + max_width)
            if win_hi < len(ctx):
                sp = ctx.rfind(" ", win_lo + 40, win_hi)
                if sp != -1:
                    win_hi = sp
        else:
            pad = (max_width - (last_e - first_s)) // 2
            win_lo = max(0, first_s - pad)
            win_hi = min(len(ctx), last_e + pad)
            if win_lo > 0:
                sp = ctx.find(" ", win_lo, first_s)
                if sp != -1:
                    win_lo = sp + 1
            if win_hi < len(ctx):
                sp = ctx.rfind(" ", last_e, win_hi)
                if sp != -1:
                    win_hi = sp

    sub = ctx[win_lo:win_hi]
    prefix = f"{DIM}…{RESET}" if win_lo > 0 else ""
    suffix = f"{DIM}…{RESET}" if win_hi < len(ctx) else ""

    if is_whole:
        return f"{prefix}{UNDERLINE}{color}{sub}{RESET}{suffix}"

    style = f"{BOLD}{UNDERLINE}{color}"
    parts: list[str] = [prefix]
    pos = 0
    for s, e in spans:
        cs = max(0, s - win_lo)
        ce = min(len(sub), e - win_lo)
        if ce <= cs or cs < pos:
            continue
        if cs > pos:
            parts.append(sub[pos:cs])
        parts.append(f"{style}{sub[cs:ce]}{RESET}")
        pos = ce
    if pos < len(sub):
        parts.append(sub[pos:])
    parts.append(suffix)
    return "".join(parts)


def _render_pretty(findings: list[dict[str, Any]], *, verbose: bool = False) -> str:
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
        out.append(f"  {_highlight_context(f['context_text'], f['matched_text'], color)}")
        if verbose:
            out.append(f"  {DIM}{f['message']}{RESET}")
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


def _print_rule_examples_block(r: Any, indent: str) -> None:
    for ex in getattr(r, "examples", None) or []:
        t_prefix = f"{DIM}[title={ex.paired_title!r}]{RESET} " if ex.paired_title else ""
        bad_lines = str(ex.bad).splitlines()
        good_lines = str(ex.good).splitlines()
        if len(bad_lines) <= 1:
            print(f"{indent}{RED}✗{RESET} {t_prefix}\"{ex.bad}\"")
        else:
            print(f"{indent}{RED}✗{RESET} {t_prefix}\"{bad_lines[0]}")
            for ln in bad_lines[1:-1]:
                print(f"{indent}  {ln}")
            print(f"{indent}  {bad_lines[-1]}\"")
        if len(good_lines) <= 1:
            print(f"{indent}{GREEN}✓{RESET} \"{ex.good}\"")
        else:
            print(f"{indent}{GREEN}✓{RESET} \"{good_lines[0]}")
            for ln in good_lines[1:-1]:
                print(f"{indent}  {ln}")
            print(f"{indent}  {good_lines[-1]}\"")


def cmd_rules(args: argparse.Namespace) -> int:
    from fnmatch import fnmatch
    from occam.config import is_rule_disabled, load_config, resolve_rule_path
    from occam.engine import RuleSpec, load_rule_file, load_rules, spec_matches_parser
    from occam.synth import translate_rule_to_definition

    expand = bool(getattr(args, "expand", False))
    show_examples = not bool(getattr(args, "no_examples", False))
    selectors: list[str] = list(getattr(args, "selectors", None) or [])
    fmt = getattr(args, "format", "pretty")

    def _matches(rule_id: str) -> bool:
        if not selectors:
            return True
        return any(
            rule_id == sel or fnmatch(rule_id, sel) or rule_id.endswith(f".{sel}")
            for sel in selectors
        )

    if fmt == "json":
        specs = _resolve_specs_without_spacy(selectors or None, args.rules, args.config)
        payload = [
            {
                "id": r.id,
                "severity": r.severity,
                "scope": r.scope,
                "message": r.message,
                "fix": r.fix,
                "examples": [ex.to_brief_dict() for ex in r.examples],
                **({"definition": translate_rule_to_definition(r)} if expand else {}),
            }
            for r in specs
        ]
        print(json.dumps(payload, indent=2))
        return 0

    if args.rules:
        specs = [r for r in load_rules([Path(p) for p in args.rules]) if _matches(r.id)]
        for r in specs:
            color = _sev_color(r.severity)
            scopes = ", ".join(r.scope)
            print(f"{color}{r.severity:7}{RESET} {BOLD}{r.id:34}{RESET} {DIM}[{scopes}]{RESET}  {r.message}")
            if show_examples and r.examples:
                _print_rule_examples_block(r, "    ")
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
        seen: set[str] = set()
        disabled = [*config.disable, *pconf.disable]
        matched_in_parser = []
        for raw_r in pconf.rules:
            rpath = resolve_rule_path(raw_r, config_file)
            for r in load_rule_file(rpath):
                if (
                    r.id in seen
                    or is_rule_disabled(r.id, disabled)
                    or not spec_matches_parser(r, parser_kind)
                    or not _matches(r.id)
                ):
                    continue
                seen.add(r.id)
                matched_in_parser.append(r)
        for raw_inline in config.rules:
            r = RuleSpec.model_validate(raw_inline)
            if (
                r.id in seen
                or is_rule_disabled(r.id, disabled)
                or not spec_matches_parser(r, parser_kind)
                or not _matches(r.id)
            ):
                continue
            seen.add(r.id)
            matched_in_parser.append(r)

        if not matched_in_parser and selectors:
            continue

        exts = ", ".join(pconf.extensions)
        print(f"{BOLD}{CYAN}{parser_kind}{RESET} {DIM}({exts}) -> {', '.join(pconf.rules)}{RESET}")
        for r in matched_in_parser:
            total += 1
            color = _sev_color(r.severity)
            scopes = ", ".join(r.scope)
            print(f"  {color}{r.severity:7}{RESET} {BOLD}{r.id:34}{RESET} {DIM}[{scopes}]{RESET}")
            if selectors:
                print(f"    {DIM}{r.message}{RESET}")
                if r.fix:
                    print(f"    {GREEN}razor:{RESET} {r.fix}")
            if show_examples and r.examples:
                _print_rule_examples_block(r, "    ")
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
    from occam.config import is_rule_disabled, load_config, resolve_rule_path
    from occam.engine import RuleSpec, load_rule_file, load_rules

    if rule_files:
        specs = load_rules([Path(p) for p in rule_files])
    else:
        cfg_p = Path(config_file_arg) if config_file_arg else None
        config, cfg_file = load_config(cfg_p)
        specs = []
        seen: set[str] = set()
        for pconf in config.parsers.values():
            disabled = [*config.disable, *pconf.disable]
            for raw_r in pconf.rules:
                rpath = resolve_rule_path(raw_r, cfg_file)
                for r in load_rule_file(rpath):
                    if r.id in seen or is_rule_disabled(r.id, disabled):
                        continue
                    seen.add(r.id)
                    specs.append(r)
            for raw_inline in config.rules:
                r = RuleSpec.model_validate(raw_inline)
                if r.id in seen or is_rule_disabled(r.id, disabled):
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
    cached_badge = f" {DIM}[up-to-date in {Path(entry['saved_to']).name}]{RESET}" if entry.get("cached") and entry.get("saved_to") else ""
    lines = [
        f"{color}{sev}{RESET} {BOLD}[{entry['rule_id']}]{RESET} {DIM}({scopes}){RESET}{cached_badge}",
        f"  {DIM}{entry['message']}{RESET}",
    ]
    if entry.get("definition"):
        indented_def = "\n".join("    " + ln for ln in str(entry["definition"]).splitlines())
        lines.append(f"{DIM}{indented_def}{RESET}")
    for ex in entry.get("examples") or []:
        att = int(ex.get("attempts", 1))
        if att == 0:
            att_label = "verified from cache"
        elif att == 1:
            att_label = "verified in 1 attempt"
        else:
            att_label = f"verified in {att} attempts"
        if ex.get("paired_title"):
            lines.append(f"  {DIM}title:{RESET} {ex['paired_title']!r}")
        lines.append(f"  {RED}✗ bad:{RESET}   \"{ex['bad']}\"")
        lines.append(
            f"    {DIM}match:{RESET} {color}{ex['matched_text']!r}{RESET} "
            f"{GREEN}(✓ {att_label}){RESET}"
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
    save = not bool(args.no_save)
    force = bool(args.force)
    out_arg = args.output

    in_proc_ctx: tuple[Any, Any] | None = None
    in_proc_llm: tuple[Any, dict[str, Any]] | None = None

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
                        "save": save,
                        "force": force,
                        "output": out_arg,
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
                from occam.engine import OccamEngine
                from occam.synth import (
                    get_valid_cached_examples,
                    make_openai_chat_callable,
                    probe_local_llm,
                    resolve_examples_output_path,
                    save_rule_examples,
                    select_rules_for_synth,
                    synthesize_for_rule,
                )

                if in_proc_ctx is None:
                    rule_paths = [Path(p) for p in args.rules] if args.rules else None
                    cfg_path = Path(args.config) if args.config else None
                    engine = OccamEngine(model_name=args.model, rule_paths=rule_paths, config_path=cfg_path)
                    _, all_compiled = select_rules_for_synth(engine, rule_paths=rule_paths)
                    in_proc_ctx = (engine, all_compiled)

                engine, all_compiled = in_proc_ctx
                spacy_model_name = f"{engine.nlp.meta.get('lang', 'en')}_{engine.nlp.meta.get('name', 'sm')}"
                out_path = Path(out_arg) if out_arg else None

                cached = (
                    None
                    if force
                    else get_valid_cached_examples(
                        engine,
                        spec,
                        count=args.count,
                        sibling_compiled_rules=all_compiled,
                        output_path=out_path,
                    )
                )
                if cached is not None:
                    examples = cached
                    was_cached = True
                    saved_file = str(resolve_examples_output_path(spec, out_path))
                else:
                    if in_proc_llm is None:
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
                        in_proc_llm = (make_openai_chat_callable(llm_found["base_url"], llm_found["model"]), llm_found)
                    chat_fn, llm_meta = in_proc_llm
                    examples = synthesize_for_rule(
                        engine,
                        spec,
                        chat_fn,
                        count=args.count,
                        max_attempts=args.max_attempts,
                        sibling_compiled_rules=all_compiled,
                    )
                    was_cached = False
                    saved_file = str(save_rule_examples(spec, examples, out_path)) if save else None

                entry = {
                    "rule_id": spec.id,
                    "severity": spec.severity,
                    "scope": spec.scope,
                    "message": spec.message,
                    "fix": spec.fix,
                    "cached": was_cached,
                    "saved_to": saved_file,
                    "examples": [ex.to_dict() for ex in examples],
                }
                if args.show_definition:
                    entry["definition"] = translate_rule_to_definition(spec)
            except Exception as exc:
                print(f"{RED}error:{RESET} {exc}", file=sys.stderr)
                return 2

        all_results.append(entry)
        if args.format == "pretty":
            if not printed_banner and llm_meta.get("model"):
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
        fresh_n = sum(1 for r in all_results if not r.get("cached"))
        cached_n = sum(1 for r in all_results if r.get("cached"))
        saved_paths = sorted({str(r["saved_to"]) for r in all_results if r.get("saved_to")})
        loc_note = f" -> {', '.join(saved_paths)}" if (save and saved_paths) else ""
        print(
            f"{GREEN}✓ {len(all_results)} rule(s) verified{RESET} "
            f"{DIM}({fresh_n} synthesized, {cached_n} cached){loc_note}{RESET}"
        )

    return 0


def _check_in_process(args: argparse.Namespace) -> list[dict[str, Any]]:
    from occam.engine import OccamEngine

    rule_paths = [Path(p) for p in args.rules] if args.rules else None
    cfg_path = Path(args.config) if args.config else None
    engine = OccamEngine(model_name=args.model, rule_paths=rule_paths, config_path=cfg_path)
    payload: list[dict[str, Any]] = []
    for raw_target in args.paths:
        for f in engine.check_target(raw_target):
            rec: dict[str, Any] = {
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
                rec["example"] = f.example
            payload.append(rec)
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
        print(_render_pretty(findings, verbose=bool(getattr(args, "verbose", False))))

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


def cmd_ui(args: argparse.Namespace) -> int:
    from occam.playground import build_frontend, serve

    def log(msg: str) -> None:
        print(f"{DIM}{msg}{RESET}" if not msg.startswith("occam ui") else f"{GREEN}✓ {msg}{RESET}", flush=True)

    try:
        build_frontend(log)
        return serve(
            host=args.host,
            port=args.port,
            model=args.model,
            config_path=Path(args.config) if args.config else None,
            open_browser=not args.no_open,
            log=log,
        )
    except Exception as exc:
        print(f"{RED}error:{RESET} {exc}", file=sys.stderr)
        return 2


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

        if action == "pull":
            from occam.models import DEFAULT_FALLBACK_MODEL, download_spacy_model

            target_model = getattr(args, "target_model", None) or args.model or DEFAULT_FALLBACK_MODEL
            if target_model == "auto":
                target_model = DEFAULT_FALLBACK_MODEL
            pkg_dir = download_spacy_model(
                target_model,
                quiet=(fmt == "json"),
                force=bool(getattr(args, "force", False)),
            )
            if fmt == "json":
                print(json.dumps({"model": target_model, "path": str(pkg_dir)}, indent=2))
            elif not getattr(args, "force", False):
                print(f"{GREEN}✓ Model ready:{RESET} {BOLD}{target_model}{RESET} {DIM}({pkg_dir}){RESET}")
            return 0

    except (DaemonError, RuntimeError) as exc:
        print(f"{RED}error:{RESET} {exc}", file=sys.stderr)
        return 2

    print(f"{RED}Unknown model action: {action!r}{RESET}", file=sys.stderr)
    return 2


def _inject_default_check_subcommand(raw_args: list[str]) -> list[str]:
    idx = 0
    n = len(raw_args)
    while idx < n:
        tok = raw_args[idx]
        if tok in {"-h", "--help", "-V", "--version"}:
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
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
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
    p_check.add_argument("-v", "--verbose", action="store_true", help="Include rule message and razor rewrite hint in pretty output")
    p_check.add_argument("--strict", action="store_true", help="Exit non-zero on warnings as well as errors")
    p_check.set_defaults(func=cmd_check)

    p_parse = sub.add_parser("parse", help="Inspect which parser & slots Occam extracts for a file")
    p_parse.add_argument("file", help="Path to .md, .typ, .tsx, .vue, or .html file")
    p_parse.set_defaults(func=cmd_parse)

    p_explain = sub.add_parser("explain", help="Print the syntax tree, DSL aliases, and metrics for a sentence")
    p_explain.add_argument("text", help="Sentence or UI string to inspect")
    p_explain.set_defaults(func=cmd_explain)

    p_rules = sub.add_parser("rules", help="List active parsers, rules, and saved examples from occam.yaml")
    p_rules.add_argument(
        "selectors",
        nargs="*",
        help="Optional rule IDs or globs to filter (e.g. prose.inanimate-habit, ui.*)",
    )
    p_rules.add_argument("-r", "--rules", action="append", help="Inspect a specific YAML rule file")
    p_rules.add_argument(
        "--expand",
        action="store_true",
        help="Translate each YAML rule into its full expanded linguistic & metric definition",
    )
    p_rules.add_argument(
        "--no-examples",
        action="store_true",
        help="Hide saved bad/razor examples under each rule",
    )
    p_rules.add_argument("-f", "--format", choices=["pretty", "json"], default="pretty")
    p_rules.set_defaults(func=cmd_rules)

    p_synth = sub.add_parser(
        "synth",
        aliases=["examples"],
        help="Synthesize engine-verified examples via local LLM and save to rules/examples.yaml",
    )
    p_synth.add_argument(
        "selectors",
        nargs="*",
        help="Optional rule IDs or globs (e.g. prose.trailing-the-way, prose.*, ui.*). Defaults to all active rules.",
    )
    p_synth.add_argument("-r", "--rules", action="append", help="Override YAML rule file or directory")
    p_synth.add_argument("-n", "--count", type=int, default=1, help="Verified (bad, good) pairs per rule (default: 1)")
    p_synth.add_argument(
        "-F",
        "--force",
        action="store_true",
        help="Regenerate examples even for rules whose saved examples are already up-to-date",
    )
    p_synth.add_argument(
        "--no-save",
        action="store_true",
        help="Print synthesized examples without writing to examples.yaml",
    )
    p_synth.add_argument(
        "-o",
        "--output",
        default=None,
        help="Explicit path for saved examples.yaml (default: <rule_dir>/examples.yaml)",
    )
    p_synth.add_argument(
        "--max-attempts",
        type=int,
        default=6,
        help="Max closed-loop spaCy repair rounds per rule (default: 6)",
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

    p_m_pull = model_sub.add_parser("pull", help="Download a spaCy model into Occam's local cache")
    p_m_pull.add_argument(
        "target_model",
        nargs="?",
        default=None,
        help="Model name (en_core_web_sm, en_core_web_md, or en_core_web_trf; default: en_core_web_sm)",
    )
    p_m_pull.add_argument("-F", "--force", action="store_true", help="Re-download even if already cached")
    p_m_pull.add_argument("-f", "--format", choices=["pretty", "json"], default="pretty")

    p_model.set_defaults(func=cmd_model)

    p_ui = sub.add_parser("ui", help="Open the browser playground: paste text, see findings highlighted")
    p_ui.add_argument("--host", default="127.0.0.1")
    p_ui.add_argument("-p", "--port", type=int, default=4747, help="Port (falls forward if busy; default: 4747)")
    p_ui.add_argument("--no-open", action="store_true", help="Do not open a browser tab")
    p_ui.set_defaults(func=cmd_ui)

    args = parser.parse_args(raw_args)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
