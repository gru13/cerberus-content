/** Intent: Hold what a search for a free time asks, and its first values. */

import { addDays, daysBetween } from "@/time/convert"

const DAY_COUNT_MAX = 7

export type Search = {
  people: number[]
  minutes: number
  from: string
  to: string
}

/**
 * Give the search that the dialog starts with.
 *
 * Functional: From today to the end of the shown week. A past week gives today and 4 days
 * more. A later week that would be more than 7 days starts at its Monday.
 */
export function firstSearch(viewerId: number, monday: string, today: string): Search {
  const last = addDays(monday, 6)
  const past = last < today
  const to = past ? addDays(today, 4) : last
  const from = daysBetween(today, to) < DAY_COUNT_MAX ? today : monday
  return { people: [viewerId], minutes: 60, from, to }
}

/** Give the searched dates. Empty when the two days cannot be searched. */
export function searchedDates({ from, to }: Search): string[] {
  if (!from || !to) return []
  const count = daysBetween(from, to) + 1
  if (count < 1 || count > DAY_COUNT_MAX) return []
  return Array.from({ length: count }, (_, index) => addDays(from, index))
}
