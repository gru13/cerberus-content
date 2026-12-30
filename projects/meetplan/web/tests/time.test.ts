/** Intent: Check the time conversions and the time texts. */

import { describe, expect, it } from "vitest"
import {
  dateIn,
  isDate,
  mondayOf,
  partOnDay,
  timeIn,
  timeOfMinutes,
  toInstant,
} from "../src/time/convert"
import { cityName, dayText, weekRangeText, whenText } from "../src/time/text"

const KOLKATA = "Asia/Kolkata"
const LONDON = "Europe/London"
const BERLIN = "Europe/Berlin"

describe("texts", () => {
  it("writes a day, and the week with two years only over New Year", () => {
    expect(dayText("2026-12-28")).toBe("Mon 28 Dec")
    expect(weekRangeText("2026-12-28")).toBe("28 December 2026 to 3 January 2027")
    expect(weekRangeText("2027-01-04")).toBe("4 to 10 January 2027")
    expect(weekRangeText("2027-03-29")).toBe("29 March to 4 April 2027")
  })

  it("writes the time of a meeting in the zone of the viewer", () => {
    const start = "2026-12-29T04:00:00Z"
    const end = "2026-12-29T05:00:00Z"

    expect(whenText(start, end, KOLKATA)).toBe("Tue 29 Dec, 09:30 to 10:30")
    expect(whenText(start, end, LONDON)).toBe("Tue 29 Dec, 04:00 to 05:00")
  })

  it("names the second day only when the meeting goes past midnight", () => {
    const late = "2026-12-29T17:30:00Z"

    expect(whenText(late, "2026-12-29T18:30:00Z", KOLKATA)).toBe("Tue 29 Dec, 23:00 to 00:00")
    expect(whenText(late, "2026-12-29T19:30:00Z", KOLKATA)).toBe(
      "Tue 29 Dec, 23:00 to Wed 30 Dec, 01:00",
    )
  })

  it("takes the city from a zone", () => {
    expect(cityName(KOLKATA)).toBe("Kolkata")
    expect(cityName("America/Argentina/Buenos_Aires")).toBe("Buenos Aires")
  })
})

describe("conversions", () => {
  it("changes a local time into the text of the API and back", () => {
    expect(toInstant("2026-12-28", "10:00", KOLKATA)).toBe("2026-12-28T04:30:00Z")
    expect(dateIn("2026-12-28T20:00:00Z", KOLKATA)).toBe("2026-12-29")
    expect(timeIn("2026-12-28T04:30:00Z", BERLIN)).toBe("05:30")
    expect(timeOfMinutes(1500)).toBe("01:00")
  })

  it("knows real dates and finds the Monday", () => {
    expect(isDate("2027-02-29")).toBe(false)
    expect(isDate("tomorrow")).toBe(false)
    expect(mondayOf("2027-01-03")).toBe("2026-12-28")
    expect(mondayOf("2026-12-28")).toBe("2026-12-28")
  })

  it("splits a meeting at local midnight", () => {
    const start = "2026-12-29T17:30:00Z"
    const end = "2026-12-29T19:30:00Z"

    expect(partOnDay(start, end, "2026-12-29", KOLKATA)).toEqual({ start: 1380, end: 1440 })
    expect(partOnDay(start, end, "2026-12-30", KOLKATA)).toEqual({ start: 0, end: 60 })
    expect(partOnDay(start, end, "2026-12-31", KOLKATA)).toBeNull()
    expect(partOnDay(start, end, "2026-12-30", LONDON)).toBeNull()
  })

  it("gives a meeting that ends at midnight no part on the next day", () => {
    const end = "2026-12-29T18:30:00Z"

    expect(partOnDay("2026-12-29T17:30:00Z", end, "2026-12-30", KOLKATA)).toBeNull()
  })

  it("follows the wall clock on the day with 23 hours", () => {
    // Berlin jumps from 02:00 to 03:00 on 28 March 2027.
    const part = partOnDay("2027-03-28T00:30:00Z", "2027-03-28T01:30:00Z", "2027-03-28", BERLIN)

    expect(part).toEqual({ start: 90, end: 210 })
  })

  it("follows the wall clock on the day with 25 hours", () => {
    // Berlin goes from 03:00 back to 02:00 on 25 October 2026.
    const part = partOnDay("2026-10-25T00:30:00Z", "2026-10-25T01:00:00Z", "2026-10-25", BERLIN)
    const morning = toInstant("2026-10-25", "09:00", BERLIN)

    expect(part).toEqual({ start: 150, end: 120 })
    expect(morning).toBe("2026-10-25T08:00:00Z")
  })
})
