/** Intent: Give the example team, rooms, and meetings of the tests. */

import type { Answer, Meeting, Person, Room } from "../src/api/types"

/** Make one person with the working hours of the example. */
function person(
  id: number,
  name: string,
  zone: string,
  work_start = "09:00",
  work_end = "18:00",
): Person {
  return { id, name, time_zone: zone, work_start, work_end }
}

export const PEOPLE: Person[] = [
  person(1, "Asha", "Asia/Kolkata"),
  person(2, "Meera", "Asia/Kolkata", "10:00", "19:00"),
  person(3, "Ravi", "Asia/Kolkata"),
  person(4, "Tom", "Europe/London", "09:00", "17:00"),
  person(5, "Lena", "Europe/Berlin", "09:00", "17:00"),
]

export const ROOMS: Room[] = [
  { id: 1, name: "Banyan", seats: 8 },
  { id: 2, name: "Studio", seats: 12 },
  { id: 3, name: "Neem", seats: 4 },
]

// Day, times in Kolkata, title, room, and people: the organiser first, ? waiting, ! declined.
const WEEK: [number, string, string, string, number | null, string][] = [
  [28, "10:00", "11:00", "Monday planning", 1, "asha meera ravi"],
  [28, "14:30", "15:30", "Release check", 2, "asha tom lena"],
  [28, "16:00", "16:30", "Asha and Meera", 3, "asha meera"],
  [29, "09:30", "10:30", "Design review", 1, "meera asha ravi"],
  [29, "10:30", "11:15", "Interview: backend", 1, "ravi asha"],
  [29, "15:00", "16:00", "Customer call", null, "tom asha"],
  [30, "10:00", "11:30", "Budget for next year", 2, "meera asha"],
  [30, "11:00", "12:00", "Hiring sync", 3, "ravi asha?"],
  [30, "14:30", "15:15", "API walk-through", 1, "lena asha tom"],
  [31, "09:00", "09:45", "Office move", 2, "ravi asha!"],
  [31, "11:00", "12:30", "Workshop: error messages", 2, "asha meera ravi"],
  [31, "16:00", "17:00", "Sprint demo", 2, "asha meera ravi tom lena?"],
  [1, "10:00", "10:30", "Coffee with Ravi", null, "ravi asha"],
  [1, "14:30", "15:30", "Plan the first quarter", 1, "lena tom asha?"],
]

/** Make the meetings of the week of 28 December 2026. */
export function teamMeetings(): Meeting[] {
  return WEEK.map(([day, start, end, title, room_id, people], index) => {
    const date = day === 1 ? "2027-01-01" : `2026-12-${day}`
    const instant = (time: string): string =>
      new Date(`${date}T${time}:00+05:30`).toISOString().replace(".000Z", "Z")
    const invitations = people.split(" ").map((word) => {
      const name = word.replace(/[?!]/, "")
      const found = PEOPLE.find((one) => one.name.toLowerCase() === name)!
      let answer: Answer = "accepted"
      if (word.endsWith("?")) answer = "waiting"
      if (word.endsWith("!")) answer = "declined"
      return { person_id: found.id, answer }
    })
    return {
      id: index + 1,
      title,
      note: `Notes for ${title}.`,
      organiser_id: invitations[0]!.person_id,
      room_id,
      starts_at: instant(start),
      ends_at: instant(end),
      version: 1,
      series_id: null,
      changed_alone: false,
      invitations,
    }
  })
}
