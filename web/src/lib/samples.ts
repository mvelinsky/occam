import type { Mode, Rule } from '../api'

export interface Sample {
  label: string
  mode: Exclude<Mode, 'auto'>
  text: string
}

const firstBad = (r: Rule) => r.examples[0]?.bad.trim()

function chunk<T>(items: T[], size: number): T[][] {
  const out: T[][] = []
  for (let i = 0; i < items.length; i += size) out.push(items.slice(i, i + size))
  return out
}

/** Every sample is stitched from engine-verified `occam synth` examples, so each line is known to fire. */
export function buildSamples(rules: Rule[]): Sample[] {
  const prose = rules.filter((r) => r.id.startsWith('prose.') && r.examples.length)
  const heading = prose.find((r) => r.scope.includes('prose.heading'))
  const body = prose.filter((r) => r !== heading).map(firstBad)
  const md = [
    `# ${heading ? firstBad(heading) : 'Notes'}`,
    ...chunk(body.slice(0, 4), 2).map((p) => p.join(' ')),
    '```sh\noccam check README.md   # code is skipped\n```',
    ...body.slice(4).map((b) => `- ${b}`),
  ].join('\n\n')

  const typ = rules.filter((r) => r.id.startsWith('typst.') && r.examples.length)
  const caption = typ.find((r) => r.scope.includes('prose.caption'))
  const typText = [
    '#set page(width: 16cm)',
    '= Results',
    typ
      .filter((r) => r !== caption)
      .map(firstBad)
      .join(' '),
    caption ? `#figure(rect(), caption: [${firstBad(caption)}])` : '',
  ]
    .filter(Boolean)
    .join('\n\n')

  const uiLines: string[] = []
  for (const r of rules.filter((x) => x.id.startsWith('ui.') && x.examples.length)) {
    const ex = r.examples[0]
    const scope = r.scope[0]?.replace(/^ui\./, '')
    const prefix = scope && scope !== '*' ? `${scope}: ` : ''
    if (ex.paired_title) uiLines.push(`title: ${ex.paired_title}`)
    for (const part of ex.bad.split(' | ')) uiLines.push(`${prefix}${part.trim()}`)
  }

  return [
    { label: 'prose', mode: 'markdown', text: md + '\n' },
    { label: 'ui copy', mode: 'ui', text: uiLines.join('\n') + '\n' },
    { label: 'typst', mode: 'typst', text: typText + '\n' },
  ].filter((s) => s.text.trim().length > 1) as Sample[]
}
