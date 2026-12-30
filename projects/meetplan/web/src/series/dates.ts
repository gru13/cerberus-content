/** Intent: Count and name the dates of a repeat. */

import { addDays, daysBetween } from "@/time/convert"
import { dayText, weekdayText } from "@/time/text"

export type RepeatKind = "none" | "weekday" | "weekly"

/** Monday to Friday, where 0 is Monday. */
const WORKDAYS = [0, 1, 2, 3, 4]
const DEFAULT_DAYS = 8 * 7
/** The longest repeat: one year with 29 February. */
const DAYS_MAX = 366

/** The values of the form that say how a meeting repeats. */
export type RepeatValues = {
  date: string
  repeat: RepeatKind
  weekDays: number[]
  until: string
}

/** Give the weekday of a date, where 0 is Monday. */
export function weekdayOf(date: string): number {
  return Temporal.PlainDate.from(date).dayOfWeek - 1
}

/** Give the last date of the repeat: the chosen one, else 8 weeks after the day. */
export function untilOf({ date, until }: RepeatValues): string {
  return until || addDays(date, DEFAULT_DAYS)
}

/** Give the weekdays of a repeat, in order. The day of the meeting is always one. */
export function daysOf({ date, repeat, weekDays }: RepeatValues): number[] {
  if (repeat === "weekday") return WORKDAYS
  return [...new Set([...weekDays, weekdayOf(date)])].sort((a, b) => a - b)
}

/** Say why this repeat cannot start on the day of the form, or nothing. */
export function repeatProblem({ date, repeat }: RepeatValues): string | undefined {
  if (!date || repeat !== "weekday" || WORKDAYS.includes(weekdayOf(date))) return undefined
  return "This day is at the weekend. Pick a weekday, or choose another repeat."
}

/** Give what the API gets for a repeat, or nothing for a single meeting. */
export function repeatOf(values: RepeatValues): { days: number[]; last_date: string } | undefined {
  if (values.repeat === "none") return undefined
  return { days: daysOf(values), last_date: untilOf(values) }
}

/** Give every date of the repeat. Empty when the last date is out of bounds. */
export function repeatDates(values: RepeatValues): string[] {
  if (!values.date) return []
  const count = daysBetween(values.date, untilOf(values))
  if (count < 0 || count > DAYS_MAX) return []
  const days = daysOf(values)
  const dates = Array.from({ length: count + 1 }, (_, index) => addDays(values.date, index))
  return dates.filter((date) => days.includes(weekdayOf(date)))
}

/** Give such as "9 meetings, Wed 30 Dec to Wed 24 Feb", or nothing. */
export function countText(values: RepeatValues): string | null {
  const dates = repeatDates(values)
  if (!dates.length) return null
  const first = dayText(dates[0]!)
  if (dates.length === 1) return `1 meeting, ${first}`
  return `${dates.length} meetings, ${first} to ${dayText(dates.at(-1)!)}`
}

/** Give such as "Every week on Mon, Wed" or "Every weekday". */
export function rhythmText(days: number[]): string {
  if (days.join() === WORKDAYS.join()) return "Every weekday"
  // Why: 4 January 2027 is a Monday, so adding the day gives its name.
  const names = days.map((day) => weekdayText(addDays("2027-01-04", day)))
  return `Every week on ${names.join(", ")}`
}

/** Put the taken dates of a refused repeat behind the reason of the room. */
export function withDates(details: Record<string, string>): Record<string, string> {
  const { dates, ...others } = details
  if (!dates) return details
  const list = dates.split(", ").map(dayText).join(", ")
  return { ...others, room_id: `${(others.room_id ?? "").replace(/\.$/, "")}: ${list}` }
}
