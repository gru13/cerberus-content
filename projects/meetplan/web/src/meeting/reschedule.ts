/** Intent: Save the new times of a dragged meeting. */

import { request } from "@/api/client"
import type { Meeting } from "@/api/types"
import type { Times } from "@/calendar/drag-math"
import { useOptimisticChange } from "@/meeting/optimistic"
import { hasCode, reasonText } from "@/meeting/refusal-text"
import type { Notice } from "@/status/status-message"
import { whenText } from "@/time/text"

type Move = { meeting: Meeting; times: Times }

/** Give the meeting with the new times, with everyone but the organiser asked again. */
function movedMeeting({ meeting, times }: Move): Meeting {
  return {
    ...meeting,
    starts_at: times.startsAt,
    ends_at: times.endsAt,
    version: meeting.version + 1,
    changed_alone: meeting.series_id !== null,
    invitations: meeting.invitations.map((one) =>
      one.person_id === meeting.organiser_id ? one : { ...one, answer: "waiting" },
    ),
  }
}

/** Send the meeting as it was, with the new times. */
function sendMove({ meeting, times }: Move): Promise<Meeting> {
  const body = {
    title: meeting.title,
    note: meeting.note,
    room_id: meeting.room_id,
    starts_at: times.startsAt,
    ends_at: times.endsAt,
    person_ids: meeting.invitations.map((one) => one.person_id),
    version: meeting.version,
  }
  return request<Meeting>(`/api/meetings/${meeting.id}`, { method: "PUT", body })
}

/** Say why a meeting is back at its old place. */
function wentBack(error: Error, title: string): string {
  const reason = hasCode(error, "meeting.changed")
    ? "Somebody changed it in the meantime. You now see the newer meeting."
    : reasonText(error)
  return `${title} went back. ${reason}`
}

/** Give a way to move a meeting to new times. The status message tells how it went. */
export function useReschedule(
  zone: string,
  notify: (notice: Notice) => void,
): (meeting: Meeting, times: Times) => void {
  const change = useOptimisticChange<Move>({
    send: sendMove,
    expected: movedMeeting,
    onDone: (saved) => {
      const when = whenText(saved.starts_at, saved.ends_at, zone)
      const asked = saved.invitations.length > 1 ? " Everyone is asked again." : ""
      const only = saved.series_id !== null ? " Only this meeting moved." : ""
      notify({ text: `"${saved.title}" is now on ${when}.${only}${asked}` })
    },
    onRefused: (error, { meeting }) =>
      notify({ text: wentBack(error, meeting.title), problem: true }),
  })
  return (meeting, times) => change.mutate({ meeting, times })
}
