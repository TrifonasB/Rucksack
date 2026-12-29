// Press and hold to repeat (O-43): v-hold="fn" on a − / + button calls fn once on press, then again
// and again while held, faster the longer it is held (10 a second, then 20, then 40), so about
// 40 cm is one hold of two seconds. Stops on release, when the finger leaves the button,
// or when the button becomes disabled (a limit reached). A keyboard press (Enter / Space) is one step.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

const FIRST_DELAY = 350 // ms before repeating starts
const speed = (n) => (n < 6 ? 100 : n < 20 ? 50 : 25) // ms between steps, after n repeats

function stop(el) {
  clearTimeout(el._hold?.timer)
  if (el._hold) el._hold.timer = null
}

function run(el) {
  const h = el._hold
  if (el.disabled) { stop(el); return }
  h.fn()
  h.n += 1
  h.timer = setTimeout(() => run(el), speed(h.n))
}

export const vHold = {
  mounted(el, binding) {
    el._hold = { fn: binding.value, timer: null, n: 0, pressed: false }
    el.style.touchAction = 'none'
    el.style.userSelect = 'none'
    el.style.webkitUserSelect = 'none'
    el.style.webkitTouchCallout = 'none'
    el.addEventListener('contextmenu', (e) => e.preventDefault()) // a long press opens no menu
    el.addEventListener('pointerdown', (e) => {
      if (e.button > 0 || el.disabled) return
      e.preventDefault()
      const h = el._hold
      h.pressed = true
      h.n = 0
      h.fn()
      h.timer = setTimeout(() => run(el), FIRST_DELAY)
    })
    for (const ev of ['pointerup', 'pointerleave', 'pointercancel']) el.addEventListener(ev, () => stop(el))
    // Keyboard and screen readers: a click without a pointer press is one step
    el.addEventListener('click', (e) => {
      if (el._hold.pressed) { el._hold.pressed = false; return }
      if (e.detail === 0) el._hold.fn()
    })
  },
  updated(el, binding) { el._hold.fn = binding.value },
  beforeUnmount(el) { stop(el) },
}
