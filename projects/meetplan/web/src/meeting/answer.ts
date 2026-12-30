/** Intent: Save the answer of the viewed person to a meeting. */

import type { UseMutationResult } from "@tanstack/react-query"
import { request } from "@/api/client"
import type { Meeting } from "@/api/types"
import { useOptimisticChange } from "@/meeting/optimistic"
import { reasonText } from "@/meeting/refusal-text"
import type { Notice } from "@/status/status-message"

export type Reply = { meeting: Meeting; personId: number; answer: "accepted" | "declined" }

/** Give the meeting with the new answer. An answer does not change the version. */
function answeredMeeting({ meeting, personId, answer }: Reply): Meeting {
  return {
    ...meeting,
    invitations: meeting.invitations.map((one) =>
      one.person_id === personId ? { ...one, answer } : one,
    ),
  }
}

/** Send one answer. The new answer shows at once, and goes back on refusal. */
export function useAnswer(
  notify: (notice: Notice) => void,
): UseMutationResult<Meeting, Error, Reply> {
  return useOptimisticChange<Reply>({
    send: ({ meeting, personId, answer }) =>
      request<Meeting>(`/api/meetings/${meeting.id}/answer`, {
        method: "PUT",
        body: { person_id: personId, answer, version: meeting.version },
      }),
    expected: answeredMeeting,
    onRefused: (error) => notify({ text: reasonText(error), problem: true }),
  })
}
