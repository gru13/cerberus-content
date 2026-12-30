/** Intent: Check the places of times on the bar of a day. */

import { describe, expect, it } from "vitest"
import { barPart, barWindow } from "../src/free-times/bars"
import { localTimes } from "../src/free-times/local-times"
import { firstSearch, searchedDates } from "../src/free-times/search"
import { PEOPLE } from "./team"

const BERLIN = "Europe/Berlin"

/** Give the time from 12:00 to 18:00 UTC of a date. */
function afternoon(date: string) {
  return { starts_at: `${date}T12:00:00Z`, ends_at: `${date}T18:00:00Z` }
}

describe("barPart", () => {
  const day = barWindow("2026-12-31", "Asia/Kolkata", false)

  it("gives the left and the width in percent of the day", () => {
    const time = { starts_at: "2026-12-31T00:30:00Z", ends_at: "2026-12-31T06:30:00Z" }

    expect(barPart(time, day)).toEqual({ left: 25, width: 25 })
  })

  it("cuts a time at midnight, and leaves out a time of another day", () => {
    const late = { starts_at: "2026-12-31T12:30:00Z", ends_at: "2027-01-01T00:30:00Z" }

    expect(barPart(late, day)).toEqual({ left: 75, width: 25 })
    expect(barPart(afternoon("2027-01-02"), day)).toBeNull()
  })

  it.each([
    ["2027-03-28", 23],
    ["2027-10-31", 25],
  ])("counts the real hours of %s", (date, hours) => {
    const part = barPart(afternoon(date), barWindow(date, BERLIN, false))!

    expect(part.width).toBeCloseTo((6 / hours) * 100)
  })
})

describe("localTimes", () => {
  it("names other zones only, with the weekday when the date differs", () => {
    const text = localTimes("2026-12-30T20:00:00Z", PEOPLE, "Asia/Kolkata")

    expect(text).toBe("Tom Wed 20:00, Lena Wed 21:00")
  })
})

describe("firstSearch", () => {
  it.each([
    ["2026-12-28", "2026-12-30", "2027-01-03"],
    ["2026-12-14", "2026-12-30", "2027-01-03"],
    ["2027-01-11", "2027-01-11", "2027-01-17"],
  ])("searches the days for the week of %s", (monday, from, to) => {
    expect(firstSearch(1, monday, "2026-12-30")).toMatchObject({ from, to, minutes: 60 })
  })

  it("has no dates to show for more than 7 days", () => {
    const search = { people: [1], minutes: 60, from: "2026-12-01", to: "2026-12-30" }

    expect(searchedDates(search)).toEqual([])
  })
})
