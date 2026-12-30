/** Intent: Ask the API for free times. */

import { keepPreviousData, useQuery } from "@tanstack/react-query"
import type { UseQueryResult } from "@tanstack/react-query"
import { request } from "@/api/client"
import { queryKeys } from "@/api/keys"
import type { Interval } from "@/free-times/bars"
import type { Search } from "@/free-times/search"

/** A time at which everyone is free, with a room for it. */
export type Suggestion = Interval & { room_id: number }

/** When one person works and when this person is busy. */
export type PersonTimes = {
  person_id: number
  working: Interval[]
  busy: (Interval & { title: string })[]
}

export type FreeTimes = { suggestions: Suggestion[]; people: PersonTimes[] }

/** Search as soon as people and days are chosen. The old answer stays while loading. */
export function useFreeTimes(search: Search, zone: string): UseQueryResult<FreeTimes> {
  const body = {
    person_ids: search.people,
    minutes: search.minutes,
    from_date: search.from,
    to_date: search.to,
    time_zone: zone,
  }
  return useQuery({
    queryKey: queryKeys.freeTime(body),
    enabled: search.people.length > 0 && search.from !== "" && search.to !== "",
    placeholderData: keepPreviousData,
    // Why: a read, sent as POST because it has a list of people.
    queryFn: () => request<FreeTimes>("/api/free-times", { method: "POST", body }),
  })
}
