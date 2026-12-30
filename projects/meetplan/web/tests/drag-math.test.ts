/** Intent: Check the calculation of moved and resized times. */

import { describe, expect, it } from "vitest"
import { keyTimes, movedTimes, resizedTimes, snap } from "../src/calendar/drag-math"

const KOLKATA = "Asia/Kolkata"
const BERLIN = "Europe/Berlin"
const WEEK = ["2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01"]
/** Tuesday 09:30 to 10:30 in Kolkata. */
const REVIEW = { starts_at: "2026-12-29T04:00:00Z", ends_at: "2026-12-29T05:00:00Z" }

describe("movedTimes", () => {
  it("adds days and minutes to the local start", () => {
    expect(movedTimes(REVIEW, KOLKATA, 2, 105, WEEK)).toEqual({
      startsAt: "2026-12-31T05:45:00Z",
      endsAt: "2026-12-31T06:45:00Z",
    })
    expect(snap(103)).toBe(105)
  })

  it("keeps the start inside a shown day", () => {
    expect(movedTimes(REVIEW, KOLKATA, 0, -1000, WEEK)?.startsAt).toBe("2026-12-28T18:30:00Z")
    expect(movedTimes(REVIEW, KOLKATA, 9, 2000, WEEK)?.startsAt).toBe("2027-01-01T18:15:00Z")
  })

  it("gives nothing for the old place", () => {
    expect(movedTimes(REVIEW, KOLKATA, 0, 0, WEEK)).toBeNull()
  })

  it("keeps the wall clock and the real length over a clock change", () => {
    // Saturday 27 March 2027, 01:30 to 03:30 in Berlin. The next day jumps from 02:00 to 03:00.
    const old = { starts_at: "2027-03-27T00:30:00Z", ends_at: "2027-03-27T02:30:00Z" }

    expect(movedTimes(old, BERLIN, 1, 0, ["2027-03-27", "2027-03-28"])).toEqual({
      startsAt: "2027-03-28T00:30:00Z",
      endsAt: "2027-03-28T02:30:00Z",
    })
  })
})

describe("resizedTimes", () => {
  it("keeps the length between 15 minutes and 12 hours", () => {
    expect(resizedTimes(REVIEW, KOLKATA, -600)?.endsAt).toBe("2026-12-29T04:15:00Z")
    expect(resizedTimes(REVIEW, KOLKATA, 1000)?.endsAt).toBe("2026-12-29T16:00:00Z")
    expect(resizedTimes(REVIEW, KOLKATA, 0)).toBeNull()
  })
})

describe("keyTimes", () => {
  const alt = { altKey: true, shiftKey: false }

  it("knows its shortcuts only", () => {
    expect(keyTimes({ ...alt, key: "Enter" }, REVIEW, KOLKATA, WEEK)).toBeUndefined()
    expect(
      keyTimes({ ...alt, altKey: false, key: "ArrowUp" }, REVIEW, KOLKATA, WEEK),
    ).toBeUndefined()
  })

  it("does not step to a day that is not shown", () => {
    const key = { ...alt, key: "ArrowRight" }

    expect(keyTimes(key, REVIEW, KOLKATA, ["2026-12-29"])).toBeNull()
  })
})
