/** Intent: Show the days of one week side by side on a time grid. */

import { useEffect, useRef } from "react"
import type { Meeting } from "@/api/types"
import { DayColumn } from "@/calendar/day-column"
import type { ColumnProps } from "@/calendar/day-column"
import { DayHead } from "@/calendar/day-head"
import type { Times } from "@/calendar/drag-math"
import { HOUR_PIXELS } from "@/calendar/layout"
import { useBlockDrag } from "@/calendar/use-block-drag"
import { dateIn, timeOfMinutes } from "@/time/convert"

/** The calendar opens at this hour of the day. */
const FIRST_HOUR_SHOWN = 8.5
const HOURS = Array.from({ length: 24 }, (_, hour) => hour)

type Props = Omit<ColumnProps, "drag"> & {
  /** The meetings with a change on its way. */
  pending: number[]
  onChange: (meeting: Meeting, times: Times) => void
  dates: string[]
  /** On a phone, the day buttons take the place of the day names. */
  picker?: React.ReactNode
  loading: boolean
  /** Adds room to scroll the last hours above the sheet. */
  sheet: boolean
}

/** The hour labels at the left, each centred on its line. */
function Hours(): React.JSX.Element {
  return (
    <div aria-hidden="true" className="relative text-xs text-muted-foreground tabular-nums">
      {HOURS.slice(1).map((hour) => (
        <span
          key={hour}
          className="absolute inset-x-0 -translate-y-1/2 text-center"
          style={{ top: hour * HOUR_PIXELS }}
        >
          {timeOfMinutes(hour * 60)}
        </span>
      ))}
    </div>
  )
}

/** The week grid. It scrolls inside its frame, and the day names stay at the top. */
export function Calendar(props: Props): React.JSX.Element {
  const { dates, picker, loading, sheet, pending, onChange, ...column } = props
  const scroller = useRef<HTMLDivElement>(null)
  const today = dateIn(column.now, column.zone)
  const columns = { gridTemplateColumns: `56px repeat(${dates.length}, minmax(0, 1fr))` }

  const { meetings, zone } = column
  const drag = useBlockDrag({ scroller, meetings, zone, dates, pending, onChange })

  useEffect(() => {
    if (scroller.current) scroller.current.scrollTop = FIRST_HOUR_SHOWN * HOUR_PIXELS
  }, [])

  return (
    <section
      aria-label="Calendar"
      className={`relative flex min-h-0 min-w-0 flex-col select-none
        ${drag.preview ? "cursor-grabbing **:cursor-grabbing" : ""}`}
    >
      <p id="block-keys" className="sr-only">
        Alt with the arrow keys moves the meeting. Alt, Shift, and up or down changes its length.
      </p>
      {loading && (
        <p
          className="absolute right-3 bottom-3 z-30 rounded-full border bg-background px-3 py-1
          text-xs text-muted-foreground shadow-sm"
        >
          Loading meetings…
        </p>
      )}
      <div ref={scroller} className={`min-h-0 flex-1 overflow-y-auto ${sheet ? "pb-[60dvh]" : ""}`}>
        <div className="sticky top-0 z-30 border-b bg-background">
          {picker || (
            <div className="grid" style={columns}>
              <div />
              {dates.map((date) => (
                <DayHead key={date} date={date} today={today} />
              ))}
            </div>
          )}
        </div>
        <div className="isolate grid" style={{ ...columns, height: 24 * HOUR_PIXELS }}>
          <Hours />
          {dates.map((date) => (
            <DayColumn key={date} date={date} drag={drag} {...column} />
          ))}
        </div>
      </div>
    </section>
  )
}
