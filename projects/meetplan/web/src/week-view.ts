/** Intent: Find out whose week the address asks for, and read it. */

import { useEffect } from "react"
import { useAddress } from "@/address"
import type { Address } from "@/address"
import type { Meeting, Person } from "@/api/types"
import { useWeek } from "@/meeting/queries"
import { dateIn, mondayOf } from "@/time/convert"
import { useNowMinute } from "@/time/use-now"

/** The person that is viewed, the week, and the way to another one. */
export type WeekView = {
  address: Address
  go: (changes: Address, replace?: boolean) => Promise<void>
  viewer: Person
  now: string
  today: string
  monday: string
  meetings: Meeting[]
  loading: boolean
  error: Error | null
}

/** Read the week of the address. A missing person or week has a fallback. */
export function useWeekView(people: Person[]): WeekView {
  const [address, go] = useAddress()
  const viewer = people.find((person) => person.id === address.person) ?? people[0]!
  const now = useNowMinute()
  const today = dateIn(now, viewer.time_zone)
  const monday = mondayOf(address.week ?? today)
  const week = useWeek(monday, viewer.id, viewer.time_zone)

  // Why: a copied link must show the same person and week later. No new history entry.
  useEffect(() => {
    if (address.person !== viewer.id || address.week !== monday) {
      void go({ person: viewer.id, week: monday }, true)
    }
  }, [address.person, address.week, viewer.id, monday, go])

  return {
    address,
    go,
    viewer,
    now,
    today,
    monday,
    meetings: week.data?.meetings ?? [],
    loading: week.isPending && !week.isError,
    error: week.error,
  }
}
