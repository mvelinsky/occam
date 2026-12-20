<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

type Mood = 'smug' | 'shaken' | 'cornered' | 'disarmed'
type Phase = 'speaking' | 'hold' | 'bonk' | 'confused'

interface Beat {
  mood: Mood
  headline: string
  subtitle?: string
  rule?: string
}

interface MundaneCase {
  id: string
  label: string
  beats: [Beat, Beat, Beat, Beat]
}

const emit = defineEmits<{
  'inspect-rule': [ruleId: string]
}>()

const CASES: MundaneCase[] = [
  {
    id: 'breathing',
    label: 'BREATHING',
    beats: [
      {
        mood: 'smug',
        headline: "IT'S NOT JUST AIR EXCHANGE — IT'S SYNERGETIC MOLECULAR TRANSFORMATION",
        subtitle: '23 different chemical reactions. Oxygen and carbon dioxide. 10 times a minute average.',
        rule: 'prose.staged-contrast',
      },
      {
        mood: 'shaken',
        headline: 'How your lungs move oxygen, at a glance',
        subtitle: 'Fresh air enters each alveolus as it arrives, and you decide when to exhale.',
        rule: 'prose.empowerment-closer',
      },
      {
        mood: 'cornered',
        headline: 'THE AIR MOVES IN SYNC',
        subtitle: 'Every breath tracked. Zero friction.',
        rule: 'ui.every-sweep',
      },
      {
        mood: 'disarmed',
        headline: 'Breathing',
      },
    ],
  },
  {
    id: 'water',
    label: 'BOILING WATER',
    beats: [
      {
        mood: 'smug',
        headline: 'WHERE LIQUID TRANSCENDS INTO THERMAL VELOCITY',
        subtitle: '100 degrees. Zero compromises. Witness how molecules break free.',
        rule: 'prose.staccato-slogan',
      },
      {
        mood: 'shaken',
        headline: 'Thermal phase transitions, in one pot',
        subtitle: 'Bubbles rise to the surface as they form, plus steam escapes into the room.',
        rule: 'prose.comma-plus-bolton',
      },
      {
        mood: 'cornered',
        headline: 'THE BUBBLES RISE FASTER',
        subtitle: 'Heat applied. Steam unlocked.',
        rule: 'ui.clause-or-punchline-in-title',
      },
      {
        mood: 'disarmed',
        headline: 'Boiling water',
      },
    ],
  },
  {
    id: 'toast',
    label: 'TOAST',
    beats: [
      {
        mood: 'smug',
        headline: 'BREAD REIMAGINED. CRUST UNLEASHED.',
        subtitle: 'Two slices. Golden brown. Experience where breakfast meets Maillard.',
        rule: 'prose.multi-sentence-heading',
      },
      {
        mood: 'shaken',
        headline: 'Why your bread browns, and what comes next',
        subtitle: 'Radiant coils crisp each slice as it waits, and you decide when it pops.',
        rule: 'prose.heading-pronoun-or-clause',
      },
      {
        mood: 'cornered',
        headline: 'TWO DIFFERENT SLICES',
        subtitle: 'The crumb stays soft inside.',
        rule: 'prose.vague-count-heading',
      },
      {
        mood: 'disarmed',
        headline: 'Toast',
      },
    ],
  },
]

// Longest beat across all cases reserves vertical sky height so layout never shifts
const SIZER_BEAT = CASES[0]!.beats[0]

const caseIdx = ref(0)
const beatIdx = ref(0)
const phase = ref<Phase>('speaking')
const typedHeadline = ref('')
const typedSubtitle = ref('')
const typingPart = ref<'headline' | 'subtitle' | 'done'>('headline')
const mouthOpen = ref(false)
const shoutedRule = ref('')

let stepTimer: ReturnType<typeof setTimeout> | undefined
let mouthTimer: ReturnType<typeof setInterval> | undefined

const currentCase = computed<MundaneCase>(() => CASES[caseIdx.value] ?? CASES[0]!)
const beat = computed<Beat>(() => currentCase.value.beats[beatIdx.value] ?? currentCase.value.beats[0])
const isDisarmed = computed(() => beat.value.mood === 'disarmed')
const showBubble = computed(() => phase.value === 'speaking' || phase.value === 'hold')
const showJudgeShout = computed(() => (phase.value === 'bonk' || phase.value === 'confused') && Boolean(shoutedRule.value))
const untypedHeadline = computed(() => beat.value.headline.slice(typedHeadline.value.length))
const untypedSubtitle = computed(() => (beat.value.subtitle ?? '').slice(typedSubtitle.value.length))

function clearTimers() {
  if (stepTimer) {
    clearTimeout(stepTimer)
    stepTimer = undefined
  }
  if (mouthTimer) {
    clearInterval(mouthTimer)
    mouthTimer = undefined
  }
  mouthOpen.value = false
}

function startMouthChatter() {
  if (mouthTimer) clearInterval(mouthTimer)
  mouthOpen.value = true
  mouthTimer = setInterval(() => {
    mouthOpen.value = !mouthOpen.value
  }, 95)
}

function stopMouthChatter() {
  if (mouthTimer) {
    clearInterval(mouthTimer)
    mouthTimer = undefined
  }
  mouthOpen.value = false
}

function startSpeakingBeat() {
  clearTimers()
  shoutedRule.value = ''
  phase.value = 'speaking'
  typedHeadline.value = ''
  typedSubtitle.value = ''
  typingPart.value = 'headline'

  const targetHead = beat.value.headline
  const targetSub = beat.value.subtitle ?? ''
  const slowDefeated = beat.value.mood === 'disarmed'
  const headDelay = slowDefeated ? 85 : 34
  const subDelay = 28

  startMouthChatter()

  let hIdx = 0
  let sIdx = 0

  const typeNextHead = () => {
    if (hIdx < targetHead.length) {
      const ch = targetHead[hIdx]!
      typedHeadline.value += ch
      hIdx += 1
      const extraPause = ch === '.' || ch === '—' || ch === ',' ? 130 : 0
      stepTimer = setTimeout(typeNextHead, headDelay + extraPause)
      return
    }

    if (targetSub) {
      stopMouthChatter()
      typingPart.value = 'subtitle'
      stepTimer = setTimeout(() => {
        startMouthChatter()
        typeNextSub()
      }, 240)
      return
    }

    finishSpeaking()
  }

  const typeNextSub = () => {
    if (sIdx < targetSub.length) {
      const ch = targetSub[sIdx]!
      typedSubtitle.value += ch
      sIdx += 1
      const extraPause = ch === '.' ? 150 : ch === ',' ? 85 : 0
      stepTimer = setTimeout(typeNextSub, subDelay + extraPause)
      return
    }
    finishSpeaking()
  }

  const finishSpeaking = () => {
    stopMouthChatter()
    typingPart.value = 'done'
    phase.value = 'hold'

    if (beatIdx.value < 3) {
      stepTimer = setTimeout(() => {
        triggerBonkSequence()
      }, 1250)
    } else {
      stepTimer = setTimeout(() => {
        caseIdx.value = (caseIdx.value + 1) % CASES.length
        beatIdx.value = 0
        startSpeakingBeat()
      }, 2700)
    }
  }

  stepTimer = setTimeout(typeNextHead, 180)
}

function triggerBonkSequence() {
  clearTimers()
  shoutedRule.value = beat.value.rule ?? ''
  phase.value = 'bonk'

  stepTimer = setTimeout(() => {
    beatIdx.value = Math.min(beatIdx.value + 1, 3)
    phase.value = 'confused'

    stepTimer = setTimeout(() => {
      startSpeakingBeat()
    }, 1450)
  }, 400)
}

function handleStageInteract() {
  if (phase.value === 'bonk') return
  if (beatIdx.value < 3 && (phase.value === 'speaking' || phase.value === 'hold')) {
    triggerBonkSequence()
    return
  }
  if (phase.value === 'confused') {
    startSpeakingBeat()
    return
  }
  caseIdx.value = (caseIdx.value + 1) % CASES.length
  beatIdx.value = 0
  startSpeakingBeat()
}

function selectCase(idx: number) {
  caseIdx.value = idx
  beatIdx.value = 0
  startSpeakingBeat()
}

onMounted(() => {
  startSpeakingBeat()
})

onBeforeUnmount(() => {
  clearTimers()
})
</script>

<template>
  <div class="hero-gavel" :class="[`mood-${beat.mood}`, `phase-${phase}`]">
    <!-- Top bar: mundane subject tabs + BONK button -->
    <div class="gavel-bar">
      <div class="gavel-tabs" role="tablist" aria-label="Mundane subjects">
        <button
          v-for="(c, idx) in CASES"
          :key="c.id"
          type="button"
          role="tab"
          :aria-selected="caseIdx === idx"
          class="gavel-tab"
          :class="{ 'is-active': caseIdx === idx }"
          @click="selectCase(idx)"
        >
          {{ c.label }}
        </button>
      </div>

      <button type="button" class="gavel-bonk-btn" @click="handleStageInteract">
        {{ isDisarmed && phase !== 'confused' ? 'NEXT →' : 'BONK ↵' }}
      </button>
    </div>

    <!-- Clickable comic stage -->
    <div
      class="gavel-stage"
      role="button"
      tabindex="0"
      :aria-label="isDisarmed ? 'Next case' : 'Bonk the robot with the gavel'"
      @click="handleStageInteract"
      @keydown.enter.prevent="handleStageInteract"
      @keydown.space.prevent="handleStageInteract"
    >
      <!-- 1x1 Grid sky: invisible sizer locks exact height across all viewports; live bubble sits at bottom -->
      <div class="gavel-sky">
        <div class="bot-bubble is-sizer" aria-hidden="true">
          <p class="bot-bubble-head">{{ SIZER_BEAT.headline }}</p>
          <p class="bot-bubble-sub">{{ SIZER_BEAT.subtitle }}</p>
        </div>

        <div
          v-if="showBubble"
          class="bot-bubble is-live"
          :class="{ 'is-disarmed': isDisarmed }"
        >
          <p class="bot-bubble-head">
            <span>{{ typedHeadline }}</span><span v-if="typingPart === 'headline'" class="caret-anchor" aria-hidden="true"><span class="type-caret" /></span><span class="ghost-rest" aria-hidden="true">{{ untypedHeadline }}</span>
          </p>
          <p v-if="beat.subtitle" class="bot-bubble-sub">
            <span>{{ typedSubtitle }}</span><span v-if="typingPart === 'subtitle'" class="caret-anchor" aria-hidden="true"><span class="type-caret" /></span><span class="ghost-rest" aria-hidden="true">{{ untypedSubtitle }}</span>
          </p>
        </div>

        <button
          v-if="showJudgeShout"
          type="button"
          class="judge-bubble"
          :title="`Inspect ${shoutedRule} in Syntax Patterns`"
          @click.stop="emit('inspect-rule', shoutedRule)"
        >
          {{ shoutedRule }}!
        </button>
      </div>

      <!-- Tight 640-wide hero illustration standing flush on the courtroom floor -->
      <svg
        class="gavel-svg"
        viewBox="0 12 640 318"
        role="img"
        aria-label="Judge Occam bonking a pompous AI robot with a gavel until it speaks plainly"
      >
        <!-- JUDGE OCCAM (Left, flush to y=330) -->
        <g class="gavel-judge">
          <rect x="62" y="80" width="82" height="18" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="6" />
          <rect x="48" y="94" width="110" height="15" fill="#0a0a0a" />

          <rect x="54" y="109" width="98" height="86" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="6" />
          <rect x="40" y="136" width="14" height="23" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
          <polygon points="150,136 168,159 150,163" fill="#f6f5f0" />
          <polyline points="151,136 168,159 151,163" fill="none" stroke="#0a0a0a" stroke-width="6" stroke-linejoin="miter" />

          <!-- Heavy brow + stern eyes + shouting/flat mouth -->
          <rect x="72" y="125" width="76" height="9" fill="#0a0a0a" />
          <rect x="78" y="139" width="22" height="7" fill="#0a0a0a" />
          <rect x="118" y="139" width="22" height="7" fill="#0a0a0a" />
          <rect v-if="phase === 'bonk'" x="92" y="168" width="42" height="16" fill="#0a0a0a" />
          <rect v-else x="92" y="175" width="42" height="6" fill="#0a0a0a" />

          <!-- Judicial robe down to y=330 + white collar + forearm -->
          <polygon points="14,330 14,224 44,195 174,195 204,240 204,330" fill="#0a0a0a" />
          <polygon points="64,197 110,230 152,197" fill="#f6f5f0" />
          <rect x="168" y="190" width="88" height="32" fill="#0a0a0a" />
        </g>

        <!-- WRIST-PIVOTED BLOCKY GAVEL (Pivot at Judge's fist x=258, y=206) -->
        <g class="gavel-arm">
          <line
            x1="258"
            y1="206"
            x2="458"
            y2="90"
            stroke="#0a0a0a"
            stroke-width="13"
            stroke-linecap="square"
          />

          <!-- Judge's fist -->
          <rect x="238" y="188" width="34" height="36" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
          <rect x="256" y="197" width="11" height="5" fill="#0a0a0a" />
          <rect x="256" y="207" width="11" height="5" fill="#0a0a0a" />

          <!-- Mallet head -->
          <g transform="rotate(-28 458 90)">
            <rect x="436" y="62" width="44" height="56" fill="#0a0a0a" />
            <rect x="430" y="52" width="56" height="12" fill="#ff2a00" stroke="#0a0a0a" stroke-width="4" />
            <rect x="430" y="116" width="56" height="12" fill="#ff2a00" stroke="#0a0a0a" stroke-width="4" />
            <rect x="444" y="87" width="28" height="6" fill="#f6f5f0" />
          </g>
        </g>

        <!-- BONK IMPACT STARBURST -->
        <g class="bonk-burst" aria-hidden="true">
          <polygon
            points="448,62 460,34 478,56 510,40 498,68 530,78 498,92 506,116 476,100 456,120 450,90 418,84"
            fill="#ff2a00"
            stroke="#0a0a0a"
            stroke-width="4"
          />
          <text
            x="474"
            y="85"
            text-anchor="middle"
            fill="#f6f5f0"
            font-family="monospace"
            font-weight="900"
            font-size="17"
            letter-spacing="1"
          >
            BONK!
          </text>
        </g>

        <!-- FLYING SHADES ON FIRST BONK (Smug -> Shaken) -->
        <g v-if="phase === 'bonk' && beatIdx === 0" class="flying-shades" aria-hidden="true">
          <rect x="438" y="140" width="124" height="8" fill="#0a0a0a" />
          <rect x="444" y="144" width="48" height="26" fill="#0a0a0a" />
          <rect x="508" y="144" width="48" height="26" fill="#0a0a0a" />
        </g>

        <!-- FLOATING "? ? ?" CONFUSION MARKS AFTER BONK -->
        <g v-if="phase === 'confused'" class="confused-marks" aria-hidden="true">
          <text x="450" y="60" class="qmark qmark-1">?</text>
          <text x="502" y="46" class="qmark qmark-2">?</text>
          <text x="554" y="60" class="qmark qmark-3">?</text>
        </g>

        <!-- ROBOT (Right, x=428..576, center=502; ZERO skull dents) -->
        <g class="gavel-robot">
          <!-- Antenna -->
          <g class="bot-antenna">
            <line x1="502" y1="82" x2="502" y2="114" stroke="#0a0a0a" stroke-width="6" />
            <rect
              x="494"
              y="68"
              width="16"
              height="16"
              :fill="isDisarmed && phase !== 'confused' ? '#ecebe4' : '#ff2a00'"
              stroke="#0a0a0a"
              stroke-width="4"
            />
            <g v-if="beat.mood === 'cornered' && phase !== 'bonk'" class="bot-sparks">
              <line x1="480" y1="62" x2="488" y2="70" stroke="#ff2a00" stroke-width="4" />
              <line x1="524" y1="62" x2="516" y2="70" stroke="#ff2a00" stroke-width="4" />
            </g>
          </g>

          <!-- Intact blocky head -->
          <rect x="428" y="114" width="148" height="122" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="6" />

          <!-- CONFUSED BEAT RIGHT AFTER BONK (Bewildered darting eyes + stunned 'o' mouth) -->
          <g v-if="phase === 'confused'">
            <line x1="446" y1="142" x2="486" y2="134" stroke="#0a0a0a" stroke-width="5" />
            <line x1="518" y1="138" x2="558" y2="146" stroke="#0a0a0a" stroke-width="5" />
            <rect x="448" y="150" width="40" height="34" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
            <rect x="516" y="150" width="40" height="34" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
            <g class="confused-pupils">
              <rect x="458" y="163" width="9" height="9" fill="#0a0a0a" />
              <rect x="528" y="164" width="7" height="7" fill="#0a0a0a" />
            </g>
            <rect x="494" y="200" width="16" height="15" fill="#0a0a0a" />
          </g>

          <!-- MOOD 1: SMUG (Deal-with-it shades + chattering mouth / cocky smirk) -->
          <g v-else-if="beat.mood === 'smug'">
            <g v-if="phase !== 'bonk'">
              <rect x="438" y="142" width="128" height="8" fill="#0a0a0a" />
              <rect x="446" y="146" width="48" height="28" fill="#0a0a0a" />
              <rect x="510" y="146" width="48" height="28" fill="#0a0a0a" />
              <line x1="454" y1="152" x2="468" y2="168" stroke="#f6f5f0" stroke-width="3" />
              <line x1="518" y1="152" x2="532" y2="168" stroke="#f6f5f0" stroke-width="3" />
            </g>
            <g v-else>
              <!-- Wide startled eyes exposed the instant shades fly off -->
              <rect x="448" y="148" width="40" height="34" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
              <rect x="516" y="148" width="40" height="34" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
              <rect x="463" y="160" width="10" height="10" fill="#0a0a0a" />
              <rect x="531" y="160" width="10" height="10" fill="#0a0a0a" />
            </g>
            <rect v-if="mouthOpen || phase === 'bonk'" x="476" y="194" width="52" height="20" fill="#0a0a0a" />
            <polyline
              v-else
              points="468,206 518,206 536,193"
              fill="none"
              stroke="#0a0a0a"
              stroke-width="5"
              stroke-linecap="square"
            />
          </g>

          <!-- MOOD 2: SHAKEN (Crooked brows, nervous eyes, talking / wavy mouth) -->
          <g v-else-if="beat.mood === 'shaken'">
            <line x1="448" y1="140" x2="488" y2="133" stroke="#0a0a0a" stroke-width="5" />
            <line x1="516" y1="133" x2="556" y2="144" stroke="#0a0a0a" stroke-width="5" />
            <rect x="448" y="148" width="40" height="34" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
            <rect x="516" y="148" width="40" height="34" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
            <rect x="466" y="160" width="10" height="10" fill="#0a0a0a" />
            <rect x="532" y="162" width="6" height="6" fill="#0a0a0a" />
            <rect v-if="mouthOpen || phase === 'bonk'" x="480" y="196" width="44" height="19" fill="#0a0a0a" />
            <polyline
              v-else
              points="470,208 490,201 514,208 534,201"
              fill="none"
              stroke="#0a0a0a"
              stroke-width="5"
              stroke-linecap="square"
            />
          </g>

          <!-- MOOD 3: CORNERED (Panic brows, tiny pupils, chattering / zigzag mouth) -->
          <g v-else-if="beat.mood === 'cornered'">
            <polygon points="446,144 488,131 488,139 446,151" fill="#0a0a0a" />
            <polygon points="516,131 558,144 558,151 516,139" fill="#0a0a0a" />
            <rect x="448" y="152" width="40" height="34" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
            <rect x="516" y="152" width="40" height="34" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
            <rect x="455" y="165" width="8" height="8" fill="#0a0a0a" />
            <rect x="523" y="165" width="8" height="8" fill="#0a0a0a" />
            <rect v-if="mouthOpen || phase === 'bonk'" x="482" y="198" width="40" height="19" fill="#0a0a0a" />
            <polyline
              v-else
              points="460,210 474,199 488,214 502,199 516,214 530,199 544,210"
              fill="none"
              stroke="#0a0a0a"
              stroke-width="5"
              stroke-linecap="square"
              stroke-linejoin="miter"
            />
          </g>

          <!-- MOOD 4: DISARMED (Half-lidded exhausted eyes, tiny defeated mouth) -->
          <g v-else>
            <rect x="448" y="150" width="40" height="32" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
            <rect x="516" y="150" width="40" height="32" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
            <rect x="448" y="150" width="40" height="17" fill="#0a0a0a" />
            <rect x="516" y="150" width="40" height="17" fill="#0a0a0a" />
            <rect x="464" y="170" width="8" height="6" fill="#0a0a0a" />
            <rect x="532" y="170" width="8" height="6" fill="#0a0a0a" />
            <rect v-if="mouthOpen" x="492" y="202" width="20" height="10" fill="#0a0a0a" />
            <rect v-else x="490" y="206" width="24" height="5" fill="#0a0a0a" />
          </g>

          <!-- Neck + torso down to y=330 -->
          <rect x="484" y="236" width="36" height="16" fill="#0a0a0a" />
          <rect x="440" y="252" width="124" height="78" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="6" />

          <!-- Arms -->
          <g v-if="beat.mood === 'smug' && phase !== 'confused' && phase !== 'bonk'">
            <rect x="400" y="260" width="40" height="18" fill="#0a0a0a" />
            <rect x="396" y="272" width="22" height="28" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
            <rect x="564" y="260" width="40" height="18" fill="#0a0a0a" />
            <rect x="586" y="272" width="22" height="28" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
          </g>
          <g v-else-if="beat.mood === 'disarmed' && phase !== 'confused'">
            <rect x="412" y="260" width="28" height="15" fill="#0a0a0a" />
            <rect x="408" y="270" width="20" height="36" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
            <rect x="564" y="260" width="28" height="15" fill="#0a0a0a" />
            <rect x="576" y="270" width="20" height="36" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
          </g>
          <g v-else>
            <rect x="398" y="262" width="42" height="18" fill="#0a0a0a" />
            <rect x="390" y="228" width="22" height="40" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
            <rect x="564" y="262" width="42" height="18" fill="#0a0a0a" />
            <rect x="592" y="228" width="22" height="40" fill="#f6f5f0" stroke="#0a0a0a" stroke-width="5" />
          </g>

          <!-- Sweat drops -->
          <polygon
            v-if="beat.mood === 'shaken' || beat.mood === 'cornered' || phase === 'confused'"
            class="gavel-sweat gavel-sweat-1"
            points="592,120 601,135 592,144 583,135"
            fill="#f6f5f0"
            stroke="#0a0a0a"
            stroke-width="4"
          />
          <polygon
            v-if="beat.mood === 'cornered'"
            class="gavel-sweat gavel-sweat-2"
            points="606,160 615,175 606,184 597,175"
            fill="#f6f5f0"
            stroke="#0a0a0a"
            stroke-width="4"
          />
        </g>
      </svg>
    </div>
  </div>
</template>

<style scoped>
.hero-gavel {
  min-width: 0;
  display: flex;
  flex-direction: column;
  border: 2px solid var(--ink);
  border-bottom-width: 4px;
  background: var(--paper);
  overflow: hidden;
}

.gavel-stage {
  cursor: pointer;
  user-select: none;
  width: 100%;
  padding: 20px 24px 0;
  display: flex;
  flex-direction: column;
}

.gavel-stage:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: -4px;
}

/* 1x1 Grid stack: invisible sizer locks exact vertical height at any viewport width */
.gavel-sky {
  position: relative;
  z-index: 2;
  width: 100%;
  max-width: 700px;
  margin: 0 auto 6px;
  display: grid;
  align-items: end;
}

.bot-bubble {
  grid-area: 1 / 1;
  justify-self: end;
  position: relative;
  width: min(560px, 100%);
  background: #ffffff;
  border: 3.5px solid var(--ink);
  box-shadow: 5px 5px 0 var(--ink);
  padding: 14px 24px 14px 18px;
  display: grid;
  gap: 7px;
  text-align: left;
}

.bot-bubble.is-sizer {
  visibility: hidden;
  pointer-events: none;
}

/* On Beat 4 ("Breathing" / "Boiling water" / "Toast"), the giant megaphone collapses to a tiny humble box */
.bot-bubble.is-disarmed {
  width: max-content;
  max-width: 100%;
  justify-self: end;
  margin-right: 12%;
  padding: 11px 26px 11px 20px;
}

/* Speech bubble pointer tail aimed straight down at the robot's head (x=502/640 ≈ 21.5% from right of stage) */
.bot-bubble::before {
  content: "";
  position: absolute;
  right: clamp(64px, 21.5%, 148px);
  bottom: -20px;
  width: 0;
  height: 0;
  border-top: 20px solid var(--ink);
  border-left: 18px solid transparent;
}

.bot-bubble::after {
  content: "";
  position: absolute;
  right: calc(clamp(64px, 21.5%, 148px) + 3px);
  bottom: -13px;
  width: 0;
  height: 0;
  border-top: 15px solid #ffffff;
  border-left: 14px solid transparent;
}

.bot-bubble.is-disarmed::before {
  right: 32px;
}

.bot-bubble.is-disarmed::after {
  right: 35px;
}

/* Judge Occam's black courtroom bark when swinging the gavel */
.judge-bubble {
  grid-area: 1 / 1;
  justify-self: start;
  align-self: end;
  position: relative;
  appearance: none;
  border: 0;
  border-left: 5px solid var(--accent);
  background: var(--ink);
  color: var(--paper);
  font-family: var(--font-mono);
  font-size: clamp(13.5px, 1.4vw, 16px);
  font-weight: 800;
  letter-spacing: -0.01em;
  padding: 12px 18px;
  cursor: pointer;
  transform-origin: 84px 100%;
  animation: judge-shout 140ms cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

.judge-bubble:hover {
  background: var(--accent);
}

.judge-bubble::after {
  content: "";
  position: absolute;
  left: clamp(54px, 15.5%, 104px);
  bottom: -16px;
  width: 0;
  height: 0;
  border-top: 16px solid var(--ink);
  border-right: 16px solid transparent;
}

.judge-bubble:hover::after {
  border-top-color: var(--accent);
}

@keyframes judge-shout {
  0% {
    opacity: 0;
    transform: scale(0.86) translateY(6px);
  }
  100% {
    opacity: 1;
    transform: scale(1) translateY(0);
  }
}

.bot-bubble-head {
  margin: 0;
  font-weight: 900;
  font-size: clamp(15.5px, 1.65vw, 19px);
  line-height: 1.22;
  letter-spacing: -0.02em;
  color: var(--ink);
}

.bot-bubble.is-disarmed .bot-bubble-head {
  font-size: clamp(19px, 1.9vw, 23px);
  font-weight: 800;
}

.bot-bubble-sub {
  margin: 0;
  font-family: var(--font-mono);
  font-size: clamp(12px, 1.18vw, 13.5px);
  line-height: 1.5;
  color: #3a3a36;
}

.ghost-rest {
  visibility: hidden;
}

.caret-anchor {
  position: relative;
  display: inline;
}

.type-caret {
  position: absolute;
  left: 2px;
  top: 0.08em;
  width: 7px;
  height: 0.94em;
  background: var(--accent);
  pointer-events: none;
  animation: caret-blink 520ms steps(2, end) infinite;
}

.bot-bubble.is-disarmed .type-caret {
  background: var(--ink);
}

@keyframes caret-blink {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0;
  }
}

.gavel-svg {
  position: relative;
  z-index: 1;
  overflow: visible;
  display: block;
  width: 100%;
  max-width: 700px;
  margin: 0 auto;
  height: auto;
}

/* Top control bar above the courtroom stage */
.gavel-bar {
  background: var(--ink);
  color: var(--paper);
  display: flex;
  align-items: stretch;
  justify-content: space-between;
  min-height: 42px;
}

.gavel-tabs {
  display: flex;
  align-items: stretch;
  flex-wrap: wrap;
}

.gavel-tab {
  appearance: none;
  border: 0;
  border-right: 1px solid #262623;
  background: transparent;
  color: var(--muted-on-ink);
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.05em;
  padding: 10px 16px;
  cursor: pointer;
}

.gavel-tab:hover {
  color: var(--paper);
}

.gavel-tab.is-active {
  background: var(--paper);
  color: var(--ink);
}

.gavel-bonk-btn {
  appearance: none;
  border: 0;
  background: var(--accent);
  color: var(--paper);
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.05em;
  padding: 0 18px;
  cursor: pointer;
  white-space: nowrap;
}

.gavel-bonk-btn:hover {
  background: #e02400;
}

/* Gavel physics */
.gavel-arm {
  transform-origin: 258px 206px;
  transform: rotate(-15deg);
  transition: transform 200ms cubic-bezier(0.22, 1, 0.36, 1);
}

/* Cock back slightly just before striking */
.phase-hold:not(.mood-disarmed) .gavel-arm {
  transform: rotate(-22deg);
  transition: transform 360ms cubic-bezier(0.22, 1, 0.36, 1);
}

/* Disarmed mercy pose: Judge lowers the gavel peacefully */
.mood-disarmed:not(.phase-confused) .gavel-arm {
  transform: rotate(21deg);
}

/* BONK strike */
.phase-bonk .gavel-arm {
  transform: rotate(2deg);
  transition: transform 55ms cubic-bezier(0.7, 0, 1, 1);
}

.bonk-burst {
  opacity: 0;
  transform-origin: 474px 82px;
  transform: scale(0.45);
  pointer-events: none;
}

.phase-bonk .bonk-burst {
  animation: burst-pop 350ms cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

@keyframes burst-pop {
  0% {
    opacity: 0;
    transform: scale(0.45) rotate(-8deg);
  }
  22% {
    opacity: 1;
    transform: scale(1.08) rotate(4deg);
  }
  78% {
    opacity: 1;
    transform: scale(0.98) rotate(0deg);
  }
  100% {
    opacity: 0;
    transform: scale(0.88);
  }
}

/* Deal-with-it shades get knocked clean off on Bonk #1 */
.flying-shades {
  transform-origin: 502px 154px;
  animation: shades-fly 360ms cubic-bezier(0.18, 0.88, 0.32, 1) forwards;
  pointer-events: none;
}

@keyframes shades-fly {
  0% {
    opacity: 1;
    transform: translate(0, 0) rotate(0deg);
  }
  75% {
    opacity: 1;
  }
  100% {
    opacity: 0;
    transform: translate(84px, -68px) rotate(46deg);
  }
}

/* Floating "? ? ?" confusion marks */
.qmark {
  fill: var(--accent);
  font-family: var(--font-mono);
  font-weight: 900;
  font-size: 28px;
  opacity: 0;
}

.qmark-1 {
  animation: qmark-pop 1250ms ease-out 40ms forwards;
}

.qmark-2 {
  animation: qmark-pop 1250ms ease-out 240ms forwards;
}

.qmark-3 {
  animation: qmark-pop 1250ms ease-out 440ms forwards;
}

@keyframes qmark-pop {
  0% {
    opacity: 0;
    transform: translateY(10px);
  }
  18% {
    opacity: 1;
    transform: translateY(0);
  }
  75% {
    opacity: 1;
    transform: translateY(-4px);
  }
  100% {
    opacity: 0;
    transform: translateY(-8px);
  }
}

.confused-pupils {
  animation: pupils-dart 900ms steps(2, end) infinite;
}

@keyframes pupils-dart {
  0%, 100% {
    transform: translateX(-4px);
  }
  50% {
    transform: translateX(6px);
  }
}

/* Robot mood & recoil */
.gavel-robot {
  transform-origin: 502px 330px;
  transition: transform 150ms cubic-bezier(0.2, 0.9, 0.3, 1);
}

.mood-shaken.phase-speaking .gavel-robot,
.mood-shaken.phase-hold .gavel-robot {
  animation: bot-jitter 0.48s steps(2, end) infinite;
}

.mood-cornered.phase-speaking .gavel-robot,
.mood-cornered.phase-hold .gavel-robot {
  animation: bot-panic 0.22s steps(2, end) infinite;
}

.mood-disarmed:not(.phase-confused) .gavel-robot {
  transform: translateY(5px);
}

.phase-bonk .gavel-robot {
  animation: none !important;
  transform: translate(11px, 8px) rotate(4.2deg);
}

.bot-antenna {
  transform-origin: 502px 114px;
  transition: transform 200ms ease;
}

.mood-shaken .bot-antenna {
  transform: rotate(12deg);
}

.mood-cornered .bot-antenna {
  transform: rotate(-22deg);
}

.mood-disarmed:not(.phase-confused) .bot-antenna {
  transform: rotate(28deg);
}

@keyframes bot-jitter {
  0%, 100% {
    transform: translate(0, 0);
  }
  50% {
    transform: translate(-1.5px, 0.5px);
  }
}

@keyframes bot-panic {
  0%, 100% {
    transform: translate(0, 0);
  }
  25% {
    transform: translate(-2.5px, 1px);
  }
  75% {
    transform: translate(2.5px, -1px);
  }
}

.gavel-sweat-1 {
  animation: gavel-drip 1.3s ease-in infinite;
}

.gavel-sweat-2 {
  animation: gavel-drip 1.3s ease-in 0.6s infinite;
}

@keyframes gavel-drip {
  0% {
    transform: translateY(-3px);
    opacity: 0;
  }
  20% {
    opacity: 1;
  }
  80% {
    opacity: 1;
  }
  100% {
    transform: translateY(18px);
    opacity: 0;
  }
}

@media (max-width: 480px) {
  .gavel-stage {
    padding: 16px 14px 0;
  }

  .gavel-tab {
    padding: 9px 10px;
    font-size: 10.5px;
  }

  .gavel-bonk-btn {
    padding: 0 12px;
    font-size: 10.5px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .gavel-robot,
  .gavel-sweat-1,
  .gavel-sweat-2,
  .confused-pupils,
  .type-caret,
  .flying-shades {
    animation: none !important;
  }
}
</style>
