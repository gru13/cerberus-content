/** Intent: Show one meeting as a block in a day column. */

import { RepeatIcon } from "lucide-react"
import type { Answer, Meeting, Room } from "@/api/types"
import { SHORTCUTS } from "@/calendar/drag-math"
import { HOUR_PIXELS } from "@/calendar/layout"
import type { Placed } from "@/calendar/layout"
import type { BlockDrag } from "@/calendar/use-block-drag"
import { FOCUS } from "@/lib/focus"
import { roomClass, roomName } from "@/team/room-style"
import { minutesBetween, timeIn } from "@/time/convert"
import { whenText } from "@/time/text"

const ANSWER_WORDS: Record<Answer, string> = {
  waiting: ", waiting for your answer",
  accepted: "",
  declined: ", you declined",
}
/** A meeting of more than this length also shows its time and room. */
const SHORT_MINUTES = 30
/** A block lower than this has no room for the normal padding. */
const LOW_PIXELS = 30
/** A block of this height has room for a title of two lines. */
const TALL_PIXELS = 56

type Props = {
  meeting: Meeting
  place: Placed
  rooms: Room[]
  zone: string
  viewerId: number
  selected: boolean
  onOpen: (id: number) => void
  drag: BlockDrag
  /** True for the part that holds the end, which can be pulled. */
  last: boolean
}

/** Give the classes that show the room, my answer, and the selection. */
function lookClasses(answer: Answer, selected: boolean, low: boolean): string {
  const fill = answer === "waiting" ? "border-dashed bg-background" : "bg-room-fill"
  const faded = answer === "declined" ? "opacity-50 dark:opacity-75" : ""
  const ring = selected ? "z-10 ring-2 ring-foreground" : ""
  return `${fill} ${faded} ${ring} ${low ? "py-0 leading-[17px]" : "py-1 leading-tight"}`
}

/** The grip at the lower edge: pull it to change the length. */
function Grip(props: {
  shown: boolean
  onPress: (event: React.PointerEvent) => void
}): React.JSX.Element {
  return (
    <span
      data-testid="grip"
      aria-hidden="true"
      className={`absolute inset-x-0 bottom-0 flex h-[7px] cursor-ns-resize justify-center
        group-hover:opacity-100 group-focus-visible:opacity-100
        ${props.shown ? "opacity-100" : "opacity-0"}`}
      onPointerDown={(event) => {
        // Why: without this, the block would start to move too.
        event.stopPropagation()
        props.onPress(event)
      }}
    >
      <span className="mt-0.5 h-0.5 w-6 rounded-full bg-room" />
    </span>
  )
}

/** The block of a meeting, at its place in the column. A press opens the meeting. */
export function MeetingBlock({ meeting, place, rooms, zone, ...props }: Props): React.JSX.Element {
  const answer =
    meeting.invitations.find((one) => one.person_id === props.viewerId)?.answer ?? "accepted"
  const room = roomName(rooms, meeting.room_id)
  const when = whenText(meeting.starts_at, meeting.ends_at, zone)
  const pixels = ((place.bottom - place.top) * HOUR_PIXELS) / 60
  const long = minutesBetween(meeting.starts_at, meeting.ends_at) > SHORT_MINUTES
  const struck = answer === "declined" ? "line-through" : ""
  const busy = props.drag.pending.includes(meeting.id)
  const lifted = props.drag.preview?.meeting.id === meeting.id ? "opacity-30" : ""
  const lines = pixels >= TALL_PIXELS ? "line-clamp-2 shrink-0 break-words" : "truncate"
  const repeats = meeting.series_id !== null
  const marks = `${repeats ? ", repeats" : ""}${ANSWER_WORDS[answer]}`

  return (
    <button
      type="button"
      aria-label={`${meeting.title}, ${when}, ${room}${marks}`}
      aria-pressed={props.selected}
      aria-keyshortcuts={SHORTCUTS}
      aria-describedby="block-keys"
      aria-busy={busy}
      data-meeting={meeting.id}
      onPointerDown={(event) => props.drag.press(event, meeting, "move")}
      onKeyDown={(event) => props.drag.keyDown(event, meeting)}
      // Why: a long press on a touch screen would else open a menu.
      onContextMenu={(event) => event.preventDefault()}
      onClick={() => props.onOpen(meeting.id)}
      className={`${roomClass(rooms, meeting.room_id)} group absolute flex cursor-pointer flex-col
        items-stretch overflow-hidden rounded-[7px] border border-l-3 border-room
        px-[7px] text-left text-[12.5px] text-room-text transition-shadow hover:z-10
        hover:shadow-md motion-reduce:transition-none [-webkit-touch-callout:none]
        ${FOCUS} ${lifted}
        ${long ? "justify-start" : "justify-center"}
        ${lookClasses(answer, props.selected, pixels < LOW_PIXELS)}`}
      style={{
        top: (place.top * HOUR_PIXELS) / 60,
        height: pixels,
        left: `calc(${(place.column / place.columns) * 100}% + 2px)`,
        width: `calc(${100 / place.columns}% - 4px)`,
      }}
    >
      <span className={`${lines} font-semibold ${struck} ${repeats ? "pr-3.5" : ""}`}>
        {meeting.title}
      </span>
      {repeats && (
        <RepeatIcon aria-hidden="true" className="absolute top-1 right-1 size-3 opacity-70" />
      )}
      {long && (
        <span className="truncate tabular-nums opacity-80">
          {timeIn(meeting.starts_at, zone)} {room}
        </span>
      )}
      {props.last && !busy && (
        <Grip
          shown={props.selected}
          onPress={(event) => props.drag.press(event, meeting, "resize")}
        />
      )}
    </button>
  )
}
