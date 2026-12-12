import MarkdownIt from 'markdown-it'
import type { Range } from '../api'

const md = new MarkdownIt({ html: false, linkify: true, typographer: false })

// Private-use code points survive markdown parsing as plain text, so they can
// carry finding boundaries from source offsets into the rendered DOM.
const OPEN = 0xe000
const CLOSE = 0xe800
const CONTEXT = 0x7ff
const MAX = CONTEXT

export interface MarkSource {
  index: number
  range: Range
}

/** Render markdown with invisible boundary sentinels at every mark edge. */
export function renderWithSentinels(text: string, marks: MarkSource[], context: Range | null): string {
  const events: { at: number; close: boolean; code: number }[] = []
  for (const { index, range } of marks) {
    if (index >= MAX) continue
    events.push({ at: range[0], close: false, code: OPEN + index }, { at: range[1], close: true, code: CLOSE + index })
  }
  if (context) {
    events.push({ at: context[0], close: false, code: OPEN + CONTEXT }, { at: context[1], close: true, code: CLOSE + CONTEXT })
  }
  events.sort((a, b) => a.at - b.at || Number(b.close) - Number(a.close))

  let out = ''
  let cursor = 0
  for (const e of events) {
    out += text.slice(cursor, e.at) + String.fromCharCode(e.code)
    cursor = e.at
  }
  out += text.slice(cursor)
  return md.render(out)
}

/**
 * Replace sentinels in rendered text nodes with spans. Tracking open marks per
 * text node keeps the output well-nested even when a mark crosses `<strong>`,
 * links, or list items.
 */
export function wrapSentinels(root: HTMLElement): HTMLSpanElement[] {
  const open = new Map<number, number>()
  const spans: HTMLSpanElement[] = []
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
  const nodes: Text[] = []
  while (walker.nextNode()) nodes.push(walker.currentNode as Text)

  const isSentinel = (c: number) => c >= OPEN && c < CLOSE + 0x800

  for (const node of nodes) {
    const value = node.data
    let hasSentinel = false
    for (let i = 0; i < value.length; i++) if (isSentinel(value.charCodeAt(i))) hasSentinel = true
    if (!hasSentinel && open.size === 0) continue

    const frag = document.createDocumentFragment()
    let buf = ''
    const flush = () => {
      if (!buf) return
      const ids = [...open.keys()]
      const findings = ids.filter((i) => i !== CONTEXT)
      if (!ids.length) frag.append(buf)
      else {
        const span = document.createElement('span')
        span.textContent = buf
        if (findings.length) span.dataset.f = findings.join(' ')
        if (open.has(CONTEXT)) span.dataset.ctx = ''
        spans.push(span)
        frag.append(span)
      }
      buf = ''
    }
    for (const ch of value) {
      const c = ch.charCodeAt(0)
      if (!isSentinel(c)) {
        buf += ch
        continue
      }
      flush()
      const closing = c >= CLOSE
      const id = c - (closing ? CLOSE : OPEN)
      const n = open.get(id) ?? 0
      if (closing) {
        if (n <= 1) open.delete(id)
        else open.set(id, n - 1)
      } else open.set(id, n + 1)
    }
    flush()
    node.replaceWith(frag)
  }
  return spans
}
