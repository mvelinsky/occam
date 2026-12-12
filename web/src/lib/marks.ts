import { severityRank, type Finding } from '../api'

export const isWide = (f: Finding) =>
  f.marks.length === 1 && f.marks[0][0] === f.range[0] && f.marks[0][1] === f.range[1]

/** Classes for a run of text covered by the findings at `indices`. */
export function markClasses(indices: number[], findings: Finding[], activeIdx: number, hoveredIdx: number): string[] {
  const top = indices.reduce((a, b) =>
    severityRank[findings[b].severity] < severityRank[findings[a].severity] ? b : a,
  )
  const cls = ['mark', `sev-${findings[top].severity}`]
  if (indices.every((i) => isWide(findings[i]))) cls.push('wide')
  else if (indices.length > 1) cls.push('stacked')
  const focus = activeIdx >= 0 ? activeIdx : hoveredIdx
  if (indices.includes(activeIdx) || indices.includes(hoveredIdx)) cls.push('hot')
  else if (focus >= 0) cls.push('cold')
  return cls
}
