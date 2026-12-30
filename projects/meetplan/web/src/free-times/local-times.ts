/** Intent: Say what time a suggestion is for people in other zones. */

import type { Person } from "@/api/types"
import { dateIn, timeIn } from "@/time/convert"
import { weekdayText } from "@/time/text"

/** Give such as "Tom 10:00, Lena Fri 01:00", for the people whose zone differs. */
export function localTimes(startsAt: string, people: Person[], viewerZone: string): string {
  return people
    .filter((person) => person.time_zone !== viewerZone)
    .map((person) => {
      const date = dateIn(startsAt, person.time_zone)
      const day = date === dateIn(startsAt, viewerZone) ? "" : `${weekdayText(date)} `
      return `${person.name} ${day}${timeIn(startsAt, person.time_zone)}`
    })
    .join(", ")
}
