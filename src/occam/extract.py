"""Extract typed text slots from Markdown, Typst (.typ), and HTML/JSX/TSX/Vue files."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Literal


@dataclass
class TextSlot:
    text: str
    clean_text: str
    scope: str
    file: str
    line: int
    col: int
    parser: str = "markdown"
    paired_title: str | None = None
    meta: dict[str, int | str] = field(default_factory=dict)


_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
_HEADING_RE = re.compile(r"^(\s*)(#{1,6})\s+(.+?)\s*#*\s*$")
_LIST_RE = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+(.*)$")
_INLINE_CODE_RE = re.compile(r"`[^`]+`")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_MD_STANDALONE_IMAGE_RE = re.compile(r"^!\[[^\]]*\]\([^)]+\)$|^!\[[^\]]*\]\[[^\]]*\]$")
_MD_MEDIA_RE = re.compile(
    r"!\[[^\]]*\]\s*[\(\[]"
    r"|<(?:img|video|picture|audio|figure|iframe|canvas|embed|source|Image|Video)\b"
    r"|\]\([^)\s]+\.(?:png|jpe?g|gif|webp|avif|svg|mp4|webm|mov|m4v|ogg|mp3|wav)(?:[?#][^)]*)?\)",
    re.IGNORECASE,
)
_TYP_MEDIA_RE = re.compile(r"#(?:image|figure|video)\s*\(")
_TYP_CODE_RE = re.compile(r"```|`[^`]+`|#raw\s*\(")
_UI_MEDIA_TAG_RE = re.compile(r"<(?:img|video|picture|audio|iframe|canvas|embed|Image|Video)\b")
_UI_CODE_TAG_RE = re.compile(r"<(?:pre|code)\b")
_HTML_COMMENT_RE = re.compile(r"<!--[\s\S]*?-->")


def _offset_to_line_col(content: str, offset: int) -> tuple[int, int]:
    line = content.count("\n", 0, offset) + 1
    last_nl = content.rfind("\n", 0, offset)
    col = offset + 1 if last_nl == -1 else offset - last_nl
    return line, col


def _mask_markdown_inline(text: str) -> str:
    """Replace inline code with a neutral noun placeholder while keeping readable prose."""
    def repl_code(match: re.Match[str]) -> str:
        span_len = len(match.group(0))
        if span_len <= 4:
            return "item"[:span_len]
        return "code" + (" " * (span_len - 4))

    cleaned = _INLINE_CODE_RE.sub(repl_code, text)
    cleaned = _MD_LINK_RE.sub(r"\1", cleaned)
    cleaned = re.sub(r"[*_]{1,2}([^*_]+)[*_]{1,2}", r"\1", cleaned)
    return cleaned


def extract_markdown(content: str, file_path: str) -> list[TextSlot]:
    lines = content.splitlines()
    slots: list[TextSlot] = []
    idx = 0
    n = len(lines)

    if n > 0 and lines[0].strip() == "---":
        idx = 1
        while idx < n and lines[idx].strip() != "---":
            idx += 1
        idx += 1

    in_fence = False
    fence_marker = ""
    para_lines: list[tuple[int, int, str]] = []
    active_headings: list[TextSlot] = []
    in_list = False

    def mark_section_code() -> None:
        for h in active_headings:
            h.meta["has_code"] = 1

    def mark_section_media() -> None:
        for h in active_headings:
            h.meta["has_media"] = 1

    def flush_para() -> None:
        nonlocal para_lines
        if not para_lines:
            return
        start_line, start_col, _ = para_lines[0]
        raw = " ".join(part.strip() for _, _, part in para_lines).strip()
        para_lines = []
        if raw:
            if _INLINE_CODE_RE.search(raw):
                mark_section_code()
            if _MD_MEDIA_RE.search(raw):
                mark_section_media()
            slots.append(
                TextSlot(
                    text=raw,
                    clean_text=_mask_markdown_inline(raw),
                    scope="prose.body",
                    file=file_path,
                    line=start_line,
                    col=start_col,
                    parser="markdown",
                )
            )

    while idx < n:
        raw_line = lines[idx]
        line_no = idx + 1
        idx += 1

        fence_match = _FENCE_RE.match(raw_line)
        if fence_match:
            marker = fence_match.group(1)[0]
            if not in_fence:
                flush_para()
                in_list = False
                mark_section_code()
                in_fence = True
                fence_marker = marker
            elif marker == fence_marker:
                in_fence = False
            continue

        if in_fence:
            continue

        stripped = raw_line.strip()
        if not stripped or stripped.startswith("<!--"):
            flush_para()
            in_list = False
            continue

        if _MD_STANDALONE_IMAGE_RE.match(stripped):
            flush_para()
            in_list = False
            mark_section_media()
            continue

        if _MD_MEDIA_RE.search(raw_line):
            mark_section_media()

        heading_match = _HEADING_RE.match(raw_line)
        if heading_match:
            flush_para()
            in_list = False
            indent, hashes, title_text = heading_match.groups()
            lvl = len(hashes)
            col = len(indent) + lvl + 2
            h_slot = TextSlot(
                text=title_text,
                clean_text=_mask_markdown_inline(title_text),
                scope="prose.heading",
                file=file_path,
                line=line_no,
                col=col,
                parser="markdown",
                meta={"level": lvl},
            )
            slots.append(h_slot)
            active_headings = [h for h in active_headings if int(h.meta.get("level", 1)) < lvl]
            active_headings.append(h_slot)
            continue

        list_match = _LIST_RE.match(raw_line)
        if list_match:
            flush_para()
            in_list = True
            indent, item_text = list_match.groups()
            col = raw_line.find(item_text) + 1 if item_text else len(indent) + 1
            if item_text.strip():
                if _INLINE_CODE_RE.search(item_text):
                    mark_section_code()
                slots.append(
                    TextSlot(
                        text=item_text.strip(),
                        clean_text=_mask_markdown_inline(item_text.strip()),
                        scope="prose.body",
                        file=file_path,
                        line=line_no,
                        col=col,
                        parser="markdown",
                        meta={"kind": "list_item"},
                    )
                )
            continue

        if not in_list and not para_lines and (raw_line.startswith("    ") or raw_line.startswith("\t")):
            mark_section_code()

        first_non_space = len(raw_line) - len(raw_line.lstrip()) + 1
        para_lines.append((line_no, first_non_space, raw_line))

    flush_para()
    return slots


# ---------------------------------------------------------------------------
# Typst (.typ) Extractor
# ---------------------------------------------------------------------------

_TYP_HEADING_RE = re.compile(r"^(\s*)(=+)\s+(.+?)(?:\s*<[A-Za-z0-9_.:-]+>)?\s*$")
_TYP_LIST_RE = re.compile(r"^(\s*)([-+])\s+(.*)$")
_TYP_LINE_DIRECTIVE_RE = re.compile(r"^\s*#(?:import|include|set|let|show)\b")
_TYP_INLINE_MATH_RE = re.compile(r"\$[^$]+\$")
_TYP_LABEL_RE = re.compile(r"<[A-Za-z0-9_.:-]+>")
_TYP_LINK_RE = re.compile(r"#link\([^)]*\)\[([^\]]+)\]")
_TYP_TEXT_FUNC_RE = re.compile(r"#(?:emph|strong|underline|smallcaps|highlight|sub|super)\[([^\]]+)\]")
_TYP_FOOTNOTE_RE = re.compile(r"#footnote\[[^\]]*\]")
_TYP_REF_RE = re.compile(r"@([A-Za-z0-9_.:-]+)")


def _blank_preserving_newlines(text: str) -> str:
    return "".join("\n" if ch == "\n" else " " for ch in text)


def _strip_typst_comments_and_fences(content: str) -> str:
    """Blank out /* ... */, // ..., ```...```, and display $ ... $ while preserving exact line/col."""
    chars = list(content)
    n = len(chars)
    i = 0
    while i < n:
        # Fenced raw block ``` ... ```
        if content.startswith("```", i):
            end = content.find("```", i + 3)
            stop = n if end == -1 else end + 3
            for k in range(i, stop):
                if chars[k] != "\n":
                    chars[k] = " "
            i = stop
            continue
        # Block comment /* ... */ (supports nesting)
        if content.startswith("/*", i):
            depth = 1
            j = i + 2
            while j < n and depth > 0:
                if content.startswith("/*", j):
                    depth += 1
                    j += 2
                elif content.startswith("*/", j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            for k in range(i, j):
                if chars[k] != "\n":
                    chars[k] = " "
            i = j
            continue
        # Line comment // ... (avoid https://)
        if content.startswith("//", i) and (i == 0 or content[i - 1] != ":"):
            end_nl = content.find("\n", i)
            stop = n if end_nl == -1 else end_nl
            for k in range(i, stop):
                chars[k] = " "
            i = stop
            continue
        i += 1
    return "".join(chars)


def _extract_bracket_arg(source: str, key: str, span_start: int) -> list[tuple[str, int, int]]:
    """Find `key: [...]` with balanced square brackets inside a Typst code call."""
    results: list[tuple[str, int, int]] = []
    pattern = re.compile(rf"\b{re.escape(key)}\s*:\s*\[")
    for m in pattern.finditer(source):
        open_idx = m.end() - 1
        depth = 1
        j = open_idx + 1
        while j < len(source) and depth > 0:
            if source[j] == "[":
                depth += 1
            elif source[j] == "]":
                depth -= 1
            j += 1
        if depth == 0:
            inner = source[open_idx + 1 : j - 1].strip()
            if inner:
                results.append((inner, span_start + open_idx + 1, j))
    return results


def _clean_typst_inline(text: str) -> str:
    cleaned = _INLINE_CODE_RE.sub("code", text)
    cleaned = _TYP_INLINE_MATH_RE.sub("value", cleaned)
    cleaned = _TYP_FOOTNOTE_RE.sub("", cleaned)
    cleaned = _TYP_LINK_RE.sub(r"\1", cleaned)
    cleaned = _TYP_TEXT_FUNC_RE.sub(r"\1", cleaned)
    cleaned = _TYP_LABEL_RE.sub("", cleaned)
    cleaned = _TYP_REF_RE.sub(r"\1", cleaned)
    cleaned = re.sub(r"\*([^*]+)\*", r"\1", cleaned)
    cleaned = re.sub(r"\b_([^_]+)_\b", r"\1", cleaned)
    return " ".join(cleaned.split())


def extract_typst(content: str, file_path: str) -> list[TextSlot]:
    scrubbed = _strip_typst_comments_and_fences(content)
    extracted_meta_slots: list[TextSlot] = []

    # Blank out top-level `#func(...)` blocks while rescuing `title: [...]` and `caption: [...]`
    chars = list(scrubbed)
    n = len(chars)
    i = 0
    while i < n:
        ch = scrubbed[i]
        # Recognize block-level `#identifier(` or `#show: ...(`
        if ch == "#":
            m_call = re.match(r"#[A-Za-z_][A-Za-z0-9_-]*(?::\s*[A-Za-z0-9_.-]+)?\s*\(", scrubbed[i:])
            if m_call:
                paren_open = i + m_call.end() - 1
                depth = 1
                j = paren_open + 1
                in_str = False
                while j < n and depth > 0:
                    c = scrubbed[j]
                    if c == '"' and scrubbed[j - 1] != "\\":
                        in_str = not in_str
                    elif not in_str:
                        if c == "(":
                            depth += 1
                        elif c == ")":
                            depth -= 1
                    j += 1
                call_slice = scrubbed[i:j]
                for title_txt, abs_off, _ in _extract_bracket_arg(call_slice, "title", i):
                    ln, cl = _offset_to_line_col(content, abs_off)
                    extracted_meta_slots.append(
                        TextSlot(
                            text=title_txt,
                            clean_text=_clean_typst_inline(title_txt),
                            scope="prose.heading",
                            file=file_path,
                            line=ln,
                            col=cl,
                            parser="typst",
                            meta={"level": 0},
                        )
                    )
                for cap_txt, abs_off, _ in _extract_bracket_arg(call_slice, "caption", i):
                    ln, cl = _offset_to_line_col(content, abs_off)
                    extracted_meta_slots.append(
                        TextSlot(
                            text=cap_txt,
                            clean_text=_clean_typst_inline(cap_txt),
                            scope="prose.caption",
                            file=file_path,
                            line=ln,
                            col=cl,
                            parser="typst",
                        )
                    )
                # Only blank if call starts at beginning of line (block element like #figure, #table, #show)
                line_start = scrubbed.rfind("\n", 0, i) + 1
                if scrubbed[line_start:i].strip() == "":
                    for k in range(i, j):
                        if chars[k] != "\n":
                            chars[k] = " "
                i = j
                continue
        i += 1

    body_source = "".join(chars)
    lines = body_source.splitlines()
    slots: list[TextSlot] = []
    para_lines: list[tuple[int, int, str]] = []

    def flush_para() -> None:
        nonlocal para_lines
        if not para_lines:
            return
        start_line, start_col, _ = para_lines[0]
        raw = " ".join(part.strip() for _, _, part in para_lines).strip()
        para_lines = []
        cleaned = _clean_typst_inline(raw)
        if cleaned:
            slots.append(
                TextSlot(
                    text=" ".join(raw.split()),
                    clean_text=cleaned,
                    scope="prose.body",
                    file=file_path,
                    line=start_line,
                    col=start_col,
                    parser="typst",
                )
            )

    for idx_line, raw_line in enumerate(lines):
        line_no = idx_line + 1
        stripped = raw_line.strip()
        if not stripped:
            flush_para()
            continue

        if _TYP_LINE_DIRECTIVE_RE.match(raw_line):
            flush_para()
            continue

        h_match = _TYP_HEADING_RE.match(raw_line)
        if h_match:
            flush_para()
            indent, equals, title_text = h_match.groups()
            col = len(indent) + len(equals) + 2
            cleaned = _clean_typst_inline(title_text)
            if cleaned:
                slots.append(
                    TextSlot(
                        text=title_text.strip(),
                        clean_text=cleaned,
                        scope="prose.heading",
                        file=file_path,
                        line=line_no,
                        col=col,
                        parser="typst",
                        meta={"level": len(equals)},
                    )
                )
            continue

        l_match = _TYP_LIST_RE.match(raw_line)
        if l_match:
            flush_para()
            indent, _, item_text = l_match.groups()
            col = raw_line.find(item_text) + 1 if item_text else len(indent) + 1
            cleaned = _clean_typst_inline(item_text)
            if cleaned:
                slots.append(
                    TextSlot(
                        text=item_text.strip(),
                        clean_text=cleaned,
                        scope="prose.body",
                        file=file_path,
                        line=line_no,
                        col=col,
                        parser="typst",
                        meta={"kind": "list_item"},
                    )
                )
            continue

        first_non_space = len(raw_line) - len(raw_line.lstrip()) + 1
        para_lines.append((line_no, first_non_space, raw_line))

    flush_para()
    combined = [*extracted_meta_slots, *slots]
    combined.sort(key=lambda s: (s.line, s.col))
    raw_typ_lines = content.splitlines()
    typ_headings = [s for s in combined if s.scope == "prose.heading"]
    for idx_h, h_slot in enumerate(typ_headings):
        h_lvl = int(h_slot.meta.get("level", 1))
        end_ln = len(raw_typ_lines)
        for nxt in typ_headings[idx_h + 1 :]:
            if int(nxt.meta.get("level", 1)) <= h_lvl:
                end_ln = nxt.line - 1
                break
        sec_slice = "\n".join(raw_typ_lines[h_slot.line : end_ln])
        if _TYP_CODE_RE.search(sec_slice):
            h_slot.meta["has_code"] = 1
        if _TYP_MEDIA_RE.search(sec_slice):
            h_slot.meta["has_media"] = 1
    return combined


# ---------------------------------------------------------------------------
# UI Markup (.tsx / .jsx / .vue / .svelte / .html) Extractor
# ---------------------------------------------------------------------------

_PROP_STRING_RE = re.compile(
    r"\b(?P<prop>title|subtitle|description|label|caption|footer|sublabel)\s*=\s*(?:[\"'](?P<val>[^\"']+)[\"']|\{\s*[\"'](?P<jval>[^\"']+)[\"']\s*\})"
)
_INNER_TAGS_RE = re.compile(r"<[^>]+>")
_CONTAINER_SLOTS = {"card", "header", "page-header", "section", "chart"}
_JSX_EXPR_RE = re.compile(r"\{([^{}]+)\}")


def _build_tag_with_attr_re(attr_name: str) -> re.Pattern[str]:
    escaped = re.escape(attr_name)
    return re.compile(
        rf"<(?P<tag>[A-Za-z][A-Za-z0-9._-]*)\b(?P<attrs>[^>]*?\b{escaped}\s*=\s*[\"'](?P<slot>[^\"']+)[\"'][^>]*?)(?:(?P<self>/>)|>(?P<body>[\s\S]*?)</(?P=tag)\s*>)",
        re.MULTILINE,
    )


def _normalize_scope(raw_slot: str) -> str:
    slot = raw_slot.strip()
    if "." in slot:
        return slot
    return f"ui.{slot}"


def _clean_ui_text(raw: str) -> str:
    no_tags = _INNER_TAGS_RE.sub(" ", raw)

    def repl_expr(m: re.Match[str]) -> str:
        expr = m.group(1).strip()
        if any(tok in expr for tok in ("pct", "percent", "rate", "count", "num", "total", "0")):
            return "0"
        return "value"

    cleaned = _JSX_EXPR_RE.sub(repl_expr, no_tags)
    return " ".join(cleaned.split())


def extract_ui_markup(
    content: str,
    file_path: str,
    attribute: str = "data-occam",
) -> list[TextSlot]:
    cleaned_source = _HTML_COMMENT_RE.sub(lambda m: " " * len(m.group(0)), content)
    tag_re = _build_tag_with_attr_re(attribute)
    slots: list[TextSlot] = []
    recent_title: tuple[int, str] | None = None

    pos = 0
    while (match := tag_re.search(cleaned_source, pos)) is not None:
        raw_slot = match.group("slot")
        attrs = match.group("attrs")
        is_self = match.group("self") is not None
        body = match.group("body") or ""
        line, col = _offset_to_line_col(cleaned_source, match.start())

        # Containers can wrap their own tagged children; resume scanning inside them.
        is_container = raw_slot in _CONTAINER_SLOTS and not is_self
        pos = match.end("attrs") + 1 if is_container else match.end()
        if is_container and tag_re.search(body):
            body = ""

        prop_matches = list(_PROP_STRING_RE.finditer(attrs))
        if prop_matches and (is_self or is_container):
            props: dict[str, tuple[str, int]] = {}
            for pm in prop_matches:
                val = pm.group("val") if pm.group("val") is not None else pm.group("jval")
                prop_offset = match.start("attrs") + pm.start()
                props[pm.group("prop")] = (val, prop_offset)

            card_title = props.get("title", (None, 0))[0]
            for prop_name, (val, prop_offset) in props.items():
                pline, pcol = _offset_to_line_col(cleaned_source, prop_offset)
                mapped_scope = (
                    "ui.title"
                    if prop_name == "title"
                    else "ui.kpi"
                    if prop_name in {"footer", "sublabel"}
                    else "ui.subtitle"
                )
                slots.append(
                    TextSlot(
                        text=val,
                        clean_text=_clean_ui_text(val),
                        scope=mapped_scope,
                        file=file_path,
                        line=pline,
                        col=pcol,
                        parser="ui",
                        paired_title=card_title if prop_name != "title" else None,
                    )
                )
            continue

        scope = _normalize_scope(raw_slot)
        text = _clean_ui_text(body)
        if not text:
            continue

        if scope == "ui.title":
            recent_title = (line, text)
            paired = None
        elif scope in {"ui.subtitle", "ui.caption", "ui.description"} and recent_title and (line - recent_title[0]) <= 8:
            paired = recent_title[1]
        else:
            paired = None

        tag_lower = match.group("tag").lower()
        ui_meta = (
            {"level": int(tag_lower[1])}
            if scope in {"ui.title", "ui.heading"} and tag_lower in {"h1", "h2", "h3", "h4", "h5", "h6"}
            else {}
        )
        slots.append(
            TextSlot(
                text=text,
                clean_text=text,
                scope=scope,
                file=file_path,
                line=line,
                col=col,
                parser="ui",
                paired_title=paired,
                meta=ui_meta,
            )
        )

    src_lines = cleaned_source.splitlines()
    ui_titles = [s for s in slots if s.scope in {"ui.title", "ui.heading"}]
    for idx_t, t_slot in enumerate(ui_titles):
        has_lvl = "level" in t_slot.meta
        t_lvl = int(t_slot.meta["level"]) if has_lvl else 0
        end_ln = len(src_lines)
        for nxt in ui_titles[idx_t + 1 :]:
            if not has_lvl or "level" not in nxt.meta or int(nxt.meta["level"]) <= t_lvl:
                end_ln = nxt.line - 1
                break
        sec_markup = "\n".join(src_lines[max(t_slot.line - 1, 0) : end_ln])
        if _UI_MEDIA_TAG_RE.search(sec_markup):
            t_slot.meta["has_media"] = 1
        if _UI_CODE_TAG_RE.search(sec_markup):
            t_slot.meta["has_code"] = 1

    return slots


def extract_with_parser(
    path: Path,
    parser_kind: Literal["markdown", "typst", "ui"],
    attribute: str = "data-occam",
    display_path: str | None = None,
) -> list[TextSlot]:
    content = path.read_text(encoding="utf-8")
    file_label = display_path if display_path is not None else str(path)
    if parser_kind == "typst":
        return extract_typst(content, file_label)
    if parser_kind == "ui":
        return extract_ui_markup(content, file_label, attribute=attribute)
    return extract_markdown(content, file_label)
