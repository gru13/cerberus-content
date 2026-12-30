/** Intent: List the found meetings, grouped by the day of the viewer. */

import type { Meeting, Person, Room } from "@/api/types"
import { FOCUS } from "@/lib/focus"
import { markParts, wordsOf } from "@/search/marks"
import { roomClass, roomName } from "@/team/room-style"
import { dateIn } from "@/time/convert"
import { dateText, timeRangeText, weekdayText } from "@/time/text"

type Props = {
  meetings: Meeting[]
  words: string
  people: Person[]
  rooms: Room[]
  zone: string
  onOpen: (meeting: Meeting) => void
}

/** A text with the found words marked. */
function Marked({ text, words }: { text: string; words: string[] }): React.ReactNode {
  return markParts(text, words).map((part, index) =>
    part.match ? (
      <mark
        key={index}
        className="rounded-xs bg-amber-200 text-inherit dark:bg-amber-700/70
          dark:text-neutral-50"
      >
        {part.text}
      </mark>
    ) : (
      part.text
    ),
  )
}

/** One found meeting. The note shows only when the title does not have every word. */
function Result({ meeting, ...props }: Omit<Props, "meetings"> & { meeting: Meeting }) {
  const words = wordsOf(props.words)
  const inTitle = words.every((word) => meeting.title.toLowerCase().includes(word))
  const names = meeting.invitations
    .map((one) => props.people.find((person) => person.id === one.person_id)?.name)
    .join(", ")
  return (
    <button
      type="button"
      onClick={() => props.onOpen(meeting)}
      className={`${roomClass(props.rooms, meeting.room_id)} flex w-full cursor-pointer gap-3
        rounded-lg border border-l-4 border-l-room px-3 py-2 text-left text-sm hover:bg-muted
        ${FOCUS}`}
    >
      <span className="w-24 shrink-0 tabular-nums">
        {timeRangeText(meeting.starts_at, meeting.ends_at, props.zone)}
      </span>
      <span className="min-w-0 flex-1 break-words">
        <span className="block font-medium">
          <Marked text={meeting.title} words={words} />
        </span>
        {!inTitle && (
          <span className="line-clamp-2 text-xs">
            <Marked text={meeting.note} words={words} />
          </span>
        )}
        <span className="block text-xs text-muted-foreground">
          {roomName(props.rooms, meeting.room_id)} · {names}
        </span>
      </span>
    </button>
  )
}

/** The days in the order of the answer, each with its meetings. */
export function Results({ meetings, ...props }: Props): React.JSX.Element {
  const days = [...new Set(meetings.map((one) => dateIn(one.starts_at, props.zone)))]
  return (
    <div className="flex flex-col gap-3">
      {days.map((day) => (
        <section key={day} aria-label={dateText(day)} className="flex flex-col gap-1.5">
          <h3 className="text-xs font-medium text-muted-foreground">
            {weekdayText(day)} {dateText(day)}
          </h3>
          {meetings
            .filter((meeting) => dateIn(meeting.starts_at, props.zone) === day)
            .map((meeting) => (
              <Result key={meeting.id} meeting={meeting} {...props} />
            ))}
        </section>
      ))}
    </div>
  )
}
