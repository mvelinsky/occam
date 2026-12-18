<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import type PatternAtlas from '~/components/PatternAtlas.vue'
import { SYNTAX_PATTERNS } from '~/utils/patterns-catalog'

interface Scenario {
  occam: string
  before: string
  hit: string
  after: string
  rule: string
}

const SCENARIOS: Scenario[] = [
  {
    occam: "SAY 'BY EYE' AGAIN. I DARE YOU.",
    before: 'Each new model produces fewer tells, though subtle regressions stay harder to spot ',
    hit: 'by eye',
    after: '.',
    rule: 'prose.craftsman-idiom',
  },
  {
    occam: 'PAT ONE MORE HEAD. SEE WHAT HAPPENS.',
    before: 'Occam flags structural bloat in pull requests, ',
    hit: 'and you decide',
    after: ' which edits matter most.',
    rule: 'prose.empowerment-closer',
  },
  {
    occam: 'THREE CLAUSES. ONE SENTENCE. TRY ME.',
    before: '',
    hit: 'The pipeline compiles the modules, and the suite runs against them, so the deploy script pushes if checks pass.',
    after: '',
    rule: 'prose.clause-centipede',
  },
  {
    occam: 'MANSPLAIN ONE MORE DROPDOWN.',
    before: '',
    hit: 'Select the time window in order to filter every chart below.',
    after: '',
    rule: 'ui.affordance-mansplain',
  },
  {
    occam: 'SIGNPOST ONE MORE SECTION, TIN CAN.',
    before: '',
    hit: 'As we will show',
    after: ' later in Section 3, the parser runs in linear time.',
    rule: 'typst.meta-signposting',
  },
]

const CYCLE_MS = 8500
const UV_CMD = 'uv tool install occam-lint'
const SKILL_CMD = 'npx skills add mvelinsky/occam'
const UI_CMD = 'occam ui'
const UI_SHOT_URL = `${(useRuntimeConfig().app.baseURL || '/').replace(/\/+$/, '')}/occam-ui.png`

const scenarioIndex = ref(0)
const cycleKey = ref(0)
const jolting = ref(false)
const copiedUv = ref(false)
const copiedSkill = ref(false)
const copiedUi = ref(false)
const atlasRef = ref<InstanceType<typeof PatternAtlas>>()

function inspectRule(ruleId: string) {
  atlasRef.value?.jumpToPattern(ruleId)
}

let autoTimer: ReturnType<typeof setInterval> | undefined
let joltTimer: ReturnType<typeof setTimeout> | undefined
let uvTimer: ReturnType<typeof setTimeout> | undefined
let skillTimer: ReturnType<typeof setTimeout> | undefined
let uiTimer: ReturnType<typeof setTimeout> | undefined

function triggerAdvance() {
  scenarioIndex.value = (scenarioIndex.value + 1) % SCENARIOS.length
  cycleKey.value += 1
  jolting.value = true
  if (joltTimer) clearTimeout(joltTimer)
  joltTimer = setTimeout(() => {
    jolting.value = false
  }, 220)
}

function restartAutoTimer() {
  if (autoTimer) clearInterval(autoTimer)
  autoTimer = setInterval(triggerAdvance, CYCLE_MS)
}

function handleStageClick() {
  triggerAdvance()
  restartAutoTimer()
}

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

onMounted(() => {
  restartAutoTimer()
})

onBeforeUnmount(() => {
  if (autoTimer) clearInterval(autoTimer)
  if (joltTimer) clearTimeout(joltTimer)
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

      <div class="hero-stage">
        <div class="cartoon-wrap" :class="{ jolt: jolting }" @click="handleStageClick">
          <div class="speech-single">
            <div
              v-for="(s, idx) in SCENARIOS"
              :key="idx"
              class="bubble-occam"
              :class="{ 'is-ghost': idx !== scenarioIndex }"
              :aria-hidden="idx !== scenarioIndex || undefined"
            >
              <span>{{ s.occam }}</span>
            </div>
          </div>

          <svg
            class="cartoon-svg"
            viewBox="0 56 640 344"
            role="img"
            aria-label="Judge holding a blocky pistol directly at a sweating robot's head"
          >
            <rect x="0" y="56" width="640" height="344" fill="#f6f5f0" />

            <!-- JUDGE -->
            <g class="occam-rig">
              <rect x="64" y="84" width="84" height="20" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="6" />
              <rect x="50" y="98" width="112" height="16" fill="#0a0a0a" />
              <rect x="56" y="114" width="102" height="88" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="6" />
              <rect x="42" y="142" width="14" height="24" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
              <rect x="74" y="130" width="80" height="10" fill="#0a0a0a" />
              <rect x="80" y="145" width="24" height="8" fill="#0a0a0a" />
              <rect x="122" y="145" width="24" height="8" fill="#0a0a0a" />
              <polygon points="154,142 172,166 154,170" fill="#f6f5f0" />
              <polyline
                points="155,142 172,166 155,170"
                fill="none"
                stroke="#0a0a0a"
                stroke-width="6"
                stroke-linejoin="miter"
              />
              <rect x="96" y="182" width="44" height="6" fill="#0a0a0a" />

              <polygon points="14,400 14,228 44,200 176,200 206,248 206,400" fill="#0a0a0a" />
              <polygon points="64,202 112,236 156,202" fill="#f6f5f0" />
            </g>

            <!-- EXTENDED ARM + BLOCKY PISTOL -->
            <g class="gun-rig">
              <rect x="168" y="196" width="108" height="42" fill="#0a0a0a" />
              <polygon points="280,188 310,188 302,244 272,244" fill="#0a0a0a" />
              <rect x="308" y="192" width="28" height="22" fill="none" stroke="#0a0a0a" stroke-width="5" />
              <rect x="318" y="194" width="6" height="14" fill="#ff2a00" />
              <rect x="268" y="198" width="34" height="36" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
              <rect x="286" y="208" width="14" height="5" fill="#0a0a0a" />
              <rect x="286" y="219" width="14" height="5" fill="#0a0a0a" />

              <polygon class="gun-hammer" points="270,146 284,146 290,164 274,164" fill="#ff2a00" />
              <rect x="280" y="158" width="132" height="34" fill="#0a0a0a" />
              <rect x="292" y="165" width="4" height="20" fill="#f6f5f0" />
              <rect x="302" y="165" width="4" height="20" fill="#f6f5f0" />
              <rect x="412" y="165" width="12" height="20" fill="#0a0a0a" />
              <rect x="420" y="156" width="8" height="38" fill="#ff2a00" />
            </g>

            <!-- SIMPLIFIED SWEATING ROBOT -->
            <g class="robot-rig">
              <line x1="518" y1="82" x2="518" y2="114" stroke="#0a0a0a" stroke-width="7" />
              <rect class="antenna-tip" x="510" y="68" width="16" height="16" fill="#ff2a00" />

              <rect x="442" y="114" width="152" height="136" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="7" />

              <polygon points="462,142 504,130 504,138 462,150" fill="#0a0a0a" />
              <polygon points="532,130 574,142 574,150 532,138" fill="#0a0a0a" />

              <rect x="462" y="154" width="42" height="38" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
              <rect x="532" y="154" width="42" height="38" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
              <rect x="467" y="169" width="10" height="10" fill="#0a0a0a" />
              <rect x="537" y="169" width="10" height="10" fill="#0a0a0a" />

              <polyline
                points="476,220 490,210 504,226 518,210 532,226 546,210 560,220"
                fill="none"
                stroke="#0a0a0a"
                stroke-width="5"
                stroke-linecap="square"
                stroke-linejoin="miter"
              />

              <rect x="500" y="250" width="36" height="20" fill="#0a0a0a" />
              <rect x="454" y="270" width="128" height="130" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="7" />

              <rect x="408" y="280" width="46" height="20" fill="#0a0a0a" />
              <rect x="400" y="242" width="24" height="42" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />

              <rect x="582" y="280" width="40" height="20" fill="#0a0a0a" />
              <rect x="602" y="242" width="24" height="42" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />

              <polygon
                class="sweat-drop sweat-1"
                points="612,118 622,134 612,144 602,134"
                fill="#f6f5f0"
                stroke="#0a0a0a"
                stroke-width="4"
              />
              <polygon
                class="sweat-drop sweat-2"
                points="624,162 634,178 624,188 614,178"
                fill="#f6f5f0"
                stroke="#0a0a0a"
                stroke-width="4"
              />
            </g>
          </svg>
        </div>

        <div class="stage-timer" aria-hidden="true">
          <span :key="cycleKey" class="stage-timer-fill" />
        </div>

        <div class="sneak-strip">
          <div
            v-for="(s, idx) in SCENARIOS"
            :key="idx"
            class="sneak-item"
            :class="{ 'is-ghost': idx !== scenarioIndex }"
            :aria-hidden="idx !== scenarioIndex || undefined"
          >
            <p class="sneak-sentence">
              {{ s.before }}<span class="squiggle">{{ s.hit }}</span>{{ s.after }}
            </p>
            <span class="rule-hit">{{ s.rule }}</span>
          </div>
        </div>
      </div>
    </section>

    <!-- 01 / CLI (Full Container Width) -->
    <section class="slab-section">
      <div class="sec-head">
        <div class="sec-eyebrow">
          <span class="sec-num">01</span>
          <span class="sec-label">CLI</span>
        </div>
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

    <!-- 02 / AGENT SKILL (Full Container Width, Stacked Below CLI) -->
    <section class="slab-section">
      <div class="sec-head">
        <div class="sec-eyebrow">
          <span class="sec-num">02</span>
          <span class="sec-label">Agent Skill</span>
        </div>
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

    <!-- 03 / NOT DUMB REGEX + 35 SYNTAX PATTERNS (Full Container Width) -->
    <PatternAtlas ref="atlasRef" />

    <!-- 04 / HOW IT WORKS — Before / After Prose Explaining Occam -->
    <section class="slab-section">
      <div class="sec-head">
        <div class="sec-eyebrow">
          <span class="sec-num">04</span>
          <span class="sec-label">How it works</span>
        </div>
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

    <!-- 05 / CUSTOMISATION — Repo Tree -> occam.yaml -->
    <section class="slab-section">
      <div class="sec-head">
        <div class="sec-eyebrow">
          <span class="sec-num">05</span>
          <span class="sec-label">Customisation</span>
        </div>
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

    <!-- 06 / LOCAL UI — Screenshot + Playground CTA -->
    <section class="slab-section">
      <div class="sec-head">
        <div class="sec-eyebrow">
          <span class="sec-num">06</span>
          <span class="sec-label">Local UI</span>
        </div>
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
