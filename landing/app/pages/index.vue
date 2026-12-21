<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'
import type PatternAtlas from '~/components/PatternAtlas.vue'
import { SYNTAX_PATTERNS } from '~/utils/patterns-catalog'

const UV_CMD = 'uv tool install occam-lint'
const SKILL_CMD = 'npx skills add mvelinsky/occam'
const UI_CMD = 'occam ui'
const UI_SHOT_URL = `${(useRuntimeConfig().app.baseURL || '/').replace(/\/+$/, '')}/occam-ui.png`

const copiedUv = ref(false)
const copiedSkill = ref(false)
const copiedUi = ref(false)
const atlasRef = ref<InstanceType<typeof PatternAtlas>>()

function inspectRule(ruleId: string) {
  atlasRef.value?.jumpToPattern(ruleId)
}

let uvTimer: ReturnType<typeof setTimeout> | undefined
let skillTimer: ReturnType<typeof setTimeout> | undefined
let uiTimer: ReturnType<typeof setTimeout> | undefined

async function copyText(cmd: string, which: 'uv' | 'skill' | 'ui') {
  try {
    await navigator.clipboard.writeText(cmd)
  } catch {
    // Clipboard unavailable in non-secure context
  }
  if (which === 'uv') {
    copiedUv.value = true
    if (uvTimer) clearTimeout(uvTimer)
    uvTimer = setTimeout(() => {
      copiedUv.value = false
    }, 1200)
  } else if (which === 'skill') {
    copiedSkill.value = true
    if (skillTimer) clearTimeout(skillTimer)
    skillTimer = setTimeout(() => {
      copiedSkill.value = false
    }, 1200)
  } else {
    copiedUi.value = true
    if (uiTimer) clearTimeout(uiTimer)
    uiTimer = setTimeout(() => {
      copiedUi.value = false
    }, 1200)
  }
}

onBeforeUnmount(() => {
  if (uvTimer) clearTimeout(uvTimer)
  if (skillTimer) clearTimeout(skillTimer)
  if (uiTimer) clearTimeout(uiTimer)
})
</script>

<template>
  <div class="frame">
    <header class="topbar">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 20 20" width="16" height="16">
            <path d="M4 16 L16 4" stroke="currentColor" stroke-width="3.2" stroke-linecap="square" />
          </svg>
        </span>
        <span>OCCAM</span>
      </div>
      <div class="topbar-meta">
        <a
          href="https://github.com/mvelinsky/occam"
          target="_blank"
          rel="noopener noreferrer"
          class="topbar-link"
        >
          <svg viewBox="0 0 16 16" width="14" height="14" fill="currentColor" aria-hidden="true">
            <path
              d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"
            />
          </svg>
          <span>GitHub</span>
        </a>
        <NuxtLink to="/playground" class="topbar-nav">Playground →</NuxtLink>
      </div>
    </header>

    <!-- HERO -->
    <section class="hero">
      <div class="hero-copy">
        <div class="hero-copy-inner">
          <h1 class="hero-title" data-occam="prose.heading">
            Death to <span class="accent-word">Claudish.</span>
          </h1>
          <p class="hero-motto" data-occam="subtitle">
            Your personal bodyguard against AI-slop.
          </p>
        </div>
      </div>

      <GavelInterrogation @inspect-rule="inspectRule" />
    </section>

    <!-- CLI (Full Container Width) -->
    <section class="slab-section">
      <div class="sec-head">
        <h2 class="sec-title">CLI</h2>
        <span class="sec-meta">Python 3.11+ · en_core_web_sm bundled</span>
      </div>

      <div class="terminal-slab">
        <div class="slab-install">
          <pre class="cli-cmd"><span class="prompt">$</span>{{ UV_CMD }}</pre>
          <button class="btn-block" type="button" @click="copyText(UV_CMD, 'uv')">
            {{ copiedUv ? 'COPIED' : 'COPY' }}
          </button>
        </div>

        <pre class="slab-body"><span class="prompt">$</span> occam "Each new model produces fewer tells, and the ones that remain are harder to spot by eye."

<span class="cli-loc">&lt;inline&gt;:1:1</span>  <span class="cli-err">error</span>    <span class="cli-rule">[prose.anaphor-seesaw]</span>
  <span class="squiggle">Each new model produces fewer tells, and the ones that remain are harder to spot by eye.</span>

<span class="cli-loc">&lt;inline&gt;:1:1</span>  <span class="cli-warn">warning</span>  <span class="cli-rule">[prose.craftsman-idiom]</span>
  Each new model produces fewer tells, and the ones that remain are harder to spot <span class="squiggle">by eye</span>.</pre>
      </div>
    </section>

    <!-- AGENT SKILL (Full Container Width, Stacked Below CLI) -->
    <section class="slab-section">
      <div class="sec-head">
        <h2 class="sec-title">Agent Skill</h2>
        <span class="sec-meta">Cursor · Claude Code · Codex</span>
      </div>

      <p class="sec-lead" data-occam="prose.body">
        Install the skill for instant protection. Your agent runs Occam and blocks Claudish on sight.
      </p>

      <div class="terminal-slab">
        <div class="slab-install">
          <pre class="cli-cmd"><span class="prompt">$</span>{{ SKILL_CMD }}</pre>
          <button class="btn-block" type="button" @click="copyText(SKILL_CMD, 'skill')">
            {{ copiedSkill ? 'COPIED' : 'COPY' }}
          </button>
        </div>

        <pre class="slab-body"><span class="cli-ok">+</span> <span class="cli-rule">skills/occam</span>              <span class="cli-dim">Markdown (.md) · Typst (.typ) · UI microcopy</span>
<span class="cli-ok">+</span> <span class="cli-rule">skills/occam-ui-tagging</span>   <span class="cli-dim">data-occam slot instrumentation</span>

<span class="prompt">&gt;</span> /occam README.md
<span class="prompt">$</span> occam check --strict README.md
  <span class="cli-ok">✓ 0 findings. Razor clean.</span></pre>
      </div>
    </section>

    <!-- SYNTAX PATTERNS (Full Container Width) -->
    <PatternAtlas ref="atlasRef" />

    <!-- HOW IT WORKS — Before / After Prose Explaining Occam -->
    <section class="slab-section">
      <div class="sec-head">
        <h2 class="sec-title">How it works</h2>
      </div>

      <div class="ba-grid">
        <article class="ba-col ba-before">
          <div class="ba-chrome">
            <span>README.md</span>
            <span class="ba-chrome-bad">7 findings</span>
          </div>

          <h3 class="ba-heading">
            <span class="squiggle">How Occam works, and why it catches slop</span>
            <button type="button" class="ba-hit-pill" @click="inspectRule('prose.heading-pronoun-or-clause')">
              heading-pronoun-or-clause
            </button>
          </h3>

          <p class="ba-md-p">
            <span class="squiggle">Not just a word blacklist —</span> a structural prose firewall.
            <button type="button" class="ba-hit-pill" @click="inspectRule('prose.staged-contrast')">
              staged-contrast
            </button>
          </p>

          <p class="ba-md-p">
            Occam parses each file into text slots, and the daemon builds <code>spaCy</code> dependency trees in RAM,
            so subsequent checks finish in 55 ms<span class="squiggle">, plus</span> fenced code blocks get skipped
            automatically.
            <button type="button" class="ba-hit-pill" @click="inspectRule('prose.comma-plus-bolton')">
              comma-plus-bolton
            </button>
            <span class="squiggle">The ones that match</span> a syntax rule are flagged with a rewrite hint, and
            <span class="squiggle">the ones for the rest</span> pass through <span class="squiggle">by eye</span>.
            <button type="button" class="ba-hit-pill" @click="inspectRule('prose.anaphor-seesaw')">
              anaphor-seesaw
            </button>
            <button type="button" class="ba-hit-pill" @click="inspectRule('prose.craftsman-idiom')">
              craftsman-idiom
            </button>
          </p>

          <p class="ba-md-p">
            <span class="squiggle">One CLI routes three formats out of the box: Markdown docs check headings and body prose, Typst papers strip math and inspect figure captions, and UI components check microcopy tagged with <code>data-occam</code> attributes.</span>
            <button type="button" class="ba-hit-pill" @click="inspectRule('prose.inline-colon-list')">
              inline-colon-list
            </button>
            Occam exits non-zero on errors, <span class="squiggle">and you decide</span> whether warnings fail your CI
            pipeline.
            <button type="button" class="ba-hit-pill" @click="inspectRule('prose.empowerment-closer')">
              empowerment-closer
            </button>
          </p>
        </article>

        <div class="ba-arrow" aria-hidden="true">
          <svg viewBox="0 0 52 32" width="52" height="32">
            <line x1="2" y1="16" x2="46" y2="16" stroke="currentColor" stroke-width="3.5" stroke-linecap="square" />
            <polyline
              points="34,4 48,16 34,28"
              fill="none"
              stroke="currentColor"
              stroke-width="3.5"
              stroke-linecap="square"
              stroke-linejoin="miter"
            />
          </svg>
        </div>

        <article class="ba-col ba-after">
          <div class="ba-chrome">
            <span>README.md</span>
            <span class="ba-chrome-good">✓ 0 findings</span>
          </div>

          <h3 class="ba-heading" data-occam="prose.heading">Occam architecture</h3>

          <p class="ba-md-p" data-occam="prose.body">
            Structural linting on <code>spaCy</code> dependency trees.
          </p>

          <p class="ba-md-p" data-occam="prose.body">
            A loopback daemon keeps <code>en_core_web_sm</code> warm in RAM for 55 ms checks. Violations print line
            numbers, rule IDs, and rewrite hints.
          </p>

          <p class="ba-md-p" data-occam="prose.body">
            Three built-in parsers route files automatically:
          </p>

          <ul class="ba-md-list">
            <li data-occam="prose.body">
              Markdown (<code>.md</code>, <code>.mdx</code>) extracts headings and paragraphs, skipping code fences.
            </li>
            <li data-occam="prose.body">
              Typst (<code>.typ</code>) strips math and checks headings, prose, and figure captions.
            </li>
            <li data-occam="prose.body">
              UI markup (<code>.tsx</code>, <code>.vue</code>, <code>.svelte</code>, <code>.html</code>) checks
              <code>data-occam</code> slots.
            </li>
          </ul>

          <p class="ba-md-p" data-occam="prose.body">
            Exit code 1 blocks CI and forces agents to rewrite (<code>--strict</code> fails on warnings).
          </p>
        </article>
      </div>
    </section>

    <!-- CUSTOMISATION — Repo Tree -> occam.yaml -->
    <section class="slab-section">
      <div class="sec-head">
        <h2 class="sec-title">Customisation</h2>
        <span class="sec-meta">occam.yaml · inherit · disable · custom rules</span>
      </div>

      <div class="ba-grid">
        <article class="ba-col cust-pane">
          <div class="ba-chrome">
            <span>your-repo/</span>
            <span class="cli-dim">auto-discovered</span>
          </div>

          <pre class="cust-pre"><span class="cli-dim">your-repo/</span>
├── docs/
│   └── guide.md
├── src/
│   └── Dashboard.tsx
├── <span class="cust-file-hit">occam.yaml</span>
└── README.md</pre>
        </article>

        <div class="ba-arrow" aria-hidden="true">
          <svg viewBox="0 0 52 32" width="52" height="32">
            <line x1="2" y1="16" x2="46" y2="16" stroke="currentColor" stroke-width="3.5" stroke-linecap="square" />
            <polyline
              points="34,4 48,16 34,28"
              fill="none"
              stroke="currentColor"
              stroke-width="3.5"
              stroke-linecap="square"
              stroke-linejoin="miter"
            />
          </svg>
        </div>

        <article class="ba-col cust-pane cust-pane-yaml">
          <div class="ba-chrome">
            <span>occam.yaml</span>
            <span class="ba-chrome-good">inherit: true (default)</span>
          </div>

          <pre class="cust-pre"><span class="yaml-key">inherit</span>: <span class="yaml-val">true</span>          <span class="yaml-comment"># set false to drop all built-in rules</span>

<span class="yaml-key">disable</span>:
  - <span class="yaml-val">prose.craftsman-idiom</span>
  - <span class="yaml-val">typst.*</span>            <span class="yaml-comment"># exact rule IDs or globs</span>

<span class="yaml-key">rules</span>:
  - <span class="yaml-key">id</span>: <span class="yaml-val">house.no-synergy</span>
    <span class="yaml-key">severity</span>: <span class="yaml-val">error</span>
    <span class="yaml-key">scope</span>: [<span class="yaml-val">prose.body</span>, <span class="yaml-val">prose.heading</span>]
    <span class="yaml-key">any</span>:
      - <span class="yaml-key">tree</span>: <span class="yaml-val">"@synergy"</span>
      - <span class="yaml-key">tree</span>: <span class="yaml-val">"@leverage"</span>
    <span class="yaml-key">message</span>: <span class="yaml-val">"Drop corporate buzzwords."</span>
    <span class="yaml-key">fix</span>: <span class="yaml-val">"Name the concrete mechanism."</span></pre>
        </article>
      </div>
    </section>

    <!-- LOCAL UI — Screenshot + Playground CTA -->
    <section class="slab-section">
      <div class="sec-head">
        <h2 class="sec-title">Local UI</h2>
        <span class="sec-meta">localhost:4747 · live editor + syntax-tree debugger</span>
      </div>

      <div class="terminal-slab ui-cmd-slab">
        <div class="slab-install">
          <pre class="cli-cmd"><span class="prompt">$</span>{{ UI_CMD }}</pre>
          <button class="btn-block" type="button" @click="copyText(UI_CMD, 'ui')">
            {{ copiedUi ? 'COPIED' : 'COPY' }}
          </button>
        </div>
      </div>

      <div class="terminal-slab">
        <div class="ui-shot-wrap">
          <img
            :src="UI_SHOT_URL"
            alt="Occam local UI showing live Markdown linting, finding inspector, DSL predicate breakdown, and spaCy dependency tree"
            class="ui-shot"
            loading="lazy"
          />
        </div>

        <div class="slab-footer">
          <span class="slab-footer-note" data-occam="hint">Browser WASM preview (zero install, 100% local)</span>
          <NuxtLink to="/playground" class="slab-footer-cta" data-occam="button">Open Playground →</NuxtLink>
        </div>
      </div>
    </section>

    <!-- KPI NUMBERS -->
    <footer class="kpi-strip">
      <div class="kpi-cell">
        <strong class="kpi-num">{{ SYNTAX_PATTERNS.length }}</strong>
        <span class="kpi-label" data-occam="kpi">{{ SYNTAX_PATTERNS.length }} syntax rules</span>
      </div>
      <div class="kpi-cell">
        <strong class="kpi-num">55 ms</strong>
        <span class="kpi-label" data-occam="kpi">55 ms warm latency</span>
      </div>
      <div class="kpi-cell">
        <strong class="kpi-num accent">6.8 MB</strong>
        <span class="kpi-label" data-occam="kpi">6.8 MB local model</span>
      </div>
      <div class="kpi-cell">
        <strong class="kpi-num">0</strong>
        <span class="kpi-label" data-occam="kpi">0 Claudish survivors</span>
      </div>
    </footer>
  </div>
</template>
