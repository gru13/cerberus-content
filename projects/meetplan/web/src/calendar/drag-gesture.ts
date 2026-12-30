/** Intent: Follow one dragged block: its new times, and the scrolling at the edges. */

import type { Meeting } from "@/api/types"
import { movedTimes, resizedTimes, snap } from "@/calendar/drag-math"
import type { Times } from "@/calendar/drag-math"
import { HOUR_PIXELS } from "@/calendar/layout"
import type { Down, Gesture } from "@/calendar/pointer-gesture"
import { daysBetween } from "@/time/convert"

/** The pointer this close to the top or bottom scrolls the grid. */
const EDGE_PIXELS = 40
/** The day names cover this much of the top. */
const HEAD_PIXELS = 72
const SCROLL_PIXELS = 8

export type DragKind = "move" | "resize"

/** The dragged meeting with the times that it would get. */
export type Preview = Times & { meeting: Meeting }

type Options = {
  container: HTMLElement
  meeting: Meeting
  kind: DragKind
  down: Down
  zone: string
  dates: string[]
  show: (preview: Preview | null) => void
  drop: (meeting: Meeting, times: Times) => void
}

/** Give the day column and the minute of the day under a point. */
function pointAt(container: HTMLElement, x: number, y: number) {
  const columns = [...container.querySelectorAll<HTMLElement>("[data-date]")]
  const column = columns.find((one) => x < one.getBoundingClientRect().right) ?? columns.at(-1)!
  const top = column.getBoundingClientRect().top
  return { date: column.dataset.date!, minutes: ((y - top) * 60) / HOUR_PIXELS }
}

/** Give how far the grid must scroll when the pointer is at this height. */
function edgeStep(container: HTMLElement, y: number): number {
  const { top, bottom, height } = container.getBoundingClientRect()
  if (height === 0) return 0
  if (y < top + HEAD_PIXELS + EDGE_PIXELS) return -SCROLL_PIXELS
  return y > bottom - EDGE_PIXELS ? SCROLL_PIXELS : 0
}

/** Make the steps of one drag, from its start to the drop or the cancel. */
export function dragGesture(options: Options): Gesture {
  const { container, meeting, kind, zone, dates, show } = options
  let point = { x: options.down.clientX, y: options.down.clientY }
  const origin = pointAt(container, point.x, point.y)
  let times: Times | null = null
  let frame = 0

  const update = (): void => {
    const now = pointAt(container, point.x, point.y)
    const minutes = snap(now.minutes - origin.minutes)
    times =
      kind === "move"
        ? movedTimes(meeting, zone, daysBetween(origin.date, now.date), minutes, dates)
        : resizedTimes(meeting, zone, minutes)
    show({ meeting, startsAt: meeting.starts_at, endsAt: meeting.ends_at, ...times })
  }
  const scroll = (): void => {
    const step = edgeStep(container, point.y)
    if (step !== 0) {
      container.scrollTop += step
      update()
    }
    frame = requestAnimationFrame(scroll)
  }
  const end = (): void => {
    cancelAnimationFrame(frame)
    show(null)
  }

  return {
    onStart: () => {
      update()
      frame = requestAnimationFrame(scroll)
    },
    onMove: (x, y) => {
      point = { x, y }
      update()
    },
    onDrop: () => {
      end()
      if (times) options.drop(meeting, times)
    },
    onCancel: end,
  }
}
