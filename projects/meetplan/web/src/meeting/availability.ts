/** Intent: Say which rooms and people are not free at the time of the form. */

import type { Meeting, Person, Room } from "@/api/types"
import { roomName } from "@/team/room-style"
import { timeIn } from "@/time/convert"
import { timeRangeText } from "@/time/text"

/** Say that the chosen room is taken, and which rooms are free. Null when it is free. */
export function takenHint(
  others: Meeting[],
  rooms: Room[],
  roomId: number | null,
  zone: string,
): string | null {
  const taker = others.find((one) => one.room_id === roomId)
  if (roomId === null || !taker) return null
  const free = rooms.filter((room) => !others.some((one) => one.room_id === room.id))
  const freeText = free.length
    ? `Free then: ${free.map((room) => room.name).join(", ")}.`
    : "No room is free then."
  const times = `from ${timeRangeText(taker.starts_at, taker.ends_at, zone)}`
  return `${roomName(rooms, roomId)} is taken ${times} by "${taker.title}". ${freeText}`
}

/** Count the invited people who need a seat: all who did not decline. */
export function seatCount(people: number[], meeting: Meeting | null, moved: boolean): number {
  // Why: a new time makes everyone waiting again, also those who declined.
  if (moved || !meeting) return people.length
  const declined = meeting.invitations.filter((one) => one.answer === "declined")
  return people.filter((id) => !declined.some((one) => one.person_id === id)).length
}

/** Say that the chosen room has too few seats. Null when it has enough. */
export function seatHint(rooms: Room[], roomId: number | null, count: number): string | null {
  const room = rooms.find((one) => one.id === roomId)
  if (!room || count <= room.seats) return null
  return `${room.name} has ${room.seats} seats, but ${count} people are invited.`
}

/** Say for each chosen person which other meeting they have then. */
export function busyLines(
  others: Meeting[],
  people: Person[],
  chosen: number[],
  zone: string,
): string[] {
  return people.flatMap((person) => {
    const other = others.find((meeting) =>
      meeting.invitations.some((one) => one.person_id === person.id && one.answer !== "declined"),
    )
    if (!chosen.includes(person.id) || !other) return []
    const from = timeIn(other.starts_at, zone)
    const to = timeIn(other.ends_at, zone)
    return [`${person.name} is also in "${other.title}" from ${from} to ${to}.`]
  })
}
