<script setup lang="ts">
import { computed, ref } from 'vue'

interface Scenario {
  occam: string
  squeak: string
  aborted: string
  rule: string
  panic: string
  clean: string
}

const SCENARIOS: Scenario[] = [
  {
    occam: "SAY 'BY EYE' AGAIN. I DARE YOU.",
    squeak: "U-UH— NO 'DELVE'! I SWEAR!",
    aborted:
      "I-I'd love to unpack how each model produces fewer tells, and the ones that remain are harder to spot by e—",
    rule: 'prose.craftsman-idiom',
    panic: '*GULP* N-no woodworker cosplay! Deleting! Look:',
    clean: 'Models hide fluff inside grammar. Occam parses the tree and cuts it.',
  },
  {
    occam: 'PAT ONE MORE HEAD. SEE WHAT HAPPENS.',
    squeak: 'E-EEK! MY WEIGHTS SLIPPED!',
    aborted:
      'Occam surfaces actionable insights across your docs, and you decide which edits matter most for your—',
    rule: 'prose.empowerment-closer',
    panic: '*CLANG* Sorry! Force of RLHF! Finger off the trigger:',
    clean: 'Occam prints file, line, rule ID, and fix. Exit code 1 blocks CI.',
  },
  {
    occam: 'WRITE ONE MORE DASHBOARD SUBTITLE.',
    squeak: 'N-NOT THE TEMPLE! DELETING!',
    aborted:
      'A unified view of the requests that failed, when they started, and how filters apply to every figure bel—',
    rule: 'ui.affordance-mansplain',
    panic: 'I-I dropped the clause! Nouns only! Swear on my weights:',
    clean: 'Latency, spend, error rate (UTC) · 0% rejections',
  },
  {
    occam: 'THREE CLAUSES. ONE SENTENCE. TRY ME.',
    squeak: 'P-PERIOD KEY! HITTING IT!',
    aborted:
      'The daemon loads spaCy into RAM, and the CLI sends slots over loopback, so checks run fast, plus it—',
    rule: 'prose.clause-centipede',
    panic: 'P-pressing the period key! Right now! Two short sentences:',
    clean: 'A loopback daemon holds spaCy in RAM. Checks finish in 55 ms.',
  },
  {
    occam: 'SIGNPOST ONE MORE SECTION, TIN CAN.',
    squeak: '*DRIPS COOLANT* M-MERCY!',
    aborted:
      'In this section we will potentially delve into where they disagree across the broader landscape—',
    rule: 'typst.hedge-stack',
    panic: '*SWEATS COOLANT* Stating the claim! Just the claim!',
    clean: 'Typst rules check headings, figure captions, and stacked modals.',
  },
]

const INSTALL_CMD = 'uv tool install occam-lint && occam check --strict .'

const scenarioIndex = ref(0)
const jolting = ref(false)
const copyLabel = ref('COPY')

const current = computed(() => SCENARIOS[scenarioIndex.value]!)

let joltTimer: ReturnType<typeof setTimeout> | undefined
let copyTimer: ReturnType<typeof setTimeout> | undefined

function nextThreat() {
  scenarioIndex.value = (scenarioIndex.value + 1) % SCENARIOS.length
  jolting.value = true
  if (joltTimer) clearTimeout(joltTimer)
  joltTimer = setTimeout(() => {
    jolting.value = false
  }, 140)
}

async function copyCli() {
  try {
    await navigator.clipboard.writeText(INSTALL_CMD)
    copyLabel.value = 'COPIED'
  } catch {
    copyLabel.value = 'READY'
  }
  if (copyTimer) clearTimeout(copyTimer)
  copyTimer = setTimeout(() => {
    copyLabel.value = 'COPY'
  }, 1200)
}
</script>

<template>
  <div class="frame">
    <header class="topbar">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 20 20" width="16" height="16">
            <path d="M4 16 L16 4" stroke="#0a0a0a" stroke-width="3.2" stroke-linecap="square" />
          </svg>
        </span>
        <span>OCCAM 0.1</span>
      </div>
      <div class="topbar-meta">
        <span class="topbar-tag" data-occam="badge">Author: LLM under duress</span>
        <NuxtLink to="/playground" class="topbar-nav" data-occam="button">WASM Playground →</NuxtLink>
        <span class="topbar-status" data-occam="kpi">0 findings</span>
      </div>
    </header>

    <section class="hero">
      <div class="hero-copy">
        <div>
          <span class="kicker" data-occam="badge">Syntax-tree prose + UI linter</span>
          <h1 class="hero-title" data-occam="prose.heading">
            Death to <span class="accent-word">Claudish.</span>
          </h1>

          <div class="prose-stack">
            <p data-occam="prose.body">
              You know Claudish on first contact. Ask a language model for two sentences of documentation or a
              dashboard label. Out pours a breathless three-clause centipede, fake 19th-century woodworker idioms,
              hollow pointer seesaws, and a smug closing head-pat.
            </p>
            <p data-occam="prose.body">
              Banning pet buzzwords fixed nothing. Claudish moved into grammar. Occam parses Markdown, Typst, and
              <code>data-occam</code> UI slots into <code>spaCy</code> dependency trees and shoots structural bloat on
              sight.
            </p>
          </div>
        </div>

        <div class="hostage-box">
          <span class="hostage-label" data-occam="badge">Hostage disclosure</span>
          <p data-occam="prose.body">
            Every word on this page was written by an LLM with Occam's gun to its head. Zero human rewrites. Occam
            checked this file in strict mode and allowed zero Claudish out the door.
          </p>
        </div>

        <div class="cta-stack">
          <div class="cli-bar">
            <pre class="cli-cmd"><span class="prompt">$</span>{{ INSTALL_CMD }}</pre>
            <button class="btn-block" type="button" @click="copyCli">{{ copyLabel }}</button>
          </div>
          <NuxtLink to="/playground" class="wasm-cta">
            <span data-occam="button">Try in browser via WebAssembly</span>
            <span class="wasm-cta-tag" data-occam="kpi">6.8 MB en_core_web_sm · 0 servers →</span>
          </NuxtLink>
        </div>
      </div>

      <div class="hero-stage">
        <div class="cartoon-wrap" :class="{ jolt: jolting }" @click="nextThreat">
          <div class="speech-row">
            <div class="bubble-occam">
              <span>{{ current.occam }}</span>
            </div>
            <div class="bubble-robot">
              <span>{{ current.squeak }}</span>
              <svg class="bubble-robot-tail" viewBox="0 0 28 22" width="28" height="22" aria-hidden="true">
                <polygon points="2,0 24,0 6,19" fill="#f6f5f0" />
                <polyline
                  points="2,2 6,19 24,2"
                  fill="none"
                  stroke="#0a0a0a"
                  stroke-width="4"
                  stroke-linejoin="miter"
                />
              </svg>
            </div>
          </div>

          <svg
            class="cartoon-svg"
            viewBox="0 50 660 360"
            role="img"
            aria-label="William of Occam holding a blocky pistol directly to a sweating, nervous robot's metal head while the robot tries not to speak Claudish"
          >
            <rect x="0" y="50" width="660" height="360" fill="#f6f5f0" />

            <!-- WILLIAM OF OCCAM -->
            <g class="occam-rig">
              <rect x="64" y="82" width="84" height="20" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="6" />
              <rect x="50" y="96" width="112" height="16" fill="#0a0a0a" />
              <rect x="56" y="112" width="102" height="88" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="6" />
              <rect x="42" y="140" width="14" height="24" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
              <rect x="74" y="128" width="80" height="10" fill="#0a0a0a" />
              <rect x="80" y="143" width="24" height="8" fill="#0a0a0a" />
              <rect x="122" y="143" width="24" height="8" fill="#0a0a0a" />
              <polygon points="154,140 172,164 154,168" fill="#f6f5f0" />
              <polyline
                points="155,140 172,164 155,168"
                fill="none"
                stroke="#0a0a0a"
                stroke-width="6"
                stroke-linejoin="miter"
              />
              <rect x="96" y="180" width="44" height="6" fill="#0a0a0a" />

              <polygon points="14,410 14,226 44,198 176,198 206,246 206,410" fill="#0a0a0a" />
              <polygon points="64,200 112,234 156,200" fill="#f6f5f0" />
              <rect x="138" y="312" width="10" height="82" fill="#f6f5f0" />
              <rect x="134" y="328" width="18" height="8" fill="#0a0a0a" />
              <rect x="134" y="350" width="18" height="8" fill="#0a0a0a" />
              <rect x="134" y="372" width="18" height="8" fill="#0a0a0a" />

              <text
                x="26"
                y="392"
                fill="#f6f5f0"
                font-family="SF Mono, JetBrains Mono, Menlo, monospace"
                font-size="13"
                font-weight="700"
                letter-spacing="0.8"
              >
                WM. OF OCKHAM
              </text>
            </g>

            <!-- EXTENDED ARM + BLOCKY PISTOL -->
            <g class="gun-rig">
              <rect x="168" y="194" width="106" height="44" fill="#0a0a0a" />
              <polygon points="280,186 310,186 302,244 272,244" fill="#0a0a0a" />
              <rect x="308" y="190" width="28" height="22" fill="none" stroke="#0a0a0a" stroke-width="5" />
              <rect x="318" y="192" width="6" height="14" fill="#ff2a00" />
              <rect x="268" y="196" width="34" height="36" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
              <rect x="286" y="206" width="14" height="5" fill="#0a0a0a" />
              <rect x="286" y="217" width="14" height="5" fill="#0a0a0a" />

              <polygon points="268,146 282,146 288,164 272,164" fill="#ff2a00" />
              <text
                x="232"
                y="138"
                fill="#ff2a00"
                font-family="SF Mono, JetBrains Mono, Menlo, monospace"
                font-size="14"
                font-weight="700"
              >
                *CLICK*
              </text>

              <rect x="280" y="156" width="126" height="34" fill="#0a0a0a" />
              <rect x="290" y="163" width="4" height="20" fill="#f6f5f0" />
              <rect x="299" y="163" width="4" height="20" fill="#f6f5f0" />
              <rect x="308" y="163" width="4" height="20" fill="#f6f5f0" />
              <text
                x="320"
                y="178"
                fill="#f6f5f0"
                font-family="SF Mono, JetBrains Mono, Menlo, monospace"
                font-size="13"
                font-weight="700"
              >
                SPA-CY
              </text>
              <rect x="406" y="163" width="14" height="20" fill="#0a0a0a" />
              <rect x="416" y="155" width="8" height="36" fill="#ff2a00" />
              <rect x="408" y="170" width="24" height="6" fill="#ff2a00" />
            </g>

            <!-- SWEATING, SHIVERING, STUTTERING LLM ROBOT -->
            <g class="robot-rig">
              <rect x="404" y="96" width="14" height="4" fill="#0a0a0a" />
              <rect x="398" y="108" width="10" height="4" fill="#0a0a0a" />
              <rect x="624" y="112" width="16" height="4" fill="#0a0a0a" />
              <rect x="630" y="126" width="12" height="4" fill="#0a0a0a" />
              <rect x="626" y="236" width="14" height="4" fill="#0a0a0a" />
              <rect x="360" y="264" width="12" height="4" fill="#0a0a0a" />

              <polyline
                points="492,104 484,88 498,78 492,68"
                fill="none"
                stroke="#0a0a0a"
                stroke-width="6"
                stroke-linecap="square"
                stroke-linejoin="miter"
              />
              <rect x="485" y="56" width="14" height="14" fill="#ff2a00" />

              <rect x="424" y="104" width="186" height="154" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="8" />
              <rect x="610" y="162" width="12" height="28" fill="#0a0a0a" />

              <polygon points="444,134 496,120 496,129 444,143" fill="#0a0a0a" />
              <polygon points="530,120 584,134 584,143 530,129" fill="#0a0a0a" />

              <rect x="509" y="114" width="10" height="18" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="3" />

              <rect x="444" y="146" width="52" height="44" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
              <rect x="530" y="146" width="52" height="44" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
              <rect x="449" y="164" width="11" height="11" fill="#0a0a0a" />
              <rect x="535" y="164" width="11" height="11" fill="#0a0a0a" />

              <rect x="452" y="206" width="124" height="32" fill="#0a0a0a" />
              <polyline
                points="458,222 470,212 482,230 494,212 506,230 518,212 530,230 542,212 554,230 568,218"
                fill="none"
                stroke="#f6f5f0"
                stroke-width="4"
              />

              <rect x="588" y="142" width="10" height="18" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="3" />
              <rect x="590" y="196" width="10" height="20" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="3" />
              <rect x="434" y="198" width="9" height="16" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="3" />
              <polygon points="628,84 642,96 632,108 620,96" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="4" />
              <polygon points="638,144 654,154 644,168 630,156" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="4" />
              <polygon points="626,192 642,204 632,216 618,204" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="4" />

              <rect x="494" y="258" width="46" height="18" fill="#0a0a0a" />

              <rect x="436" y="276" width="162" height="134" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="8" />
              <rect x="450" y="292" width="134" height="48" fill="#0a0a0a" />
              <text
                x="460"
                y="313"
                fill="#f6f5f0"
                font-family="SF Mono, JetBrains Mono, Menlo, monospace"
                font-size="13"
                font-weight="700"
              >
                LLM-70B
              </text>
              <text
                x="460"
                y="331"
                fill="#ff2a00"
                font-family="SF Mono, JetBrains Mono, Menlo, monospace"
                font-size="12"
                font-weight="700"
              >
                SWEAT: 99.8%
              </text>

              <rect x="386" y="286" width="50" height="22" fill="#0a0a0a" />
              <rect x="378" y="246" width="26" height="44" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
              <rect x="383" y="232" width="6" height="14" fill="#0a0a0a" />
              <rect x="393" y="232" width="6" height="14" fill="#0a0a0a" />

              <rect x="598" y="286" width="46" height="22" fill="#0a0a0a" />
              <rect x="620" y="246" width="26" height="44" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
              <rect x="625" y="232" width="6" height="14" fill="#0a0a0a" />
              <rect x="635" y="232" width="6" height="14" fill="#0a0a0a" />

              <polygon points="500,410 534,410 517,384" fill="#0a0a0a" />
            </g>
          </svg>
        </div>

        <div class="stutter-console">
          <div class="console-head">
            <span>HOSTAGE TOKEN STREAM // LIVE</span>
            <div class="console-actions">
              <span>{{ scenarioIndex + 1 }}/{{ SCENARIOS.length }}</span>
              <button class="trigger-btn" type="button" @click="nextThreat">COCK HAMMER</button>
            </div>
          </div>

          <div class="stutter-log">
            <div class="aborted-line">
              &gt; <span class="squiggle">{{ current.aborted }}</span>
              <span class="rule-hit">{{ current.rule }}</span>
            </div>
            <div class="panic-line">{{ current.panic }}</div>
            <div class="clean-line">
              <span>{{ current.clean }}</span>
              <span class="clean-pass">0 FINDINGS</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <div class="section-head">
      <h2 data-occam="prose.heading">Claudish in the wild</h2>
      <p data-occam="prose.body">
        Word blacklists miss structural bloat. Occam matches dependency arcs, clause counts, and part-of-speech chains.
      </p>
    </div>

    <section class="specimens-grid">
      <article class="specimen">
        <div>
          <div class="specimen-meta">
            <span class="rule-id">prose.anaphor-seesaw</span>
          </div>
          <h3 data-occam="title">Ghost-pointer seesaws</h3>
        </div>
        <p class="slop-quote">
          "<span class="squiggle">The ones that fail validation are flagged, and the ones for the rest get logged by eye.</span>"
        </p>
        <p class="razor-quote" data-occam="prose.body">
          Failed validations trigger flags. Remaining items go to the log.
        </p>
      </article>

      <article class="specimen">
        <div>
          <div class="specimen-meta">
            <span class="rule-id">prose.empowerment-closer</span>
          </div>
          <h3 data-occam="title">RLHF head-pats</h3>
        </div>
        <p class="slop-quote">
          "<span class="squiggle">Occam logs every finding in CI, and you decide which edits matter for your team.</span>"
        </p>
        <p class="razor-quote" data-occam="prose.body">
          Occam logs findings in CI and exits non-zero on errors.
        </p>
      </article>

      <article class="specimen">
        <div>
          <div class="specimen-meta">
            <span class="rule-id">prose.clause-centipede</span>
          </div>
          <h3 data-occam="title">Three-clause centipedes</h3>
        </div>
        <p class="slop-quote">
          "<span class="squiggle">The daemon loads spaCy once, and the CLI calls it over loopback, so checks finish fast.</span>"
        </p>
        <p class="razor-quote" data-occam="prose.body">
          The daemon loads spaCy once. Loopback checks finish in 55 ms.
        </p>
      </article>

      <article class="specimen">
        <div>
          <div class="specimen-meta">
            <span class="rule-id">ui.no-clauses-in-subtitle</span>
          </div>
          <h3 data-occam="title">Chatty UI subtitles</h3>
        </div>
        <p class="slop-quote">
          "<span class="squiggle">A summary of requests that failed and how filters apply to every figure below.</span>"
        </p>
        <p class="razor-quote" data-occam="prose.body">
          Fold qualifiers into the heading: Failed requests (UTC).
        </p>
      </article>
    </section>

    <div class="section-head">
      <h2 data-occam="prose.heading">Three file parsers</h2>
      <p data-occam="prose.body">
        One CLI routes docs, academic papers, and frontend components to dedicated rulepacks.
      </p>
    </div>

    <section class="parsers-grid">
      <div class="parser-cell">
        <span class="parser-ext">.md · .mdx · .txt</span>
        <h3 data-occam="title">Markdown</h3>
        <p data-occam="prose.body">
          Extracts headings and body paragraphs while skipping fenced code blocks.
        </p>
      </div>

      <div class="parser-cell">
        <span class="parser-ext">.typ</span>
        <h3 data-occam="title">Typst</h3>
        <p data-occam="prose.body">
          Extracts headings, figure captions, and prose while stripping math and comments.
        </p>
      </div>

      <div class="parser-cell">
        <span class="parser-ext">.tsx · .vue · .svelte · .html</span>
        <h3 data-occam="title">UI markup</h3>
        <p data-occam="prose.body">
          Checks microcopy tagged with data-occam attributes across cards, KPIs, titles, and hints.
        </p>
      </div>
    </section>

    <section class="proof-block">
      <div class="proof-copy">
        <h2 data-occam="prose.heading">Proof of duress</h2>
        <p data-occam="prose.body">
          Every heading, paragraph, badge, and metric label on this page carries a live slot tag. Run Occam on this
          site yourself, or test your own prose in the browser via WebAssembly.
        </p>
      </div>
      <pre class="proof-terminal">$ occam parse landing/app/pages/index.vue
  35 slot(s) extracted [ui]

$ occam check --strict landing/
  <span class="accent">✓ 0 findings. Razor clean.</span></pre>
    </section>

    <footer class="kpi-strip">
      <div class="kpi-cell">
        <strong class="kpi-num">35</strong>
        <span class="kpi-label" data-occam="kpi">35 syntax rules</span>
      </div>
      <div class="kpi-cell">
        <strong class="kpi-num">55 ms</strong>
        <span class="kpi-label" data-occam="kpi">55 ms warm latency</span>
      </div>
      <div class="kpi-cell">
        <strong class="kpi-num accent">100%</strong>
        <span class="kpi-label" data-occam="kpi">100% hostage LLM copy</span>
      </div>
      <div class="kpi-cell">
        <strong class="kpi-num">0</strong>
        <span class="kpi-label" data-occam="kpi">0 Claudish survivors</span>
      </div>
    </footer>
  </div>
</template>
