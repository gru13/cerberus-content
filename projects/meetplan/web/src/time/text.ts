/** Intent: Write dates, times, and zones as the text on the screen. */

import { addDays, dateIn, timeIn } from "@/time/convert"

const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
]

/** Give the short name of the weekday, such as "Mon". */
export function weekdayText(date: string): string {
  return (WEEKDAYS[Temporal.PlainDate.from(date).dayOfWeek - 1] ?? "").slice(0, 3)
}

/** Give a day as "Mon 28 Dec". */
export function dayText(date: string): string {
  const { day, month } = Temporal.PlainDate.from(date)
  return `${weekdayText(date)} ${day} ${(MONTHS[month - 1] ?? "").slice(0, 3)}`
}

/** Give a date as "15 Feb 2027". */
export function dateText(date: string): string {
  const { day, month, year } = Temporal.PlainDate.from(date)
  return `${day} ${(MONTHS[month - 1] ?? "").slice(0, 3)} ${year}`
}

/** Give a week as "4 to 10 January 2027", with both years when it goes over New Year. */
export function weekRangeText(monday: string): string {
  const first = Temporal.PlainDate.from(monday)
  const last = Temporal.PlainDate.from(addDays(monday, 6))
  const firstMonth = first.month === last.month ? "" : ` ${MONTHS[first.month - 1]}`
  const firstYear = first.year === last.year ? "" : ` ${first.year}`
  const end = `${last.day} ${MONTHS[last.month - 1]} ${last.year}`
  return `${first.day}${firstMonth}${firstYear} to ${end}`
}

/** Give the times of a meeting as "10:00 to 11:00". */
export function timeRangeText(startsAt: string, endsAt: string, zone: string): string {
  return `${timeIn(startsAt, zone)} to ${timeIn(endsAt, zone)}`
}

/** Give the day and times of a meeting, with the second day when it goes past midnight. */
export function whenText(startsAt: string, endsAt: string, zone: string): string {
  const first = dateIn(startsAt, zone)
  const last = dateIn(endsAt, zone)
  const endsAtMidnight = timeIn(endsAt, zone) === "00:00" && last === addDays(first, 1)
  if (first === last || endsAtMidnight) {
    return `${dayText(first)}, ${timeRangeText(startsAt, endsAt, zone)}`
  }
  const start = `${dayText(first)}, ${timeIn(startsAt, zone)}`
  return `${start} to ${dayText(last)}, ${timeIn(endsAt, zone)}`
}

/** Give the city of a time zone, such as "Buenos Aires". */
export function cityName(zone: string): string {
  return (zone.split("/").at(-1) ?? zone).replaceAll("_", " ")
}
