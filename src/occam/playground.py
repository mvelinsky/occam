"""Occam playground (`occam ui`): JSON API over the engine for pasted text, plus the built Vue app in `ui/`."""

from __future__ import annotations

import ast
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time
from typing import Any
import webbrowser

from spacy.matcher import DependencyMatcher

from occam.config import occam_root_dir
from occam.dsl import compile_tree_dsl, describe_token_aliases
from occam.engine import CompiledRule, OccamEngine, normalize_all_caps_for_nlp
from occam.extract import (
    TextSlot,
    _clean_ui_text,
    extract_markdown,
    extract_typst,
    extract_ui_markup,
)
from occam.metrics import compute_span_metrics

ROOT = occam_root_dir()
UI_DIR = ROOT / "ui"
DIST = UI_DIR / "dist"

MODES = ("markdown", "typst", "ui")
FILE_LABELS = {"markdown": "playground.md", "typst": "playground.typ", "ui": "playground.tsx"}
UI_LINE_SCOPES = {
    "title", "subtitle", "caption", "description", "kpi", "stat", "badge",
    "hint", "label", "button", "tooltip", "empty", "header", "text",
}
PAIRED_SCOPES = {"ui.subtitle", "ui.caption", "ui.description"}

# Characters and markup the extractors strip between words; locating extracted
# text back in the source must tolerate them.
_GAP = (
    r"(?:[\s*_`~\[\]@]|\]\([^)]*\)|<[^>]*>|#\w+\[|#footnote\[[^\]]*\]"
    r"|\{\s*[\"']|[\"']\s*\})*?"
)
_PLACEHOLDERS = {
    "code": r"`[^`\n]*`",
    "item": r"`[^`\n]*`",
    "value": r"\$[^$\n]*\$|\{[^{}\n]*\}",
    "0": r"\{[^{}\n]*\}",
}
_TOKEN_RE = re.compile(r"\w+|[^\w\s]")


def detect_mode(text: str) -> str:
    if re.search(r"\bdata-occam\s*=", text) or re.search(r"^\s*<[A-Za-z][\w.-]*[\s>]", text, re.M):
        return "ui"
    if re.search(r"^\s*#(?:set|let|import|show|figure)\b", text, re.M) or re.search(r"^=+\s+\S", text, re.M):
        return "typst"
    prefixed = re.findall(rf"^\s*(?:{'|'.join(sorted(UI_LINE_SCOPES))})\s*:\s+\S", text, re.M)
    if len(prefixed) >= 2:
        return "ui"
    return "markdown"


def _offset(text: str, line: int, col: int) -> int:
    pos = 0
    for _ in range(line - 1):
        nl = text.find("\n", pos)
        if nl == -1:
            return len(text)
        pos = nl + 1
    return min(pos + max(col - 1, 0), len(text))


def _needle_re(needle: str) -> re.Pattern[str] | None:
    parts = _TOKEN_RE.findall(needle)
    if not parts:
        return None
    pieces = []
    for p in parts:
        esc = re.escape(p)
        alt = _PLACEHOLDERS.get(p.lower())
        pieces.append(f"(?:{esc}|{alt})" if alt else esc)
    return re.compile(_GAP.join(pieces), re.IGNORECASE)


def locate(source: str, needle: str, lo: int, hi: int | None = None) -> tuple[int, int] | None:
    hi = len(source) if hi is None else hi
    needle = needle.strip()
    if not needle:
        return None
    idx = source.find(needle, lo, hi)
    if idx != -1:
        return idx, idx + len(needle)
    pat = _needle_re(needle)
    if pat is None:
        return None
    m = pat.search(source, lo, hi)
    return (m.start(), m.end()) if m else None


def _ui_line_slots(text: str, default_scope: str) -> list[TextSlot]:
    slots: list[TextSlot] = []
    recent_title: tuple[int, str] | None = None
    for line_no, raw in enumerate(text.split("\n"), start=1):
        m = re.match(r"^(\s*)(?:([a-z]+)\s*:\s+)?(.*?)\s*$", raw)
        if not m or not m.group(3):
            continue
        indent, prefix, body = m.groups()
        if prefix and prefix not in UI_LINE_SCOPES:
            body = raw.strip()
            prefix = None
        scope = f"ui.{prefix or default_scope}"
        col = raw.find(body) + 1
        clean = _clean_ui_text(body)
        if not clean:
            continue
        paired = None
        if scope == "ui.title":
            recent_title = (line_no, clean)
        elif scope in PAIRED_SCOPES and recent_title and line_no - recent_title[0] <= 8:
            paired = recent_title[1]
        slots.append(
            TextSlot(
                text=body, clean_text=clean, scope=scope, file=FILE_LABELS["ui"],
                line=line_no, col=col, parser="ui", paired_title=paired,
            )
        )
    return slots


def extract(text: str, mode: str, ui_scope: str) -> tuple[list[TextSlot], str]:
    if mode == "typst":
        return extract_typst(text, FILE_LABELS["typst"]), "typst"
    if mode == "ui":
        if re.search(r"\bdata-occam\s*=", text):
            return extract_ui_markup(text, FILE_LABELS["ui"]), "ui"
        return _ui_line_slots(text, ui_scope), "ui-lines"
    return extract_markdown(text, FILE_LABELS["markdown"]), "markdown"


def _metric_names(expr: str) -> list[str]:
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError:
        return []
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id not in {"true", "false"} and node.id not in names:
            names.append(node.id)
    return names


def _conditions(rule: CompiledRule) -> list[dict[str, Any]]:
    out = []
    for group, conds in (
        ("after", [*rule.after_all_conds, *rule.after_any_conds]),
        ("all", rule.all_conds),
        ("any", rule.any_conds),
    ):
        for c in conds:
            spec = c.spec
            kind = "tree" if spec.tree is not None else "not_tree" if spec.not_tree is not None else "metric"
            out.append({"group": group, "kind": kind, "expr": spec.tree or spec.not_tree or spec.metric})
    return out


class Playground:
    def __init__(self, model: str | None, config_path: Path | None = None) -> None:
        self.lock = threading.Lock()
        self.engine = OccamEngine(model_name=model, config_path=config_path, start_dir=Path.cwd())
        self.nlp = self.engine.nlp
        meta = self.nlp.meta
        self.model_name = f"{meta.get('lang', 'en')}_{meta.get('name', 'model')}"

    def _rules_by_parser(self) -> dict[str, list[CompiledRule]]:
        return {kind: self.engine.rules_for_parser(kind) for kind in self.engine.config.parsers}

    def _find_rule(self, rule_id: str) -> CompiledRule | None:
        for rules in self._rules_by_parser().values():
            for r in rules:
                if r.spec.id == rule_id:
                    return r
        return None

    def health(self) -> dict[str, Any]:
        with self.lock:
            n = len({r.spec.id for rs in self._rules_by_parser().values() for r in rs})
        return {"ok": True, "model": self.model_name, "rules": n}

    def rules(self) -> dict[str, Any]:
        with self.lock:
            by_parser = self._rules_by_parser()
        merged: dict[str, dict[str, Any]] = {}
        for parser, rules in by_parser.items():
            for r in rules:
                s = r.spec
                entry = merged.get(s.id)
                if entry is None:
                    entry = merged[s.id] = {
                        "id": s.id,
                        "severity": s.severity,
                        "scope": s.scope,
                        "level": s.level,
                        "min_consecutive": s.min_consecutive,
                        "after_rule_id": r.after_rule_id,
                        "once_per_file": s.once_per_file,
                        "message": s.message,
                        "fix": s.fix,
                        "examples": [ex.to_brief_dict() for ex in s.examples],
                        "conditions": _conditions(r),
                        "parsers": [],
                        "source": s._source_file.name if s._source_file else None,
                    }
                entry["parsers"].append(parser)
        return {"rules": list(merged.values())}

    def check(self, text: str, mode: str, ui_scope: str) -> dict[str, Any]:
        t0 = time.perf_counter()
        detected = detect_mode(text) if mode not in MODES else mode
        slots, extractor = extract(text, detected, ui_scope)
        with self.lock:
            findings = self.engine.check_slots(slots)

        slot_ranges: list[list[int]] = []
        for s in slots:
            start = _offset(text, s.line, s.col)
            hit = locate(text, s.text, start) or locate(text, s.clean_text, start)
            if hit:
                slot_ranges.append([hit[0], hit[1]])

        titles = {(s.line, s.col, s.scope): s.paired_title for s in slots}
        out = []
        used: set[tuple[str, int]] = set()
        for f in findings:
            start = _offset(text, f.line, f.col)
            ctx = locate(text, f.context_text, start)
            while ctx and (f.rule_id, ctx[0]) in used:
                ctx = locate(text, f.context_text, ctx[0] + 1)
            if ctx is None:
                eol = text.find("\n", start)
                ctx = (start, len(text) if eol == -1 else eol)
            used.add((f.rule_id, ctx[0]))

            marks: list[list[int]] = []
            if f.matched_text.strip() != f.context_text.strip():
                cursor = ctx[0]
                for part in f.matched_text.split(" … "):
                    hit = locate(text, part, cursor, ctx[1])
                    if hit:
                        marks.append([hit[0], hit[1]])
                        cursor = hit[1]
            if not marks:
                marks = [[ctx[0], ctx[1]]]

            out.append(
                {
                    "rule_id": f.rule_id,
                    "severity": f.severity,
                    "scope": f.scope,
                    "message": f.message,
                    "fix": f.fix,
                    "example": f.example,
                    "matched_text": f.matched_text,
                    "context_text": f.context_text,
                    "paired_title": titles.get((f.line, f.col, f.scope)),
                    "line": f.line,
                    "range": [ctx[0], ctx[1]],
                    "marks": marks,
                }
            )
        out.sort(key=lambda x: (x["marks"][0][0], x["range"][0]))
        return {
            "mode": detected,
            "extractor": extractor,
            "model": self.model_name,
            "slots": slot_ranges,
            "findings": out,
            "ms": round((time.perf_counter() - t0) * 1000, 1),
        }

    def explain(
        self,
        text: str,
        rule_id: str | None = None,
        paired_title: str | None = None,
        tree_expr: str | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        stripped = text.strip()
        if not stripped:
            return {
                "root": 0,
                "tokens": [],
                "metrics": {},
                "conditions": [],
                "sentences": [],
                "dsl_error": None,
                "ms": 0.0,
            }

        dsl_error: str | None = None
        raw_dsl = (tree_expr or "").strip()

        with self.lock:
            custom_matcher: DependencyMatcher | None = None
            if raw_dsl:
                try:
                    pattern = compile_tree_dsl(raw_dsl)
                    custom_matcher = DependencyMatcher(self.nlp.vocab)
                    custom_matcher.add("explain_dsl", [pattern])
                except ValueError as exc:
                    dsl_error = str(exc)

            explain_src = stripped
            sec_words = 0
            sec_has_code = 0
            sec_has_media = 0
            if stripped.startswith("#") and "\n" in stripped:
                md_slots = extract_markdown(stripped, "explain.md")
                if md_slots and md_slots[0].scope == "prose.heading":
                    explain_src = md_slots[0].clean_text
                    sec_has_code = int(md_slots[0].meta.get("has_code", 0))
                    sec_has_media = int(md_slots[0].meta.get("has_media", 0))
                    for s in md_slots[1:]:
                        if s.scope == "prose.heading" and int(s.meta.get("level", 1)) <= int(
                            md_slots[0].meta.get("level", 1)
                        ):
                            break
                        if s.scope != "prose.heading":
                            s_doc = self.nlp(normalize_all_caps_for_nlp(s.clean_text))
                            sec_words += sum(1 for t in s_doc if not t.is_punct and not t.is_space)

            norm_stripped = normalize_all_caps_for_nlp(explain_src)
            doc = self.nlp(norm_stripped)
            span = doc[:]
            title_doc = self.nlp(normalize_all_caps_for_nlp(paired_title)) if paired_title else None
            metrics = compute_span_metrics(
                span,
                paired_title_doc=title_doc,
                section_words=sec_words,
                section_has_code=sec_has_code,
                section_has_media=sec_has_media,
            )
            tokens = [
                {
                    "i": t.i,
                    "text": explain_src[t.idx : t.idx + len(t.text)],
                    "ws": t.whitespace_,
                    "lemma": t.lemma_,
                    "pos": t.pos_,
                    "tag": t.tag_,
                    "dep": t.dep_,
                    "head": t.head.i,
                    "aliases": describe_token_aliases(t),
                }
                for t in doc
                if not t.is_space
            ]
            conditions: list[dict[str, Any]] = []
            rule = self._find_rule(rule_id) if rule_id else None
            if rule is not None:
                doc_sents = [s for s in doc.sents if any(not t.is_space for t in s)]

                def _eval_cond_on_span(c: Any, target_span: Any, group_name: str) -> dict[str, Any]:
                    spec = c.spec
                    entry: dict[str, Any] = {"group": group_name}
                    s_doc = target_span.as_doc()
                    t_metrics = compute_span_metrics(
                        target_span,
                        paired_title_doc=title_doc,
                        section_words=sec_words,
                        section_has_code=sec_has_code,
                        section_has_media=sec_has_media,
                    )
                    if c.matcher is not None:
                        matches = c.matcher(s_doc)
                        ids = sorted({target_span.start + idx for _, m_ids in matches for idx in m_ids})
                        entry.update(
                            kind="not_tree" if c.negated else "tree",
                            expr=spec.not_tree if c.negated else spec.tree,
                            passed=(not matches) if c.negated else bool(matches),
                            tokens=[] if c.negated else ids,
                        )
                    else:
                        names = _metric_names(spec.metric or "")
                        passed, _ = c.evaluate(target_span, t_metrics)
                        entry.update(
                            kind="metric",
                            expr=spec.metric,
                            passed=passed,
                            values={n: t_metrics[n] for n in names if n in t_metrics and not n.startswith("_")},
                        )
                    return entry

                if rule.spec.after is not None and len(doc_sents) >= 2:
                    prev_span, curr_span = doc_sents[-2], doc_sents[-1]
                    after_conds = [*rule.after_all_conds, *rule.after_any_conds]
                    if rule.after_rule_id is not None:
                        ref_rule = self._find_rule(rule.after_rule_id)
                        if ref_rule is not None:
                            after_conds = [*ref_rule.all_conds, *ref_rule.any_conds]
                    for c in after_conds:
                        conditions.append(_eval_cond_on_span(c, prev_span, "after"))
                    for group, conds in (("all", rule.all_conds), ("any", rule.any_conds)):
                        for c in conds:
                            conditions.append(_eval_cond_on_span(c, curr_span, group))
                elif rule.spec.min_consecutive >= 2 and len(doc_sents) >= 2:
                    for group, conds in (("all", rule.all_conds), ("any", rule.any_conds)):
                        for c in conds:
                            per_sent = [_eval_cond_on_span(c, s, group) for s in doc_sents]
                            max_run = cur_run = 0
                            for item in per_sent:
                                cur_run = cur_run + 1 if item["passed"] else 0
                                max_run = max(max_run, cur_run)
                            passed_run = max_run >= rule.spec.min_consecutive
                            chosen = next((it for it in per_sent if it["passed"]), per_sent[0])
                            merged_entry: dict[str, Any] = {
                                "group": group,
                                "kind": chosen["kind"],
                                "expr": chosen["expr"],
                                "passed": passed_run,
                            }
                            if chosen["kind"] in {"tree", "not_tree"}:
                                all_toks = sorted(
                                    {t for it in per_sent if it["passed"] for t in it.get("tokens", [])}
                                )
                                merged_entry["tokens"] = [] if chosen["kind"] == "not_tree" else all_toks
                            elif "values" in chosen:
                                merged_entry["values"] = chosen["values"]
                            conditions.append(merged_entry)
                else:
                    for group, conds in (("all", rule.all_conds), ("any", rule.any_conds)):
                        for c in conds:
                            conditions.append(_eval_cond_on_span(c, span, group))

            sentences: list[dict[str, Any]] = []
            for sent in doc.sents:
                s_doc = sent.as_doc()
                if not any(not t.is_space for t in s_doc):
                    continue
                s_span = s_doc[:]
                s_metrics_raw = compute_span_metrics(
                    s_span,
                    paired_title_doc=title_doc,
                    section_words=sec_words,
                    section_has_code=sec_has_code,
                    section_has_media=sec_has_media,
                )
                sent_char_start = sent.start_char
                s_tokens = [
                    {
                        "i": t.i,
                        "text": explain_src[sent_char_start + t.idx : sent_char_start + t.idx + len(t.text)],
                        "ws": t.whitespace_,
                        "lemma": t.lemma_,
                        "pos": t.pos_,
                        "tag": t.tag_,
                        "dep": t.dep_,
                        "head": t.head.i,
                        "aliases": describe_token_aliases(t),
                    }
                    for t in s_doc
                    if not t.is_space
                ]
                matched_ids = (
                    sorted({idx for _, ids in custom_matcher(s_doc) for idx in ids})
                    if custom_matcher is not None
                    else []
                )
                sentences.append(
                    {
                        "text": explain_src[sent.start_char : sent.end_char].strip(),
                        "root": s_span.root.i,
                        "tokens": s_tokens,
                        "metrics": {k: v for k, v in s_metrics_raw.items() if not k.startswith("_")},
                        "matched_tokens": matched_ids,
                    }
                )

        public_metrics = {k: v for k, v in metrics.items() if not k.startswith("_")}
        return {
            "root": span.root.i,
            "tokens": tokens,
            "metrics": public_metrics,
            "conditions": conditions,
            "sentences": sentences,
            "dsl_error": dsl_error,
            "ms": round((time.perf_counter() - t0) * 1000, 1),
        }


class Handler(BaseHTTPRequestHandler):
    app: Playground

    def log_message(self, fmt: str, *args: Any) -> None:
        pass

    def _send(self, status: int, body: bytes, ctype: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload: Any, status: int = 200) -> None:
        self._send(status, json.dumps(payload).encode("utf-8"), "application/json")

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/api/health":
            return self._json(self.app.health())
        if path == "/api/rules":
            return self._json(self.app.rules())
        if path.startswith("/api/"):
            return self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)
        self._static(path)

    MAX_POST_BYTES = 4 * 1024 * 1024

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        try:
            raw_len = self.headers.get("Content-Length") or "0"
            try:
                length = int(raw_len)
            except ValueError:
                return self._json({"error": "invalid Content-Length"}, HTTPStatus.BAD_REQUEST)
            if length < 0:
                return self._json({"error": "invalid Content-Length"}, HTTPStatus.BAD_REQUEST)
            if length > self.MAX_POST_BYTES:
                return self._json({"error": "request body too large"}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            req = json.loads(self.rfile.read(length) or b"{}")
            text = str(req.get("text") or "")
            if path == "/api/check":
                return self._json(
                    self.app.check(text, str(req.get("mode") or "auto"), str(req.get("ui_scope") or "text"))
                )
            if path == "/api/explain":
                return self._json(
                    self.app.explain(
                        text,
                        req.get("rule_id"),
                        req.get("paired_title"),
                        req.get("tree_expr"),
                    )
                )
            return self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)
        except Exception as exc:  # surfaced in the UI status line
            return self._json({"error": f"{type(exc).__name__}: {exc}"}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def _static(self, path: str) -> None:
        if not DIST.is_dir():
            msg = b"Frontend not built. Run `npm install && npm run build` in ui/ and reload."
            return self._send(200, msg, "text/plain; charset=utf-8")
        dist_root = DIST.resolve()
        target = (dist_root / path.lstrip("/")).resolve()
        if not target.is_file() or dist_root not in target.parents:
            target = dist_root / "index.html"
        ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self._send(200, target.read_bytes(), ctype)


def _frontend_stale() -> bool:
    index = DIST / "index.html"
    if not index.is_file():
        return True
    built = index.stat().st_mtime
    sources = [UI_DIR / "index.html", UI_DIR / "package.json", UI_DIR / "vite.config.ts", *(UI_DIR / "src").rglob("*")]
    return any(p.is_file() and p.stat().st_mtime > built for p in sources)


def build_frontend(log: Any = print) -> None:
    """Build `ui/dist` with npm when it is missing or older than its sources."""
    if not _frontend_stale():
        return
    npm = shutil.which("npm")
    if npm is None:
        if (DIST / "index.html").is_file():
            log("npm not found; serving the existing (stale) ui/dist build")
            return
        raise RuntimeError("ui/dist is not built and npm is not on PATH (needs Node.js)")
    if not (UI_DIR / "node_modules").is_dir():
        log("installing frontend dependencies (first run)…")
        subprocess.run([npm, "install", "--no-fund", "--no-audit"], cwd=UI_DIR, check=True)
    log("building frontend…")
    subprocess.run([npm, "run", "build"], cwd=UI_DIR, check=True, stdout=subprocess.DEVNULL)


def serve(
    host: str = "127.0.0.1",
    port: int = 4747,
    model: str | None = None,
    config_path: Path | None = None,
    open_browser: bool = True,
    log: Any = print,
) -> int:
    Handler.app = Playground(model, config_path)
    server: ThreadingHTTPServer | None = None
    for candidate in range(port, port + 20):
        try:
            server = ThreadingHTTPServer((host, candidate), Handler)
            break
        except OSError:
            continue
    if server is None:
        raise RuntimeError(f"No free port in {port}-{port + 19}")
    url = f"http://{host}:{server.server_address[1]}"
    log(f"occam ui → {url}  ({Handler.app.model_name}, ctrl-c to stop)")
    if open_browser:
        threading.Timer(0.3, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
