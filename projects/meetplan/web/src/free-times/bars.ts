/** Intent: Place times on the bar of one local day. */

import { addDays, minutesBetween, toInstant } from "@/time/convert"

/** A stretch of time, in the form of the API. */
export type Interval = { starts_at: string; ends_at: string }

/** Where a part sits on a bar, both in percent of its width. */
export type BarPart = { left: number; width: number }

/** Give the time that a bar shows: a whole local day, or 06:00 to 22:00 of it. */
export function barWindow(date: string, zone: string, short: boolean): Interval {
  if (short) {
    return {
      starts_at: toInstant(date, "06:00", zone),
      ends_at: toInstant(date, "22:00", zone),
    }
  }
  return {
    starts_at: toInstant(date, "00:00", zone),
    ends_at: toInstant(addDays(date, 1), "00:00", zone),
  }
}

/** Give the place of an instant on a bar, in percent. It can be outside of 0 to 100. */
export function barPosition(instant: string, window: Interval): number {
  const length = minutesBetween(window.starts_at, window.ends_at)
  return (minutesBetween(window.starts_at, instant) / length) * 100
}

/**
 * Give the part of a time on a bar.
 *
 * Functional: A time is cut at both ends of the bar. Gives null when no part is on it.
 * Technical: Counts real minutes, so a day with 23 or 25 hours is right.
 */
export function barPart(time: Interval, window: Interval): BarPart | null {
  const left = Math.max(barPosition(time.starts_at, window), 0)
  const right = Math.min(barPosition(time.ends_at, window), 100)
  return right > left ? { left, width: right - left } : null
}
