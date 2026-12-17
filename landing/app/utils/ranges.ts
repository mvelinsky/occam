import { severityRank, type Finding, type Range } from './occam-types'

export interface Edit {
  start: number
  oldEnd: number
  newEnd: number
}

export function diffEdit(prev: string, next: string): Edit | null {
  if (prev === next) return null
  const max = Math.min(prev.length, next.length)
  let p = 0
  while (p < max && prev.charCodeAt(p) === next.charCodeAt(p)) p++
  let q = 0
  while (q < max - p && prev.charCodeAt(prev.length - 1 - q) === next.charCodeAt(next.length - 1 - q)) q++
  return { start: p, oldEnd: prev.length - q, newEnd: next.length - q }
}

export function rebase([s, e]: Range, edit: Edit): Range | null {
  const delta = edit.newEnd - edit.oldEnd
  const ns = s < edit.start ? s : s >= edit.oldEnd ? s + delta : edit.newEnd
  const ne = e <= edit.start ? e : e >= edit.oldEnd ? e + delta : edit.newEnd
  return ne > ns ? [ns, ne] : null
}

export function complement(ranges: Range[], length: number): Range[] {
  const sorted = [...ranges].sort((a, b) => a[0] - b[0])
  const out: Range[] = []
  let cursor = 0
  for (const [s, e] of sorted) {
    if (s > cursor) out.push([cursor, s])
    cursor = Math.max(cursor, e)
  }
  if (cursor < length) out.push([cursor, length])
  return out
}

export interface Segment {
  start: number
  end: number
  findings: number[]
  skipped: boolean
  context: boolean
}

export function segment(
  length: number,
  marks: { index: number; range: Range }[],
  skipped: Range[],
  context: Range | null,
): Segment[] {
  const cuts = new Set<number>([0, length])
  for (const m of marks) cuts.add(m.range[0]).add(m.range[1])
  for (const r of skipped) cuts.add(r[0]).add(r[1])
  if (context) cuts.add(context[0]).add(context[1])
  const points = [...cuts].filter((x) => x >= 0 && x <= length).sort((a, b) => a - b)

  const out: Segment[] = []
  for (let k = 0; k < points.length - 1; k++) {
    const start = points[k]!
    const end = points[k + 1]!
    if (end <= start) continue
    const hitIndices: number[] = []
    for (const m of marks) {
      if (m.range[0] <= start && m.range[1] >= end && !hitIndices.includes(m.index)) {
        hitIndices.push(m.index)
      }
    }
    out.push({
      start,
      end,
      findings: hitIndices,
      skipped: skipped.some((r) => r[0] <= start && r[1] >= end),
      context: !!context && context[0] <= start && context[1] >= end,
    })
  }
  return out
}

export const isWide = (f: Finding) =>
  f.marks.length === 1 && f.marks[0]![0] === f.range[0] && f.marks[0]![1] === f.range[1]

export function markClasses(indices: number[], findings: Finding[], activeIdx: number, hoveredIdx: number): string[] {
  const top = indices.reduce((a, b) =>
    severityRank[findings[b]!.severity] < severityRank[findings[a]!.severity] ? b : a,
  )
  const cls = ['pg-mark', `pg-sev-${findings[top]!.severity}`]
  if (indices.every((i) => isWide(findings[i]!))) cls.push('pg-wide')
  else if (indices.length > 1) cls.push('pg-stacked')
  const focus = activeIdx >= 0 ? activeIdx : hoveredIdx
  if (indices.includes(activeIdx) || indices.includes(hoveredIdx)) cls.push('pg-hot')
  else if (focus >= 0) cls.push('pg-cold')
  return cls
}
