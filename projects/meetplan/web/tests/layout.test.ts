/** Intent: Check where the blocks of one day are drawn. */

import { describe, expect, it } from "vitest"
import { MINUTES_MIN, placeBlocks } from "../src/calendar/layout"
import type { Placed, Span } from "../src/calendar/layout"

/** Give the column and the column count of each block, by id. */
function columns(spans: Span[]): Record<number, string> {
  const places = placeBlocks(spans).map((block) => [
    block.id,
    `${block.column + 1}/${block.columns}`,
  ])
  return Object.fromEntries(places)
}

/** Tell if two blocks cover each other. */
function covers(one: Placed, two: Placed): boolean {
  return one.column === two.column && one.top < two.bottom && two.top < one.bottom
}

describe("placeBlocks", () => {
  it("gives touching blocks the full width", () => {
    const spans = [
      { id: 1, start: 600, end: 660 },
      { id: 2, start: 660, end: 720 },
    ]

    expect(columns(spans)).toEqual({ 1: "1/1", 2: "1/1" })
  })

  it("gives the full width to a block that starts where a group ends", () => {
    const spans = [
      { id: 1, start: 600, end: 660 },
      { id: 2, start: 600, end: 660 },
      { id: 3, start: 660, end: 720 },
    ]

    expect(columns(spans)).toEqual({ 1: "1/2", 2: "2/2", 3: "1/1" })
  })

  it("puts three blocks at one time side by side, the longest first", () => {
    const spans = [
      { id: 1, start: 600, end: 630 },
      { id: 2, start: 600, end: 720 },
      { id: 3, start: 600, end: 660 },
    ]

    expect(columns(spans)).toEqual({ 2: "1/3", 3: "2/3", 1: "3/3" })
  })

  it("shares one width in a chain, and uses a free column again", () => {
    const spans = [
      { id: 1, start: 600, end: 660 },
      { id: 2, start: 630, end: 720 },
      { id: 3, start: 690, end: 750 },
    ]

    expect(columns(spans)).toEqual({ 1: "1/2", 2: "2/2", 3: "1/2" })
  })

  it("keeps the least height, and then blocks do not cover each other", () => {
    const spans = [
      { id: 1, start: 600, end: 615 },
      { id: 2, start: 615, end: 630 },
    ]
    const [first, second] = placeBlocks(spans)

    expect(first!.bottom - first!.top).toBeCloseTo(MINUTES_MIN)
    expect(covers(first!, second!)).toBe(false)
    expect(columns(spans)).toEqual({ 1: "1/2", 2: "2/2" })
  })

  it("keeps a late block inside the day, and a backward part gets the least height", () => {
    const [late] = placeBlocks([{ id: 1, start: 1435, end: 1440 }])
    const [backward] = placeBlocks([{ id: 2, start: 150, end: 120 }])

    expect(late!.bottom).toBeCloseTo(1440)
    expect(backward!.bottom - backward!.top).toBeCloseTo(MINUTES_MIN)
  })
})
