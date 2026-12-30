/** Intent: Show all about the open meeting, with the ways to change it. */

import { XIcon } from "lucide-react"
import { useState } from "react"
import { ApiError } from "@/api/client"
import type { Meeting, Person, Room } from "@/api/types"
import { Button } from "@/components/ui/button"
import { FOCUS } from "@/lib/focus"
import { AnswerButtons } from "@/meeting/answer-buttons"
import { DeleteDialog } from "@/meeting/delete-dialog"
import { usePendingIds } from "@/meeting/optimistic"
import { useMeeting } from "@/meeting/queries"
import { SeriesLine } from "@/series/series-line"
import type { Notice } from "@/status/status-message"
import { Avatar } from "@/team/avatar"
import { roomClass, roomName } from "@/team/room-style"
import { whenText } from "@/time/text"

export type DetailsActions = {
  onClose: () => void
  onEdit: (meeting: Meeting) => void
  onDeleted: () => Promise<void>
  notify: (notice: Notice) => void
}

type Props = DetailsActions & {
  id: number
  people: Person[]
  rooms: Room[]
  zone: string
  viewerId: number
}

/** The people of a meeting, each with the answer. */
function Invited({ meeting, people }: { meeting: Meeting; people: Person[] }): React.JSX.Element {
  return (
    <ul aria-label="People" className="flex flex-col gap-2">
      {meeting.invitations.map(({ person_id, answer }) => {
        const name = people.find((person) => person.id === person_id)?.name ?? "Unknown"
        return (
          <li key={person_id} className="flex items-center gap-2.5 text-sm">
            <Avatar name={name} />
            <span className="flex-1">{name}</span>
            <span className="text-xs text-muted-foreground">
              {person_id === meeting.organiser_id ? "organiser" : answer}
            </span>
          </li>
        )
      })}
    </ul>
  )
}

/** A quiet message in the place of the details, with a way to close. */
function Missing({ text, onClose }: { text: string; onClose: () => void }): React.JSX.Element {
  return (
    <div className="flex flex-col items-start gap-3 p-4 text-sm">
      <p>{text}</p>
      <Button variant="outline" size="sm" className={FOCUS} onClick={onClose}>
        Close
      </Button>
    </div>
  )
}

/** Edit and Delete, held back while a change of the meeting is on its way. */
function Actions(props: {
  busy: boolean
  onEdit: () => void
  onDelete: () => void
}): React.JSX.Element {
  return (
    <div className="flex gap-2">
      <Button variant="outline" className={FOCUS} disabled={props.busy} onClick={props.onEdit}>
        Edit
      </Button>
      <Button
        variant="ghost"
        className={`text-destructive hover:text-destructive ${FOCUS}`}
        disabled={props.busy}
        onClick={props.onDelete}
      >
        Delete
      </Button>
    </div>
  )
}

/** The details of one meeting, read by its id, so it can be in any week. */
export function Details({ id, people, rooms, zone, ...actions }: Props): React.JSX.Element {
  const { data: meeting, error } = useMeeting(id)
  const [asking, setAsking] = useState(false)
  // Why: while a change is on its way, the cached version may never exist.
  const busy = usePendingIds().includes(id)

  if (error instanceof ApiError && error.code === "meeting.not_found") {
    return <Missing text="This meeting no longer exists." onClose={actions.onClose} />
  }
  if (!meeting) {
    return <Missing text={error?.message ?? "Loading the meeting…"} onClose={actions.onClose} />
  }
  return (
    <section aria-label="Meeting details" className="flex flex-col gap-4 p-4">
      <header className="flex items-start gap-2">
        <h2 className="flex-1 text-base leading-snug font-semibold break-words">{meeting.title}</h2>
        <Button
          variant="ghost"
          size="icon-sm"
          className={`-mt-1 -mr-1 ${FOCUS}`}
          aria-label="Close meeting"
          onClick={actions.onClose}
        >
          <XIcon />
        </Button>
      </header>
      <div className="flex flex-col gap-1.5 text-sm">
        <p className="tabular-nums">{whenText(meeting.starts_at, meeting.ends_at, zone)}</p>
        <p className={`${roomClass(rooms, meeting.room_id)} flex items-center gap-2`}>
          <span aria-hidden="true" className="size-2.5 rounded-[3px] bg-room" />
          {roomName(rooms, meeting.room_id)}
        </p>
        {meeting.series_id !== null && <SeriesLine meeting={meeting} zone={zone} />}
      </div>
      {meeting.note && (
        <p className="text-sm break-words whitespace-pre-wrap text-muted-foreground">
          {meeting.note}
        </p>
      )}
      <Invited meeting={meeting} people={people} />
      <AnswerButtons meeting={meeting} viewerId={actions.viewerId} notify={actions.notify} />
      <Actions
        busy={busy}
        onEdit={() => actions.onEdit(meeting)}
        onDelete={() => setAsking(true)}
      />
      {asking && (
        <DeleteDialog
          meeting={meeting}
          onClose={() => setAsking(false)}
          onDeleted={actions.onDeleted}
          people={people}
          rooms={rooms}
          zone={zone}
        />
      )}
      <p className="hidden text-xs text-muted-foreground lg:block">
        Drag the block to move it. Keyboard: Alt+arrows move, Alt+Shift+up or down changes the
        length.
      </p>
    </section>
  )
}
