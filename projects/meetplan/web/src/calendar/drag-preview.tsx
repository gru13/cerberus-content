/** Intent: Show where a dragged meeting would go. */

import type { Room } from "@/api/types"
import type { Preview } from "@/calendar/drag-gesture"
import { HOUR_PIXELS, MINUTES_MIN } from "@/calendar/layout"
import { roomClass } from "@/team/room-style"
import { timeRangeText } from "@/time/text"

type Props = {
  preview: Preview
  /** The part of the new times inside the day of this column. */
  part: { start: number; end: number }
  rooms: Room[]
  zone: string
}

/** A block over the full width of the column, with the new times. */
export function DragPreview({ preview, part, rooms, zone }: Props): React.JSX.Element {
  const minutes = Math.max(part.end - part.start, MINUTES_MIN)
  return (
    <div
      data-testid="drag-preview"
      aria-hidden="true"
      className={`${roomClass(rooms, preview.meeting.room_id)} pointer-events-none absolute
        inset-x-0.5 z-20 overflow-hidden rounded-[7px] border border-l-3 border-room
        bg-room-fill px-[7px] text-[12.5px] leading-tight text-room-text shadow-xl`}
      style={{ top: (part.start * HOUR_PIXELS) / 60, height: (minutes * HOUR_PIXELS) / 60 }}
    >
      <p className="truncate font-semibold tabular-nums">
        {timeRangeText(preview.startsAt, preview.endsAt, zone)}
      </p>
      <p className="truncate">{preview.meeting.title}</p>
    </div>
  )
}
