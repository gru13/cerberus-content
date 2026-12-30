/** Intent: Ask the API for the meetings that fit a search. */

import { keepPreviousData, useQuery } from "@tanstack/react-query"
import type { UseQueryResult } from "@tanstack/react-query"
import type { Address } from "@/address"
import { request } from "@/api/client"
import { queryKeys } from "@/api/keys"
import type { Meeting } from "@/api/types"

export type Found = { meetings: Meeting[]; more: boolean }

/** The parts of the address that a search uses. */
export type Filters = Pick<Address, "q" | "who" | "room" | "when">

/** Make the query part of the call. Empty filters are left out. */
export function searchQuery({ q, who, room, when }: Filters): string {
  const query = new URLSearchParams()
  if (q?.trim()) query.set("text", q.trim())
  if (who) query.set("person", String(who))
  if (room) query.set("room", String(room))
  query.set("when", when ?? "upcoming")
  return query.toString()
}

/** Search for meetings. Each question has its own entry, so an old answer cannot win. */
export function useSearchMeetings(filters: Filters): UseQueryResult<Found> {
  const query = searchQuery(filters)
  return useQuery({
    queryKey: queryKeys.search(query),
    queryFn: () => request<Found>(`/api/search?${query}`),
    placeholderData: keepPreviousData,
  })
}
