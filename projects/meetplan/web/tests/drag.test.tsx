/** Intent: Check moving and resizing blocks with the pointer. */

import { fireEvent, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import { at, drag, hold, preview, release, useColumnPlaces } from "./drag-tools"
import { block, column, pass, showPage, useFakeWorld } from "./show-page"

const { api } = useFakeWorld()
useColumnPlaces()

/** Give the changes that were sent. */
function changes(): string[] {
  return api().calls.filter((call) => !call.startsWith("GET"))
}

describe("moving", () => {
  it("moves in a day, in steps of 15 minutes, and says so", async () => {
    api().named("Design review").version = 3
    await showPage()

    await drag("Design review", at(1, "09:45"), at(1, "11:28"))

    expect(changes()).toEqual(["PUT /api/meetings/4"])
    expect(api().bodies[0]).toEqual({
      title: "Design review",
      note: "Notes for Design review.",
      room_id: 1,
      starts_at: "2026-12-29T05:45:00Z",
      ends_at: "2026-12-29T06:45:00Z",
      person_ids: [2, 1, 3],
      version: 3,
    })
    expect(screen.getByRole("status")).toHaveTextContent(
      '"Design review" is now on Tue 29 Dec, 11:15 to 12:15. Everyone is asked again.',
    )
    expect(screen.queryByRole("region", { name: "Meeting details" })).not.toBeInTheDocument()
  })

  it("follows the pointer to another day, with the new times", async () => {
    await showPage()
    const target = block("Design review")

    hold(target, at(1, "09:45"), at(3, "13:45"))

    expect(column("Thu 31 Dec")).toContainElement(preview())
    expect(preview()).toHaveTextContent("13:30 to 14:30")
    await release(target, at(3, "13:45"))
    expect(column("Thu 31 Dec")).toContainElement(block("Design review"))
    expect(preview()).not.toBeInTheDocument()
  })

  it("takes a move of less than 5 pixels as a click", async () => {
    await showPage()
    const from = at(1, "09:45")

    await drag("Design review", from, { ...from, clientY: from.clientY + 4 })

    expect(changes()).toEqual([])
    expect(screen.getByRole("region", { name: "Meeting details" })).toBeInTheDocument()
  })

  it.each(["Escape", "lost pointer"])("puts the block back on %s", async (way) => {
    await showPage()
    const target = block("Design review")
    hold(target, at(1, "09:45"), at(2, "12:00"))

    if (way === "Escape") fireEvent.keyDown(window, { key: "Escape" })
    else fireEvent.pointerCancel(window, { pointerId: 1 })
    await pass(0)

    expect(preview()).not.toBeInTheDocument()
    await release(target, at(2, "12:00"))
    expect(changes()).toEqual([])
    expect(column("Tue 29 Dec")).toContainElement(block("Design review"))
  })

  it("sends nothing for a drop at the old place", async () => {
    await showPage()
    const target = block("Design review")
    hold(target, at(1, "09:45"), at(2, "12:00"))
    fireEvent.pointerMove(window, { pointerId: 1, ...at(1, "09:48") })

    await release(target, at(1, "09:48"))

    expect(changes()).toEqual([])
    expect(screen.queryByRole("region", { name: "Meeting details" })).not.toBeInTheDocument()
  })

  it("starts with a finger only after a long press", async () => {
    await showPage()
    const target = block("Design review")

    hold(target, at(1, "09:45"), at(1, "11:00"), "touch")
    await pass(500)
    expect(preview()).not.toBeInTheDocument()

    fireEvent.pointerDown(target, { pointerId: 1, pointerType: "touch", ...at(1, "09:45") })
    await pass(400)
    fireEvent.pointerMove(window, { pointerId: 1, ...at(1, "11:00") })

    expect(preview()).toHaveTextContent("10:45 to 11:45")
    expect(fireEvent.touchMove(target)).toBe(false)
  })

  it("uses the clock of the viewer in London", async () => {
    await showPage("/?person=4")

    await drag("Release check", at(0, "09:30"), at(0, "10:30"))

    expect(api().bodies[0]).toMatchObject({
      starts_at: "2026-12-28T10:00:00Z",
      ends_at: "2026-12-28T11:00:00Z",
    })
  })

  it("moves a meeting past midnight by its second part", async () => {
    const meeting = api().named("Monday planning")
    meeting.starts_at = "2026-12-28T17:30:00Z"
    meeting.ends_at = "2026-12-28T19:30:00Z"
    await showPage()
    const second = screen.getAllByRole("button", { name: /^Monday planning,/ })[1]!

    hold(second, at(1, "00:15"), at(2, "00:15"))
    await release(second, at(2, "00:15"))

    expect(api().bodies[0]).toMatchObject({
      starts_at: "2026-12-29T17:30:00Z",
      ends_at: "2026-12-29T19:30:00Z",
    })
  })
})

describe("resizing", () => {
  /** Give the grip at the lower edge of a block. */
  function grip(title: string): HTMLElement {
    return block(title).querySelector<HTMLElement>('[data-testid="grip"]')!
  }

  it("pulls the end, in steps of 15 minutes", async () => {
    await showPage()
    const handle = grip("Design review")

    hold(handle, at(1, "10:30"), at(1, "11:35"))
    await release(handle, at(1, "11:35"))

    expect(api().bodies[0]).toMatchObject({
      starts_at: "2026-12-29T04:00:00Z",
      ends_at: "2026-12-29T06:00:00Z",
    })
  })

  it("keeps at least 15 minutes", async () => {
    await showPage()
    const handle = grip("Design review")

    hold(handle, at(1, "10:30"), at(1, "07:00"))

    expect(preview()).toHaveTextContent("09:30 to 09:45")
  })
})
