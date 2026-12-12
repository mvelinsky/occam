import { nextTick, ref, watch, type Ref } from 'vue'
import type { Finding } from '../api'

export interface CardPlacement {
  idx: number
  x: number
  y: number
  below: boolean
}

interface Options {
  root: Ref<HTMLElement | undefined>
  surface: Ref<HTMLElement | undefined>
  findings: () => Finding[]
  keys: () => string[]
  activeKey: () => string | null
  hoveredKey: () => string | null
  onHover: (key: string | null) => void
}

/** Pointer → finding resolution by mark rectangles, so it works even under an overlaid textarea. */
export function useMarkHover(o: Options) {
  const card = ref<CardPlacement | null>(null)
  let frame = 0
  let timer: ReturnType<typeof setTimeout> | undefined

  function hitTest(x: number, y: number) {
    if (!o.surface.value) return null
    let best: { idx: number; rect: DOMRect; len: number } | null = null
    for (const el of o.surface.value.querySelectorAll<HTMLElement>('[data-f]')) {
      for (const rect of el.getClientRects()) {
        if (x < rect.left || x > rect.right || y < rect.top - 3 || y > rect.bottom + 3) continue
        for (const idx of el.dataset.f!.split(' ').map(Number)) {
          const f = o.findings()[idx]
          if (!f) continue
          const len = Math.min(...f.marks.map((m) => m[1] - m[0]))
          if (!best || len < best.len) best = { idx, rect, len }
        }
      }
    }
    return best
  }

  function onMove(e: MouseEvent) {
    cancelAnimationFrame(frame)
    frame = requestAnimationFrame(() => {
      const hit = hitTest(e.clientX, e.clientY)
      const key = hit ? o.keys()[hit.idx] : null
      if (key !== o.hoveredKey()) o.onHover(key)
      clearTimeout(timer)
      if (!hit || !o.root.value || key === o.activeKey()) {
        card.value = null
        return
      }
      const box = o.root.value.getBoundingClientRect()
      const below = hit.rect.top < 140
      const place = {
        idx: hit.idx,
        x: Math.min(Math.max(hit.rect.left - box.left, 0), box.width - 340),
        y: (below ? hit.rect.bottom : hit.rect.top) - box.top,
        below,
      }
      if (card.value?.idx === hit.idx) card.value = place
      else {
        card.value = null
        timer = setTimeout(() => (card.value = place), 350)
      }
    })
  }

  function onLeave() {
    cancelAnimationFrame(frame)
    clearTimeout(timer)
    card.value = null
    o.onHover(null)
  }

  function reveal(key: string) {
    const idx = o.keys().indexOf(key)
    nextTick(() => {
      const el = o.surface.value?.querySelector<HTMLElement>(`[data-f~="${idx}"]`)
      if (!el) return
      const scroller = el.closest('[data-scroller]') as HTMLElement | null
      const r = el.getBoundingClientRect()
      const s = scroller?.getBoundingClientRect() ?? { top: 0, bottom: innerHeight }
      if (r.top < s.top + 60 || r.bottom > s.bottom - 60) el.scrollIntoView({ block: 'center', behavior: 'smooth' })
    })
  }

  watch([o.findings, o.activeKey], () => {
    clearTimeout(timer)
    card.value = null
  })

  return { card, onMove, onLeave, reveal }
}
