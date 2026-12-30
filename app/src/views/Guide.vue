<!-- How to use the app (author, 2026-12-31: "a wizard/walkthrough in the settings ... simple and light and
     interactive"). A few steps, each with one small thing to tap; swipe, arrows or the dots to move.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { DANGER_COLORS } from '../lib/danger.js'
import { lang, t } from '../lib/i18n.js'
import Icon from '../components/Icon.vue'

const router = useRouter()
const L = (el, en) => (lang.value === 'en' ? en : el)

const STEPS = [
  { key: 'map', icon: 'mountain', title: ['Ο χάρτης', 'The map'],
    text: ['Τα βουνά της Ελλάδας με τις αναφορές των χρηστών ως πινέζες. Πατήστε ένα βουνό για να ανοίξει η καρτέλα του.',
      'The mountains of Greece, with users\' reports as pins. Tap a range to open its sheet.'] },
  { key: 'levels', icon: 'alert', title: ['Τα επίπεδα κινδύνου', 'The danger levels'],
    text: ['Συνδεδεμένοι δοκιμαστές βλέπουν στην καρτέλα την εκτίμηση του μοντέλου ανά υψόμετρο, στην κλίμακα 1 έως 5. Πατήστε ένα επίπεδο για να δείτε γιατί.',
      'Signed-in testers see the model\'s estimate per height in the sheet, on the 1 to 5 scale. Tap a level to see why.'] },
  { key: 'range', icon: 'snow', title: ['Τι λέει ένα βουνό', 'What a range tells you'],
    text: ['Από την καρτέλα: ο καιρός στο βουνό, η αναμενόμενη χιονοκάλυψη και το γιατί κάθε επιπέδου.',
      'From the sheet: the mountain weather, the expected snowpack and the why of each level.'] },
  { key: 'report', icon: 'plus', title: ['Στείλτε μια αναφορά', 'Send a report'],
    text: ['Το ➕ ανοίγει μια νέα αναφορά. Λίγα βήματα, και δουλεύει χωρίς σήμα: μένει στα πρόχειρα μέχρι να βρει δίκτυο.',
      'The ➕ starts a new report. A few steps, and it works without signal: it waits in your drafts until there is a network.'] },
  { key: 'safe', icon: 'shield', title: ['Με ασφάλεια', 'Stay safe'],
    text: ['Η πρόγνωση είναι δοκιμαστική και οι αναφορές δεν είναι επαληθευμένες. Δεν αντικαθιστούν το δελτίο ούτε τη δική σας κρίση.',
      'The forecast is under test and the reports are unverified. They replace neither the bulletin nor your own judgement.'] },
]
const i = ref(0)
const step = computed(() => STEPS[i.value])
const last = computed(() => i.value === STEPS.length - 1)
const go = (k) => { i.value = Math.max(0, Math.min(STEPS.length - 1, k)); picked.value = null }

// one small thing to tap on each step
const picked = ref(null)
const DEMO_RANGE = [
  { icon: 'cloud', label: ['Καιρός στο βουνό', 'Mountain weather'],
    what: ['Τι έπεσε, πόσο, με τι άνεμο, τις τελευταίες 10 ημέρες και τις επόμενες.', 'What fell, how much, with what wind: the last 10 days and the next.'] },
  { icon: 'pit', label: ['Αναμενόμενη χιονοκάλυψη', 'Expected snowpack'],
    what: ['Τα στρώματα του χιονιού όπως τα υπολογίζει το μοντέλο, ανά πλαγιά.', 'The snow\'s layers as the model computes them, per slope.'] },
  { icon: 'info', label: ['Γιατί αυτό το επίπεδο', 'Why this level'],
    what: ['Τα προβλήματα, οι πλαγιές και οι κανόνες πίσω από το επίπεδο.', 'The problems, the slopes and the rules behind the level.'] },
]
const DEMO_REPORT = [['Πού', 'Where'], ['Τι είδατε', 'What you saw'], ['Φωτογραφίες', 'Photos'], ['Αποστολή', 'Send']]
const mode = ref('simple')

// swipe and arrow keys
let x0 = null
const touchStart = (e) => { x0 = e.touches[0].clientX }
const touchEnd = (e) => {
  if (x0 == null) return
  const dx = e.changedTouches[0].clientX - x0
  if (Math.abs(dx) > 50) go(i.value + (dx < 0 ? 1 : -1))
  x0 = null
}
const onKey = (e) => { if (e.key === 'ArrowRight') go(i.value + 1); else if (e.key === 'ArrowLeft') go(i.value - 1) }
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <div class="acct guide" @touchstart.passive="touchStart" @touchend="touchEnd">
    <h1 class="page-title">{{ t('guide') }}</h1>

    <Transition name="g-fade" mode="out-in">
      <section :key="step.key" class="acct-card g-card" aria-live="polite">
        <div class="g-icon"><Icon :name="step.icon" size="30" /></div>
        <h2 class="g-title">{{ L(...step.title) }}</h2>
        <p class="g-text">{{ L(...step.text) }}</p>

        <!-- The map: tap the range -->
        <div v-if="step.key === 'map'" class="g-demo">
          <svg viewBox="0 0 240 110" class="g-map" role="img" :aria-label="L('Ένα βουνό στον χάρτη', 'A range on the map')">
            <rect width="240" height="110" rx="10" class="g-ground" />
            <path d="M30 95 L85 30 L110 58 L135 22 L200 95 Z" :class="['g-range', { on: picked === 'range' }]" @click="picked = 'range'" />
            <circle cx="70" cy="70" r="6" class="g-pin" /><circle cx="160" cy="62" r="6" class="g-pin" />
          </svg>
          <p class="g-hint">{{ picked === 'range' ? L('Έτσι ανοίγει η καρτέλα του βουνού, από κάτω.', 'That is how the range\'s sheet opens, from the bottom.') : L('Πατήστε το βουνό.', 'Tap the range.') }}</p>
        </div>

        <!-- The levels: tap one -->
        <div v-else-if="step.key === 'levels'" class="g-demo">
          <div class="g-levels">
            <button v-for="n in 5" :key="n" type="button" :class="['g-level', { on: picked === n }]" :style="{ background: DANGER_COLORS[n] }"
              :aria-pressed="picked === n" @click="picked = n">{{ n }}</button>
          </div>
          <p class="g-hint">{{ picked ? `${picked} · ${t(`dl_${picked}`)}` : L('Πατήστε ένα επίπεδο.', 'Tap a level.') }}</p>
        </div>

        <!-- A range: tap a button -->
        <div v-else-if="step.key === 'range'" class="g-demo g-list">
          <button v-for="(b, k) in DEMO_RANGE" :key="k" type="button" :class="['btn-sm', 'g-btn', { on: picked === k }]" :aria-pressed="picked === k" @click="picked = k">
            <Icon :name="b.icon" size="16" />{{ L(...b.label) }}</button>
          <p class="g-hint">{{ picked != null ? L(...DEMO_RANGE[picked].what) : L('Πατήστε ένα κουμπί.', 'Tap a button.') }}</p>
        </div>

        <!-- A report: the steps, and the two modes -->
        <div v-else-if="step.key === 'report'" class="g-demo">
          <div class="seg-mini g-modes" role="radiogroup" :aria-label="L('Λειτουργία', 'Mode')">
            <button :class="{ on: mode === 'simple' }" role="radio" :aria-checked="mode === 'simple'" @click="mode = 'simple'">{{ t('modeSimple') }}</button>
            <button :class="{ on: mode === 'expert' }" role="radio" :aria-checked="mode === 'expert'" @click="mode = 'expert'">{{ t('modeExpert') }}</button>
          </div>
          <ol class="g-steps">
            <li v-for="(s, k) in DEMO_REPORT" :key="k">{{ L(...s) }}</li>
            <li v-if="mode === 'expert'" class="g-extra">{{ L('Τομή χιονιού και τεστ σταθερότητας', 'Snow pit and stability tests') }}</li>
          </ol>
          <p class="g-hint">{{ mode === 'simple' ? L('Η απλή λειτουργία ζητά τα βασικά.', 'Simple mode asks for the basics.')
            : L('Η επιστημονική προσθέτει πεδία· όσα έχετε γράψει μένουν και στις δύο.', 'Expert mode adds fields; what you have entered stays in both.') }}</p>
        </div>

        <!-- Stay safe -->
        <div v-else class="g-demo">
          <router-link to="/rules" class="btn-sm g-btn"><Icon name="note" size="16" />{{ t('rulesTitle') }}</router-link>
        </div>
      </section>
    </Transition>

    <div class="g-dots" role="tablist" :aria-label="t('guide')">
      <button v-for="(s, k) in STEPS" :key="s.key" type="button" role="tab" :aria-selected="k === i" :aria-label="L(...s.title)"
        :class="{ on: k === i }" @click="go(k)"></button>
    </div>
    <div class="g-nav">
      <button type="button" class="btn-sm" :disabled="i === 0" @click="go(i - 1)">{{ L('Πίσω', 'Back') }}</button>
      <button v-if="!last" type="button" class="btn g-next" @click="go(i + 1)">{{ L('Επόμενο', 'Next') }}</button>
      <button v-else type="button" class="btn g-next" @click="router.push('/')">{{ L('Στον χάρτη', 'Open the map') }}</button>
    </div>
  </div>
</template>

<style scoped>
.guide { display: flex; flex-direction: column; gap: 14px; }
.g-card { display: flex; flex-direction: column; align-items: center; text-align: center; gap: 8px; min-height: 380px; }
.g-icon { width: 60px; height: 60px; border-radius: 16px; background: rgba(255, 204, 51, .15); color: var(--accent); display: flex; align-items: center; justify-content: center; }
.g-title { font-size: var(--fs-lg); margin: 4px 0 0; }
.g-text { margin: 0; color: var(--muted); font-size: var(--fs-sm); max-width: 32em; }
.g-demo { width: 100%; display: flex; flex-direction: column; align-items: center; gap: 10px; margin-top: 8px; }
.g-hint { margin: 0; font-size: var(--fs-sm); min-height: 2.6em; }
.g-map { width: 100%; max-width: 280px; }
.g-ground { fill: #0f2840; }
.g-range { fill: #4a6a88; cursor: pointer; transition: fill .2s; }
.g-range.on { fill: #ffcc33; }
.g-pin { fill: #e8f0f6; stroke: #0f2840; stroke-width: 2; }
.g-levels { display: flex; gap: 8px; }
.g-level { width: 46px; height: 46px; border: 0; border-radius: 10px; color: #111; font-weight: 800; font-size: var(--fs-lg); cursor: pointer; transition: transform .15s; }
.g-level.on { transform: scale(1.15); outline: 3px solid var(--text); }
.g-list { gap: 8px; }
.g-btn { display: inline-flex; align-items: center; gap: 8px; min-height: 44px; width: 100%; max-width: 300px; justify-content: center; text-decoration: none; }
.g-btn.on { border-color: var(--accent); color: var(--accent); }
.g-steps { margin: 0; padding-left: 1.4em; text-align: left; font-size: var(--fs-sm); display: flex; flex-direction: column; gap: 4px; }
.g-extra { color: var(--accent); }
.g-dots { display: flex; justify-content: center; gap: 8px; }
.g-dots button { width: 10px; height: 10px; padding: 0; border: 0; border-radius: 5px; background: var(--line); cursor: pointer; transition: width .2s; }
.g-dots button.on { width: 26px; background: var(--accent); }
.g-nav { display: flex; gap: 10px; }
.g-nav .btn-sm { flex: 1; min-height: 48px; }
.g-next { flex: 2; min-height: 48px; }
.g-fade-enter-active, .g-fade-leave-active { transition: opacity .18s, transform .18s; }
.g-fade-enter-from { opacity: 0; transform: translateX(16px); }
.g-fade-leave-to { opacity: 0; transform: translateX(-16px); }
@media (prefers-reduced-motion: reduce) { .g-fade-enter-active, .g-fade-leave-active, .g-level, .g-range, .g-dots button { transition: none; } }
</style>
