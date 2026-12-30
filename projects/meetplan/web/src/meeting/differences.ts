/** Intent: Say what somebody else changed in a meeting. */

import type { Meeting, Person, Room } from "@/api/types"
import { roomName } from "@/team/room-style"
import { dateIn } from "@/time/convert"
import { timeRangeText, whenText } from "@/time/text"

type Team = { people: Person[]; rooms: Room[]; zone: string }

/** Say how the time changed, with the day only when the day changed. */
function timeLine(old: Meeting, newer: Meeting, zone: string): string | null {
  if (old.starts_at === newer.starts_at && old.ends_at === newer.ends_at) return null
  const sameDay = dateIn(old.starts_at, zone) === dateIn(newer.starts_at, zone)
  const text = sameDay ? timeRangeText : whenText
  const before = text(old.starts_at, old.ends_at, zone)
  return `Time: ${before} is now ${text(newer.starts_at, newer.ends_at, zone)}`
}

/** Say who was added and who was removed. */
function peopleLine(old: Meeting, newer: Meeting, people: Person[]): string | null {
  const names = (from: Meeting, without: Meeting): string =>
    people
      .filter(
        (person) =>
          from.invitations.some((one) => one.person_id === person.id) &&
          !without.invitations.some((one) => one.person_id === person.id),
      )
      .map((person) => person.name)
      .join(", ")
  const added = names(newer, old)
  const removed = names(old, newer)
  const parts = [added && `added ${added}`, removed && `removed ${removed}`].filter(Boolean)
  return parts.length ? `People: ${parts.join("; ")}` : null
}

/** Give one short line for each part that is different now. */
export function differences(old: Meeting, newer: Meeting, team: Team): string[] {
  const room = (meeting: Meeting): string => roomName(team.rooms, meeting.room_id)
  const lines = [
    old.title === newer.title ? null : `Title: "${old.title}" is now "${newer.title}"`,
    timeLine(old, newer, team.zone),
    old.room_id === newer.room_id ? null : `Room: ${room(old)} is now ${room(newer)}`,
    peopleLine(old, newer, team.people),
    old.note === newer.note ? null : "The note is different.",
  ].filter((line) => line !== null)
  return lines.length ? lines : ["Nothing that you see here is different."]
}
