/** Intent: Let the person move and resize blocks, by pointer and by keyboard. */

import { useEffect, useRef, useState } from "react"
import type { Meeting } from "@/api/types"
import { dragGesture } from "@/calendar/drag-gesture"
import type { DragKind, Preview } from "@/calendar/drag-gesture"
import { keyTimes } from "@/calendar/drag-math"
import type { Times } from "@/calendar/drag-math"
import { watchGesture } from "@/calendar/pointer-gesture"

type Options = {
  scroller: React.RefObject<HTMLDivElement | null>
  meetings: Meeting[]
  zone: string
  dates: string[]
  /** The meetings with a change on its way. They stay where they are. */
  pending: number[]
  onChange: (meeting: Meeting, times: Times) => void
}

export type BlockDrag = {
  preview: Preview | null
  pending: number[]
  press: (event: React.PointerEvent, meeting: Meeting, kind: DragKind) => void
  keyDown: (event: React.KeyboardEvent, meeting: Meeting) => void
}

/** Stop the scroll of a finger while a block is dragged. */
function useHeldScroll(scroller: Options["scroller"], dragging: React.RefObject<boolean>): void {
  useEffect(() => {
    const element = scroller.current
    const hold = (event: TouchEvent): void => {
      if (dragging.current) event.preventDefault()
    }
    // Why: it must be there before the finger goes down, or the browser does not wait for it.
    element?.addEventListener("touchmove", hold, { passive: false })
    return () => element?.removeEventListener("touchmove", hold)
  }, [scroller, dragging])
}

/**
 * Keep the focus on a block that a key moved.
 *
 * Functional: In another day column the block is a new element, also when a refusal brings it
 * back. So the focus follows it while its change is on the way.
 */
function useRefocus({ meetings, pending, scroller }: Options): (id: number) => void {
  const wanted = useRef<{ id: number; sent: boolean } | null>(null)
  useEffect(() => {
    const target = wanted.current
    if (!target) return
    // Why: the focus moves only when it is lost, never away from another control.
    if (document.activeElement === document.body) {
      scroller.current?.querySelector<HTMLElement>(`[data-meeting="${target.id}"]`)?.focus()
    }
    if (pending.includes(target.id)) target.sent = true
    else if (target.sent) wanted.current = null
  }, [meetings, pending, scroller])
  return (id) => {
    wanted.current = { id, sent: false }
  }
}

/** Give what the blocks need to be dragged, and the preview of the dragged one. */
export function useBlockDrag(options: Options): BlockDrag {
  const { scroller, zone, dates, pending, onChange } = options
  const [preview, setPreview] = useState<Preview | null>(null)
  const dragging = useRef(false)
  const stop = useRef<() => void>(undefined)
  const follow = useRefocus(options)
  useHeldScroll(scroller, dragging)
  useEffect(() => () => stop.current?.(), [])

  const show = (next: Preview | null): void => {
    dragging.current = next !== null
    setPreview(next)
  }
  return {
    preview,
    pending,
    press: (down, meeting, kind) => {
      const container = scroller.current
      if (down.button !== 0 || !container || pending.includes(meeting.id)) return
      stop.current?.()
      const drag = { container, meeting, kind, down, zone, dates, show, drop: onChange }
      stop.current = watchGesture(down, dragGesture(drag))
    },
    keyDown: (event, meeting) => {
      const times = keyTimes(event, meeting, zone, dates)
      if (times === undefined) return
      // Why: Alt with an arrow would else go back in the browser.
      event.preventDefault()
      if (!times || pending.includes(meeting.id)) return
      follow(meeting.id)
      onChange(meeting, times)
    },
  }
}
