/** Intent: Show one day as a column of 24 hours with its meetings. */

import { useState } from "react"
import type { Meeting, Room } from "@/api/types"
import { DragPreview } from "@/calendar/drag-preview"
import { HOUR_PIXELS, placeBlocks } from "@/calendar/layout"
import { MeetingBlock } from "@/calendar/meeting-block"
import type { BlockDrag } from "@/calendar/use-block-drag"
import {
  addMinutes,
  dateIn,
  minutesIn,
  minutesOfTime,
  partOnDay,
  timeOfMinutes,
} from "@/time/convert"
import { dayText } from "@/time/text"

const SLOT_MINUTES = 30
const SLOT_PIXELS = HOUR_PIXELS / 2
const SLOTS_PER_DAY = 48
const HOUR_LINES =
  "repeating-linear-gradient(to bottom, var(--hour-line) 0 1px, transparent 1px 28px," +
  " var(--half-line) 28px 29px, transparent 29px 56px)"

export type ColumnProps = {
  meetings: Meeting[]
  rooms: Room[]
  zone: string
  viewerId: number
  now: string
  /** The working hours of the viewer, such as "09:00". */
  workStart: string
  workEnd: string
  openId: number | undefined
  onOpen: (id: number) => void
  onCreate: (date: string, time: string) => void
  drag: BlockDrag
}

/** Give the background: hour lines, and a shade outside the working hours. */
function background(workStart: string, workEnd: string): string {
  const start = (minutesOfTime(workStart) * HOUR_PIXELS) / 60
  const end = (minutesOfTime(workEnd) * HOUR_PIXELS) / 60
  const grey =
    `linear-gradient(to bottom, var(--off-hours) 0 ${start}px, transparent ${start}px ${end}px,` +
    ` var(--off-hours) ${end}px)`
  return `${HOUR_LINES}, ${grey}`
}

/** Give the half hour under the pointer, in minutes since midnight. */
function slotAt(event: React.MouseEvent<HTMLDivElement>): number {
  const offset = event.clientY - event.currentTarget.getBoundingClientRect().top
  const slot = Math.floor(offset / SLOT_PIXELS)
  return Math.min(Math.max(slot, 0), SLOTS_PER_DAY - 1) * SLOT_MINUTES
}

/** The red line at the current time. */
function NowLine({ minutes }: { minutes: number }): React.JSX.Element {
  return (
    <div
      data-testid="now-line"
      aria-hidden="true"
      className="pointer-events-none absolute inset-x-0 z-20 h-0.5 -translate-y-px bg-red-600
        dark:bg-red-500"
      style={{ top: (minutes * HOUR_PIXELS) / 60 }}
    >
      <span
        className="absolute top-1/2 -left-1 size-2.5 -translate-y-1/2 rounded-full
          bg-inherit"
      />
    </div>
  )
}

/** One day. A press on a free place starts a new meeting at that half hour. */
export function DayColumn(props: ColumnProps & { date: string }): React.JSX.Element {
  const { date, zone, meetings, now } = props
  const [hover, setHover] = useState<number | null>(null)
  const parts = meetings.flatMap((meeting) => {
    const part = partOnDay(meeting.starts_at, meeting.ends_at, date, zone)
    return part ? [{ id: meeting.id, ...part }] : []
  })
  const today = dateIn(now, zone) === date
  const { preview } = props.drag
  const landing = preview && partOnDay(preview.startsAt, preview.endsAt, date, zone)

  return (
    <div
      role="group"
      aria-label={dayText(date)}
      data-date={date}
      className="relative min-w-0 cursor-pointer border-l"
      style={{ backgroundImage: background(props.workStart, props.workEnd) }}
      // Why: only a press on the column itself counts, not one on a meeting.
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          props.onCreate(date, timeOfMinutes(slotAt(event)))
        }
      }}
      onPointerMove={(event) =>
        setHover(event.target === event.currentTarget ? slotAt(event) : null)
      }
      onPointerLeave={() => setHover(null)}
    >
      {hover !== null && !preview && (
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-x-0.5 rounded-[7px] border border-dashed
            border-input bg-muted/70 px-[7px] py-1 text-xs text-muted-foreground tabular-nums"
          style={{ top: (hover * HOUR_PIXELS) / 60, height: HOUR_PIXELS }}
        >
          {timeOfMinutes(hover)}
        </div>
      )}
      {placeBlocks(parts).map((place) => {
        const meeting = meetings.find((one) => one.id === place.id)
        if (!meeting) return null
        return (
          <MeetingBlock
            key={meeting.id}
            meeting={meeting}
            place={place}
            rooms={props.rooms}
            zone={zone}
            viewerId={props.viewerId}
            selected={meeting.id === props.openId}
            onOpen={props.onOpen}
            drag={props.drag}
            // Why: an end at midnight belongs to the day before.
            last={dateIn(addMinutes(meeting.ends_at, -1), zone) === date}
          />
        )
      })}
      {preview && landing && (
        <DragPreview preview={preview} part={landing} rooms={props.rooms} zone={zone} />
      )}
      {today && <NowLine minutes={minutesIn(now, zone)} />}
    </div>
  )
}
