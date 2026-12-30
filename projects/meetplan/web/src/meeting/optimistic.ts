/** Intent: Show a change of a meeting before the API answers, and take it back on refusal. */

import { useMutation, useMutationState, useQueryClient } from "@tanstack/react-query"
import type { QueryClient, UseMutationResult } from "@tanstack/react-query"
import { queryKeys } from "@/api/keys"
import type { Meeting, Week } from "@/api/types"

const CHANGE_KEY = ["change"]

/** What every change knows: the meeting as the page showed it. */
type Change = { meeting: Meeting }

/** Ask again for everything that a change of a meeting can touch. */
export function refresh(queryClient: QueryClient): Promise<unknown> {
  const { weeks, meetings, overlaps, freeTimes, allSeries, searches } = queryKeys
  return Promise.all(
    [weeks, meetings, overlaps, freeTimes, allSeries, searches].map((queryKey) =>
      queryClient.invalidateQueries({ queryKey }),
    ),
  )
}

/** Put this version of a meeting into every cached week and into its own entry. */
function showMeeting(queryClient: QueryClient, meeting: Meeting): void {
  queryClient.setQueriesData<Week>(
    { queryKey: queryKeys.weeks },
    (week) =>
      week && {
        ...week,
        meetings: week.meetings.map((one) => (one.id === meeting.id ? meeting : one)),
      },
  )
  queryClient.setQueryData(queryKeys.meeting(meeting.id), meeting)
}

type Options<Variables extends Change> = {
  send: (variables: Variables) => Promise<Meeting>
  /** The meeting as it will be when the API accepts. */
  expected: (variables: Variables) => Meeting
  onDone?: (saved: Meeting, variables: Variables) => void
  onRefused: (error: Error, variables: Variables) => void
}

/**
 * Change a meeting with the new state shown at once.
 *
 * Functional: A refusal brings back the old meeting. Then everything is asked again.
 * Technical: The last pending change asks again, so an earlier answer cannot undo a later one.
 */
export function useOptimisticChange<Variables extends Change>(
  options: Options<Variables>,
): UseMutationResult<Meeting, Error, Variables> {
  const queryClient = useQueryClient()
  return useMutation({
    mutationKey: CHANGE_KEY,
    mutationFn: options.send,
    onMutate: async (variables: Variables) => {
      // Why: a late answer of an older question must not replace the new state.
      await queryClient.cancelQueries({ queryKey: queryKeys.weeks })
      await queryClient.cancelQueries({ queryKey: queryKeys.meetings })
      showMeeting(queryClient, options.expected(variables))
    },
    onSuccess: options.onDone,
    onError: (error, variables) => {
      showMeeting(queryClient, variables.meeting)
      options.onRefused(error, variables)
    },
    onSettled: () => {
      if (queryClient.isMutating({ mutationKey: CHANGE_KEY }) === 1) return refresh(queryClient)
    },
  })
}

/** Give the ids of the meetings with a change on its way. */
export function usePendingIds(): number[] {
  return useMutationState({
    filters: { mutationKey: CHANGE_KEY, status: "pending" },
    select: (mutation) => (mutation.state.variables as Change).meeting.id,
  })
}
