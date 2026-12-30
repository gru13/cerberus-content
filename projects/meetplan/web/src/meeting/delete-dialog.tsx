/** Intent: Ask before a meeting is deleted. */

import { useState } from "react"
import type { Meeting, Person, Room } from "@/api/types"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { FOCUS } from "@/lib/focus"
import { useDeleteMeeting } from "@/meeting/changes"
import { differences } from "@/meeting/differences"
import { hasCode } from "@/meeting/refusal-text"
import { ScopeChoice } from "@/series/scope-choice"

type Props = {
  meeting: Meeting
  onClose: () => void
  onDeleted: () => Promise<void>
  people: Person[]
  rooms: Room[]
  zone: string
}

/** The question, with Cancel and Delete. A refusal is shown here. */
export function DeleteDialog(props: Props): React.JSX.Element {
  const { meeting, onClose, onDeleted } = props
  const remove = useDeleteMeeting(onDeleted)
  // Why: the person decided about this version. A newer one must be shown first.
  const [seen] = useState(meeting)
  const changed = meeting.version > seen.version
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent showCloseButton={false} className="motion-reduce:animate-none">
        <DialogHeader>
          <DialogTitle className="leading-snug">Delete "{meeting.title}"?</DialogTitle>
          <DialogDescription>
            It is removed for everyone who is invited. This cannot be undone.
          </DialogDescription>
        </DialogHeader>
        {changed && (
          <div
            role="alert"
            className="rounded-lg border-2 border-amber-500 bg-amber-50 p-3 dark:bg-amber-950
              dark:text-amber-100"
          >
            <p className="font-semibold">Somebody changed this meeting in the meantime.</p>
            <ul className="list-disc pl-4">
              {differences(seen, meeting, props).map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </div>
        )}
        {remove.error && !(changed && hasCode(remove.error, "meeting.changed")) && (
          <p role="alert" className="text-sm text-destructive">
            {remove.error.message}
          </p>
        )}
        {meeting.series_id !== null ? (
          <ScopeChoice
            question="Delete only this meeting, or this and the later ones?"
            variant="destructive"
            busy={remove.isPending}
            onOne={() => remove.mutate({ meeting, later: false })}
            onLater={() => remove.mutate({ meeting, later: true })}
            onCancel={onClose}
          />
        ) : (
          <DialogFooter>
            <Button variant="outline" className={FOCUS} onClick={onClose}>
              Cancel
            </Button>
            <Button
              variant="destructive"
              className={`${FOCUS} dark:bg-destructive/15`}
              disabled={remove.isPending}
              onClick={() => remove.mutate({ meeting, later: false })}
            >
              Delete meeting
            </Button>
          </DialogFooter>
        )}
      </DialogContent>
    </Dialog>
  )
}
