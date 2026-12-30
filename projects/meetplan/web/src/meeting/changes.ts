/** Intent: Create, change, and delete meetings on the API. */

import { useMutation, useQueryClient } from "@tanstack/react-query"
import type { UseMutationResult } from "@tanstack/react-query"
import { request } from "@/api/client"
import { queryKeys } from "@/api/keys"
import type { Meeting } from "@/api/types"
import { refresh } from "@/meeting/optimistic"

/** What a create and a change both send. */
export type MeetingFields = {
  title: string
  note: string
  room_id: number | null
  starts_at: string
  ends_at: string
  person_ids: number[]
}

export type Save =
  | (MeetingFields & { id: null; organiser_id: number; repeat?: Repeat })
  /** With `laterOf`, the later meetings of that repeat change too. */
  | (MeetingFields & { id: number; version: number; laterOf?: number })

/** Which days a new meeting repeats on (0 is Monday), and until when. */
export type Repeat = { days: number[]; last_date: string }

/** Send one create or change, and give the meeting that the person saved. */
async function send(save: Save): Promise<Meeting> {
  if (save.id === null) {
    const { id, repeat, ...fields } = save
    if (!repeat) return request<Meeting>("/api/meetings", { method: "POST", body: fields })
    const body = { ...fields, ...repeat }
    const made = await request<{ meetings: Meeting[] }>("/api/series", { method: "POST", body })
    return made.meetings[0]!
  }
  const { id, laterOf, ...fields } = save
  if (laterOf === undefined) {
    return request<Meeting>(`/api/meetings/${id}`, { method: "PUT", body: fields })
  }
  const options = { method: "PUT", body: { ...fields, meeting_id: id } } as const
  const changed = await request<{ meetings: Meeting[] }>(`/api/series/${laterOf}`, options)
  return changed.meetings.find((one) => one.id === id)!
}

/** A delete of one meeting, or with `later` also of the later ones of its repeat. */
export type Removal = { meeting: Meeting; later: boolean }

/** Give the address of a delete. */
function removalPath({ meeting, later }: Removal): string {
  if (!later) return `/api/meetings/${meeting.id}?version=${meeting.version}`
  const query = `meeting_id=${meeting.id}&version=${meeting.version}`
  return `/api/series/${meeting.series_id}?${query}`
}

/** Create a meeting when the id is null, else change the meeting with this id. */
export function useSaveMeeting(): UseMutationResult<Meeting, Error, Save> {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: send,
    onSuccess: (saved) => queryClient.setQueryData(queryKeys.meeting(saved.id), saved),
    // Why: also after a refusal, because somebody else may have changed the meetings.
    // The returned promise keeps the action pending until the new data is here.
    onSettled: () => refresh(queryClient),
  })
}

/** Delete a meeting. `onDeleted` runs before the page asks for the new data. */
export function useDeleteMeeting(
  onDeleted: () => Promise<void>,
): UseMutationResult<void, Error, Removal> {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (removal: Removal) => request<void>(removalPath(removal), { method: "DELETE" }),
    // Why: the meeting closes first, so the page does not ask for a deleted meeting.
    onSuccess: onDeleted,
    onSettled: () => refresh(queryClient),
  })
}
