/** Intent: Change instants into local dates and times of one time zone, and back. */

// A date is text such as "2026-12-28", and a time of day is text such as "09:30".

const MINUTES_PER_DAY = 1440

/** Give an instant as the local date and time of a zone. */
function zoned(instant: string, zone: string): Temporal.ZonedDateTime {
  return Temporal.Instant.from(instant).toZonedDateTimeISO(zone)
}

/** Give the local date of an instant. */
export function dateIn(instant: string, zone: string): string {
  return zoned(instant, zone).toPlainDate().toString()
}

/** Give the local time of day of an instant. */
export function timeIn(instant: string, zone: string): string {
  return zoned(instant, zone).toPlainTime().toString({ smallestUnit: "minute" })
}

/** Give the minutes since midnight that the wall clock shows at an instant. */
export function minutesIn(instant: string, zone: string): number {
  const local = zoned(instant, zone)
  return local.hour * 60 + local.minute
}

/** Give the instant of a local date and time, in the text form of the API. */
export function toInstant(date: string, time: string, zone: string): string {
  const local = Temporal.PlainDateTime.from(`${date}T${time}`)
  return local.toZonedDateTime(zone).toInstant().toString()
}

/** Give the whole minutes from one instant to another. */
export function minutesBetween(from: string, to: string): number {
  const milliseconds =
    Temporal.Instant.from(to).epochMilliseconds - Temporal.Instant.from(from).epochMilliseconds
  return Math.round(milliseconds / 60_000)
}

/** Give the instant a number of minutes later, in the text form of the API. */
export function addMinutes(instant: string, minutes: number): string {
  return Temporal.Instant.from(instant).add({ minutes }).toString()
}

/** Give the whole days from one date to another. */
export function daysBetween(from: string, to: string): number {
  return Temporal.PlainDate.from(from).until(to, { largestUnit: "day" }).days
}

/** Tell if a text is a real date in the form "2026-12-28". */
export function isDate(text: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(text)) return false
  try {
    Temporal.PlainDate.from(text)
    return true
  } catch {
    return false
  }
}

/** Move a date by a number of days. */
export function addDays(date: string, days: number): string {
  return Temporal.PlainDate.from(date).add({ days }).toString()
}

/** Give the Monday of the week of a date. */
export function mondayOf(date: string): string {
  return addDays(date, 1 - Temporal.PlainDate.from(date).dayOfWeek)
}

/** Give the seven dates of the week that starts on a Monday. */
export function weekDates(monday: string): string[] {
  return [0, 1, 2, 3, 4, 5, 6].map((days) => addDays(monday, days))
}

/** Tell if a date is a Saturday or a Sunday. */
export function isWeekend(date: string): boolean {
  return Temporal.PlainDate.from(date).dayOfWeek > 5
}

/** Change a time of day into minutes since midnight. */
export function minutesOfTime(time: string): number {
  return Number(time.slice(0, 2)) * 60 + Number(time.slice(3, 5))
}

/** Change minutes into a time of day. Minutes past midnight start again at "00:00". */
export function timeOfMinutes(minutes: number): string {
  const inDay = ((minutes % MINUTES_PER_DAY) + MINUTES_PER_DAY) % MINUTES_PER_DAY
  const hour = String(Math.floor(inDay / 60)).padStart(2, "0")
  return `${hour}:${String(inDay % 60).padStart(2, "0")}`
}

/**
 * Give the part of a meeting inside one local day, as wall clock minutes.
 *
 * Functional: Gives null when no part is inside the day. A part that goes on after midnight
 * ends at 1440.
 * Technical: Compares instants, so days with 23 or 25 hours work. When the clock goes back,
 * the end can be at or before the start.
 */
export function partOnDay(
  startsAt: string,
  endsAt: string,
  date: string,
  zone: string,
): { start: number; end: number } | null {
  const first = dateIn(startsAt, zone)
  // Why: a meeting that ends at midnight has no part on the next day.
  const last = dateIn(Temporal.Instant.from(endsAt).subtract({ seconds: 1 }).toString(), zone)
  if (date < first || date > last) return null
  return {
    start: date === first ? minutesIn(startsAt, zone) : 0,
    end: date === dateIn(endsAt, zone) ? minutesIn(endsAt, zone) : MINUTES_PER_DAY,
  }
}
