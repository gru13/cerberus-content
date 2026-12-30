/** Intent: Read the meetings from the API. */

import { useQuery } from "@tanstack/react-query"
import type { UseQueryResult } from "@tanstack/react-query"
import { request } from "@/api/client"
import { queryKeys } from "@/api/keys"
import type { Meeting, Week } from "@/api/types"

/** Read the meetings of one person in one local week. */
export function useWeek(monday: string, personId: number, zone: string): UseQueryResult<Week> {
  return useQuery({
    queryKey: queryKeys.week(monday, personId, zone),
    queryFn: () => {
      const query = `person=${personId}&tz=${encodeURIComponent(zone)}`
      return request<Week>(`/api/weeks/${monday}?${query}`)
    },
  })
}

/** Read one meeting. */
export function useMeeting(id: number): UseQueryResult<Meeting> {
  return useQuery({
    queryKey: queryKeys.meeting(id),
    queryFn: () => request<Meeting>(`/api/meetings/${id}`),
  })
}

/** Read the meetings of the team at a time. Null means that there is no usable time yet. */
export function useOverlaps(
  range: { startsAt: string; endsAt: string } | null,
): UseQueryResult<Meeting[]> {
  const { startsAt = "", endsAt = "" } = range ?? {}
  return useQuery({
    queryKey: queryKeys.overlap(startsAt, endsAt),
    enabled: range !== null,
    queryFn: async () => {
      const query = new URLSearchParams({ starts_at: startsAt, ends_at: endsAt })
      return (await request<{ meetings: Meeting[] }>(`/api/meetings?${query}`)).meetings
    },
  })
}
