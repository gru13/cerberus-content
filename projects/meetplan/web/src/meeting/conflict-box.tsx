/** Intent: Tell the form that somebody else changed the meeting, and offer both ways on. */

import type { Meeting, Person, Room } from "@/api/types"
import { Button } from "@/components/ui/button"
import { FOCUS } from "@/lib/focus"
import { differences } from "@/meeting/differences"
import { useMeeting } from "@/meeting/queries"

type Props = {
  /** The meeting that the form was made from. */
  old: Meeting
  people: Person[]
  rooms: Room[]
  zone: string
  onUseNewer: (newer: Meeting) => void
  onKeep: (newer: Meeting) => void
}

/** What is different now, and the two buttons. */
export function ConflictBox({ old, onUseNewer, onKeep, ...team }: Props): React.JSX.Element {
  const newer = useMeeting(old.id).data
  const ready = newer && newer.version !== old.version
  return (
    <div
      role="alert"
      className="flex flex-col gap-2 rounded-lg border-2 border-amber-500 bg-amber-50 p-3
        text-sm text-amber-950 dark:bg-amber-950 dark:text-amber-100"
    >
      <p className="font-semibold">Somebody changed this meeting while you were editing.</p>
      {ready ? (
        <>
          <ul className="list-disc pl-4">
            {differences(old, newer, team).map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              variant="outline"
              className={FOCUS}
              onClick={() => onUseNewer(newer)}
            >
              Use the newer meeting
            </Button>
            <Button type="button" variant="outline" className={FOCUS} onClick={() => onKeep(newer)}>
              Keep my changes
            </Button>
          </div>
        </>
      ) : (
        <p>Loading the newer meeting…</p>
      )}
    </div>
  )
}
