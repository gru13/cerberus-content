/** Intent: Tell a drag with a mouse, pen, or finger apart from a click and a scroll. */

const MOVE_PIXELS = 5
const PRESS_MILLISECONDS = 400

export type Gesture = {
  onStart: () => void
  onMove: (x: number, y: number) => void
  onDrop: () => void
  onCancel: () => void
}

export type Down = { pointerId: number; pointerType: string; clientX: number; clientY: number }

/** Stop the click that the browser sends after the pointer of a drag goes up. */
function swallowClick(): void {
  const stop = (event: Event): void => event.stopPropagation()
  window.addEventListener("click", stop, true)
  setTimeout(() => window.removeEventListener("click", stop, true), 0)
}

/**
 * Watch the pointer that went down.
 *
 * Functional: A mouse or pen drags after 5 pixels. A finger drags after 400 ms without
 * movement; before that it scrolls. Escape and a lost pointer cancel.
 * Technical: Listens on the window. Returns a function that cancels and stops listening.
 */
export function watchGesture(down: Down, gesture: Gesture): () => void {
  let active = false
  const touch = down.pointerType === "touch"
  const begin = (): void => {
    active = true
    gesture.onStart()
  }
  const timer = touch ? setTimeout(begin, PRESS_MILLISECONDS) : undefined

  const stop = (): void => {
    clearTimeout(timer)
    active = false
    window.removeEventListener("pointermove", move)
    window.removeEventListener("pointerup", up)
    window.removeEventListener("pointercancel", cancel)
    window.removeEventListener("keydown", key)
  }
  const move = (event: PointerEvent): void => {
    if (event.pointerId !== down.pointerId) return
    const far = Math.hypot(event.clientX - down.clientX, event.clientY - down.clientY)
    if (!active) {
      if (far < MOVE_PIXELS) return
      if (touch) return stop()
      begin()
    }
    gesture.onMove(event.clientX, event.clientY)
  }
  const up = (event: PointerEvent): void => {
    if (event.pointerId !== down.pointerId) return
    if (active) {
      swallowClick()
      gesture.onDrop()
    }
    stop()
  }
  const cancel = (): void => {
    if (active) gesture.onCancel()
    stop()
  }
  const key = (event: KeyboardEvent): void => {
    if (event.key !== "Escape" || !active) return
    event.preventDefault()
    window.addEventListener("pointerup", swallowClick, { once: true })
    cancel()
  }

  window.addEventListener("pointermove", move)
  window.addEventListener("pointerup", up)
  window.addEventListener("pointercancel", cancel)
  window.addEventListener("keydown", key)
  return cancel
}
