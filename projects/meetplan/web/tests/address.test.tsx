/** Intent: Check how the address chooses the week and the person. */

import { screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import { block, hasBlock, pass, press, showPage, useFakeWorld } from "./show-page"

const { api } = useFakeWorld()

/** Give the heading with the week range. */
function range(): string {
  return screen.getByRole("heading", { level: 2, name: /\d{4}$/ }).textContent
}

describe("moving with the address", () => {
  it("goes to the next and previous week, and Today comes back", async () => {
    const { user, history } = await showPage()

    await press(user, "Next week")
    expect(range()).toBe("4 to 10 January 2027")
    expect(history.location.search).toContain("week=2027-01-04")
    expect(hasBlock("Design review")).toBe(false)

    await press(user, "Previous week")
    await press(user, "Previous week")
    expect(range()).toBe("21 to 27 December 2026")

    await press(user, "Today")
    expect(range()).toBe("28 December 2026 to 3 January 2027")
    expect(hasBlock("Design review")).toBe(true)
  })

  it("the back button returns to the week before", async () => {
    const { user, history } = await showPage()
    await press(user, "Next week")

    history.back()
    await pass()

    expect(range()).toBe("28 December 2026 to 3 January 2027")
  })

  it("loads the week, the person, and the meeting that the address names", async () => {
    await showPage("/?week=2026-12-30&person=3&meeting=4")

    expect(range()).toBe("28 December 2026 to 3 January 2027")
    expect(screen.getByRole("combobox", { name: "View as" })).toHaveDisplayValue("Ravi, Kolkata")
    expect(block("Design review")).toHaveAttribute("aria-pressed", "true")
    expect(hasBlock("Release check")).toBe(false)
  })

  it("falls back when the address has wrong values", async () => {
    await showPage("/?week=2027-02-30&person=99&meeting=abc&day=never")

    expect(range()).toBe("28 December 2026 to 3 January 2027")
    expect(screen.getByRole("combobox", { name: "View as" })).toHaveDisplayValue("Asha, Kolkata")
    expect(hasBlock("Design review")).toBe(true)
  })

  it("shows the times of Tom in London, 5:30 earlier", async () => {
    const { user, history } = await showPage()

    await user.selectOptions(screen.getByRole("combobox", { name: "View as" }), "Tom, London")
    await pass()

    expect(block("Customer call")).toHaveAccessibleName(/Tue 29 Dec, 09:30 to 10:30/)
    expect(block("Release check")).toHaveAccessibleName(/Mon 28 Dec, 09:00 to 10:00/)
    expect(hasBlock("Design review")).toBe(false)
    expect(screen.getByTestId("now-line")).toHaveStyle({ top: "252px" })
    expect(history.location.search).toContain("person=4")
    expect(api().calls).toContain("GET /api/weeks/2026-12-28?person=4&tz=Europe%2FLondon")
  })

  it("keeps the week when another person is picked", async () => {
    const { user } = await showPage("/?week=2027-01-11")

    await user.selectOptions(screen.getByRole("combobox", { name: "View as" }), "Meera, Kolkata")
    await pass()

    expect(range()).toBe("11 to 17 January 2027")
  })

  it("writes the shown person and week into the address, without a new entry", async () => {
    const { history } = await showPage()

    expect(history.location.search).toBe("?week=2026-12-28&person=1")
    expect(history.length).toBe(1)
  })

  it("corrects an unknown person and a date that is no Monday", async () => {
    const { history } = await showPage("/?person=99&week=2027-01-13")

    expect(history.location.search).toContain("person=1")
    expect(history.location.search).toContain("week=2027-01-11")
    expect(history.length).toBe(1)
  })

  it("uses the Berlin clock for Lena", async () => {
    await showPage("/?person=5")

    expect(block("Plan the first quarter")).toHaveAccessibleName(/Fri 1 Jan, 10:00 to 11:00/)
  })
})
