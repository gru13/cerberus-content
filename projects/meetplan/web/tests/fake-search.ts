/** Intent: Pick the meetings that a question to the fake API gives. */

import type { Meeting } from "../src/api/types"

/** Give the meetings that fit the words, the person, the room, and the time. */
export function found(meetings: Meeting[], query: URLSearchParams): Meeting[] {
  const words = (query.get("text") ?? "").toLowerCase()
  const person = Number(query.get("person"))
  const room = query.get("room")
  const past = query.get("when") === "past"
  return meetings
    .filter((one) => `${one.title} ${one.note}`.toLowerCase().includes(words))
    .filter((one) => !person || one.invitations.some((invited) => invited.person_id === person))
    .filter((one) => !room || String(one.room_id ?? "online") === room)
    .filter((one) => Date.parse(one.ends_at) <= Date.now() === past)
    .sort((a, b) => Date.parse(a.starts_at) - Date.parse(b.starts_at))
}

/** Tell if a meeting overlaps a time. Touching is not overlapping. */
export function overlaps(meeting: Meeting, startsAt: string, endsAt: string): boolean {
  return (
    Date.parse(meeting.starts_at) < Date.parse(endsAt) &&
    Date.parse(meeting.ends_at) > Date.parse(startsAt)
  )
}

/** Give the meetings of one person in one local week. */
export function weekOf(meetings: Meeting[], monday: string, query: URLSearchParams): object {
  const person = Number(query.get("person"))
  const zone = query.get("tz")!
  const start = Temporal.PlainDate.from(monday).toZonedDateTime(zone)
  const from = start.toInstant().toString()
  const to = start.add({ days: 7 }).toInstant().toString()
  const inWeek = meetings
    .filter((one) => overlaps(one, from, to))
    .filter((one) => one.invitations.some((invited) => invited.person_id === person))
    .sort((a, b) => Date.parse(a.starts_at) - Date.parse(b.starts_at) || a.id - b.id)
  return { monday, time_zone: zone, meetings: inWeek }
}
