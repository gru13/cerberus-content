/** Intent: Calculate the new times of a meeting that is moved or made longer. */

import {
  addDays,
  addMinutes,
  dateIn,
  minutesBetween,
  minutesIn,
  timeIn,
  timeOfMinutes,
  toInstant,
} from "@/time/convert"

export const STEP_MINUTES = 15
const LAST_START_MINUTES = 24 * 60 - STEP_MINUTES
const LENGTH_MINUTES_MAX = 12 * 60

export type Times = { startsAt: string; endsAt: string }
type Old = { starts_at: string; ends_at: string }

/** Round minutes to whole steps of 15. */
export function snap(minutes: number): number {
  return Math.round(minutes / STEP_MINUTES) * STEP_MINUTES
}

/** Keep a number between two limits. */
function within(value: number, least: number, most: number): number {
  return Math.min(Math.max(value, least), most)
}

/**
 * Move a meeting by days and minutes of the wall clock of a zone.
 *
 * Functional: The length in real minutes stays. The start stays on a shown day (or its own
 * day), from 00:00 to 23:45. Gives null when nothing changes.
 */
export function movedTimes(
  meeting: Old,
  zone: string,
  days: number,
  minutes: number,
  dates: string[],
): Times | null {
  if (days === 0 && minutes === 0) return null
  const own = dateIn(meeting.starts_at, zone)
  const allowed = [own, ...dates].sort()
  let date = addDays(own, days)
  if (date < allowed[0]!) date = allowed[0]!
  if (date > allowed.at(-1)!) date = allowed.at(-1)!
  const minute = within(minutesIn(meeting.starts_at, zone) + minutes, 0, LAST_START_MINUTES)
  const startsAt = toInstant(date, timeOfMinutes(minute), zone)
  if (minutesBetween(meeting.starts_at, startsAt) === 0) return null
  const length = minutesBetween(meeting.starts_at, meeting.ends_at)
  return { startsAt, endsAt: addMinutes(startsAt, length) }
}

/**
 * Move the end of a meeting by minutes of the wall clock of a zone.
 *
 * Functional: The meeting stays 15 minutes to 12 hours long. Gives null when nothing changes.
 */
export function resizedTimes(meeting: Old, zone: string, minutes: number): Times | null {
  if (minutes === 0) return null
  const local = Temporal.PlainDateTime.from(
    `${dateIn(meeting.ends_at, zone)}T${timeIn(meeting.ends_at, zone)}`,
  ).add({ minutes })
  const time = local.toPlainTime().toString({ smallestUnit: "minute" })
  const asked = toInstant(local.toPlainDate().toString(), time, zone)
  const length = within(minutesBetween(meeting.starts_at, asked), STEP_MINUTES, LENGTH_MINUTES_MAX)
  const endsAt = addMinutes(meeting.starts_at, length)
  if (minutesBetween(meeting.ends_at, endsAt) === 0) return null
  return { startsAt: meeting.starts_at, endsAt }
}

export type Key = { key: string; altKey: boolean; shiftKey: boolean }

/** The shortcuts of a block, in the form of `aria-keyshortcuts`. */
export const SHORTCUTS =
  "Alt+ArrowUp Alt+ArrowDown Alt+ArrowLeft Alt+ArrowRight " +
  "Alt+Shift+ArrowUp Alt+Shift+ArrowDown"

/**
 * Give the new times for a key press on a block.
 *
 * Functional: Undefined means that the key is no shortcut. Null means that nothing changes,
 * such as a step to a day that is not shown.
 */
export function keyTimes(
  press: Key,
  meeting: Old,
  zone: string,
  dates: string[],
): Times | null | undefined {
  if (!press.altKey) return undefined
  if (press.key === "ArrowUp" || press.key === "ArrowDown") {
    const minutes = press.key === "ArrowUp" ? -STEP_MINUTES : STEP_MINUTES
    if (press.shiftKey) return resizedTimes(meeting, zone, minutes)
    return movedTimes(meeting, zone, 0, minutes, dates)
  }
  if (press.key !== "ArrowLeft" && press.key !== "ArrowRight") return undefined
  const days = press.key === "ArrowLeft" ? -1 : 1
  if (!dates.includes(addDays(dateIn(meeting.starts_at, zone), days))) return null
  return movedTimes(meeting, zone, days, 0, dates)
}
