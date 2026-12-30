/** Intent: Choose which days of a week the calendar shows. */

import type { Meeting } from "@/api/types"
import { isWeekend, partOnDay, weekDates } from "@/time/convert"

/** Tell if a meeting has a part on this day. */
export function hasMeeting(meetings: Meeting[], date: string, zone: string): boolean {
  return meetings.some((one) => partOnDay(one.starts_at, one.ends_at, date, zone) !== null)
}

/** Tell if the week must show Saturday and Sunday: a meeting is there, or today is one. */
export function needsWeekend(
  monday: string,
  meetings: Meeting[],
  today: string,
  zone: string,
): boolean {
  const weekend = weekDates(monday).filter(isWeekend)
  return weekend.some((date) => date === today || hasMeeting(meetings, date, zone))
}

/** Give the day of the phone view: the asked one, else today, else Monday. */
export function phoneDay(monday: string, asked: string | undefined, today: string): string {
  const dates = weekDates(monday)
  if (asked && dates.includes(asked)) return asked
  return dates.includes(today) ? today : monday
}
