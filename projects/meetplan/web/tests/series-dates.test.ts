/** Intent: Check the dates of a repeat. */

import { describe, expect, it } from "vitest"
import { countText, repeatDates, rhythmText } from "../src/series/dates"
import type { RepeatValues } from "../src/series/dates"

const WEEKLY: RepeatValues = { date: "2027-03-21", repeat: "weekly", weekDays: [], until: "" }

describe("repeatDates", () => {
  it("goes on over a clock change", () => {
    const dates = repeatDates({ ...WEEKLY, until: "2027-04-04" })

    expect(dates).toEqual(["2027-03-21", "2027-03-28", "2027-04-04"])
  })

  it("counts 29 February", () => {
    const values: RepeatValues = { ...WEEKLY, date: "2028-02-28", repeat: "weekday" }

    expect(repeatDates({ ...values, until: "2028-03-01" })).toEqual([
      "2028-02-28",
      "2028-02-29",
      "2028-03-01",
    ])
  })

  it("has no dates before the day or more than a year on", () => {
    expect(countText({ ...WEEKLY, until: "2027-03-01" })).toBeNull()
    expect(countText({ ...WEEKLY, until: "9999-01-01" })).toBeNull()
  })

  it("names the rhythm", () => {
    expect(rhythmText([0, 2])).toBe("Every week on Mon, Wed")
    expect(rhythmText([0, 1, 2, 3, 4])).toBe("Every weekday")
  })
})
