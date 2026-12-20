---
name: occam-ui-tagging
description: >-
  Annotates JSX, TSX, Vue, Svelte, and HTML components with data-occam slot
  attributes so Occam can extract and lint UI microcopy. Use when asked to tag
  or instrument UI components for Occam, add data-occam attributes, prepare
  frontend views for microcopy or AI-slop checks, or when occam parse extracts
  0 slots from a UI file.
---

# Occam UI Component Tagging

Occam only lints UI text inside `.tsx`, `.jsx`, `.vue`, `.svelte`, `.html`, and `.htm` files where elements carry `data-occam="<slot>"` (default attribute configured in `occam.yaml`). Raw untagged DOM nodes are ignored.

## Slot Values for Leaf Text Elements

Place `data-occam` on the **innermost leaf element** wrapping the human-readable copy (`<span>`, `<p>`, `<h3>`, `<small>`). Bare values normalize automatically (`"kpi"` becomes `ui.kpi`).

| `data-occam` value | Target UI element | Enforced rules (`rules/ui.yaml`, `rules/prose.yaml`) |
|---|---|---|
| `"kpi"` | Metric sublabels, delta captions, counter summaries under a hero number | Pure `[number] [noun]` (`0 failures`, `0% rejections`); bans verbs, participles with prepositions (`rejected by...`), auxiliaries, relative clauses, and prose quantifiers (`none`, `every`, `all`, `no`, `zero`) |
| `"stat"` | Inline stat callouts, summary counters, metric pills | Matches `"kpi"` rules |
| `"badge"` | Status pills, tags, chip copy | Pure noun/status phrase; bans verbs, participles, auxiliaries, and relative clauses (`ui.no-verbs-in-kpi`) |
| `"button"` | CTA buttons, action links, dialog submit triggers | Terse `[Verb] (+ [Noun])` action up to 5 words (`Save changes`, `Export CSV`, `Open Playground →`); bans `"Click here..."`, `"please"`, embedded clauses, and multi-sentence copy (`ui.button-bloated-copy`) |
| `"title"` | Card, panel, chart, or section headings (`<h1>`–`<h6>`) | Pure noun/gerund label (`Daily volume`, `Getting Started`, `Routing with URLs`); bans declarative clauses, questions, and imperative commands (`ui.clause-or-punchline-in-title` — put imperatives on `"button"`), pronouns (`prose.heading-pronoun-or-clause`), multi-sentence titles (`prose.multi-sentence-heading`), vague count headers over short copy (`prose.vague-count-heading`), comma-detached trailers (`prose.heading-comma-aside`), axis fragments (`prose.keynote-axis-fragment`), and billboard slogans; pairs with `"subtitle"`, `"caption"`, or `"description"` within **8 lines** |
| `"subtitle"` | Secondary line below a card, section, or chart heading | Bans finite verbs, relative clauses, 3-item tricolons (`ui.no-clauses-in-subtitle`), `[Noun], before and after Y` trailer fragments (`prose.keynote-axis-fragment`), and staccato/copula-dropped/echo slogans (`prose.staccato-slogan`, `prose.copula-drop-slogan`, `prose.contact-clause-echo`, `prose.negation-do-micdrop`); warns on repeated `"title"` words (`ui.subtitle-echoes-title`) |
| `"caption"` | Chart, figure, or table captions in UI layouts | Matches `"subtitle"` rules |
| `"description"` | Empty-state copy, dialog subheadings, setting explanations | Matches `"subtitle"` rules |
| `"hint"` | Filter-bar banners, toolbar instructions, helper text, tooltips | Bans mansplaining filter/click/window affordances (`ui.affordance-mansplain`) and flags 3+ `"Every ..."` sweeps across a view (`ui.every-sweep`) |

## Container Values for Prop-Driven Components

When a component receives microcopy via string props (`prop="..."` or `prop={"..."}`) rather than child text:

- **Any self-closing tag** with `data-occam` (for example `<PageHeader data-occam="page-header" title="..." subtitle="..." />`), OR
- **Container tags** using `data-occam` set to `"page-header"`, `"header"`, `"card"`, `"section"`, or `"chart"`

automatically extract and pair these literal string props:

| Prop name | Extracted scope | Pairing behavior |
|---|---|---|
| `title` | `ui.title` | Anchors `paired_title` for sibling props |
| `subtitle`, `description`, `label`, `caption` | `ui.subtitle` | Pairs with `title` prop |
| `footer`, `sublabel` | `ui.kpi` | Pairs with `title` prop |

## Placement Rules and Extractor Pitfalls

- **Tag leaf text nodes, never outer `<div>` wrappers** (unless extracting literal string props on `card` / `header` / `page-header` / `section` / `chart`). Occam matches `<Tag ... data-occam="...">...</Tag>` up to the first closing `</Tag>`, so tagging a nested `<div>` wrapper truncates on the first inner `</div>`.
- **Keep sibling `title` + `subtitle` pairs within 8 lines.** Separate DOM elements (`<h3 data-occam="title">` + `<p data-occam="subtitle">`) pair only when `subtitle.line - title.line <= 8`.
- **Skip raw numbers, bare field labels, and identifiers.** Do not tag `<strong>$1.03</strong>`, `<strong>3,721</strong>`, `<h4>Spend</h4>`, user IDs, timestamps, or code snippets. Tag the microcopy phrase beside them.
- **Inline JSX expressions inside leaf nodes are safe.** Occam masks `{count}` / `{pct}` / `{rate}` / `{total}` as `0` and other `{expr}` values as `value`, so `<span data-occam="kpi">{failed} failures</span>` lints cleanly as `"0 failures"`.
- **Variable props are ignored.** Props like `subtitle={dynamicText}` are not extracted; only literal strings (`subtitle="..."` or `subtitle={"..."}`) are read from container props.

## Tagging Example

```tsx
export function TelemetryView({ errRate }: { errRate: number }) {
  return (
    <main>
      {/* Self-closing header: extracts title -> ui.title and subtitle -> ui.subtitle */}
      <PageHeader
        data-occam="page-header"
        title="AI telemetry"
        subtitle="Latency, spend, and error rates (UTC)"
      />

      {/* Helper banner: leaf element tagged as hint */}
      <p data-occam="hint">UTC window: last 24 hours</p>

      {/* KPI card: leave label and hero number untagged; tag the microcopy leaf */}
      <div className="card">
        <h4>Model calls</h4>
        <strong>5,579</strong>
        <span data-occam="kpi">{errRate}% rejections</span>
      </div>

      {/* Chart header: title + subtitle within 8 lines for overlap checking */}
      <section>
        <h3 data-occam="title">Daily volume</h3>
        <p data-occam="subtitle">95th percentile in UTC</p>
      </section>
    </main>
  );
}
```

## Validation Loop

1. Add `data-occam` attributes to leaf microcopy elements and prop-driven headers/cards.
2. Verify slot extraction and title pairing:
   ```bash
   occam parse path/to/Component.tsx
   ```
   Confirm every expected `[ui.kpi]`, `[ui.title]`, `[ui.subtitle] (title='...')`, and `[ui.hint]` slot appears.
3. Run the linter and fix findings until clean:
   ```bash
   occam check --strict path/to/Component.tsx
   ```
