/** Intent: Check the search for meetings. */

import { screen, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { describe, expect, it, vi } from "vitest"
import { markParts } from "../src/search/marks"
import { pass, press, showPage, useFakeWorld } from "./show-page"

const { api } = useFakeWorld()

/** Give the dialog that is open. */
function dialog() {
  return within(screen.getByRole("dialog"))
}

/** Give the searches that were sent. */
function searches(): string[] {
  return api().calls.filter((call) => call.startsWith("GET /api/search"))
}

/** Open the page and then the search. */
async function openSearch(address = "/") {
  const page = await showPage(address)
  await press(page.user, "Search")
  return page
}

describe("searching", () => {
  it("opens with the slash key, but not from a field", async () => {
    const { user } = await showPage()
    await user.type(screen.getByRole("combobox", { name: "View as" }), "/")
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument()
    screen.getByRole("button", { name: "Today" }).focus()

    await user.keyboard("/")
    await pass()

    expect(dialog().getByLabelText("Search words")).toHaveFocus()
    expect(searches()).toEqual(["GET /api/search?when=upcoming"])
  })

  it("waits until the typing stops", async () => {
    const { user } = await openSearch()

    await user.type(dialog().getByLabelText("Search words"), "demo")
    expect(searches()).toHaveLength(1)
    await pass(300)

    expect(searches().slice(1)).toEqual(["GET /api/search?text=demo&when=upcoming"])
    expect(dialog().getByText("demo", { selector: "mark" })).toBeInTheDocument()
  })

  it("sends one search for a word typed with pauses", async () => {
    await openSearch()
    const slow = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })

    for (const key of "demo") {
      await slow.keyboard(key)
      await pass(30)
    }
    await pass(300)

    expect(searches().slice(1)).toEqual(["GET /api/search?text=demo&when=upcoming"])
  })

  it("sends the filters", async () => {
    const { user } = await openSearch()

    await user.selectOptions(dialog().getByLabelText("Person"), "3")
    await user.selectOptions(dialog().getByLabelText("Room"), "online")
    await press(user, "Past")

    expect(searches().at(-1)).toBe("GET /api/search?person=3&room=online&when=past")
  })

  it("groups by the day of the viewer", async () => {
    const meeting = api().named("Sprint demo")
    meeting.starts_at = "2026-12-31T20:00:00Z"
    meeting.ends_at = "2026-12-31T21:00:00Z"

    await openSearch()

    const day = dialog().getByRole("region", { name: "1 Jan 2027" })
    expect(day).toHaveTextContent("Sprint demo")
    expect(day).toHaveTextContent("01:30 to 02:30")
  })

  it("says when there are more, and offers to clear when there are none", async () => {
    api().more = true
    const { user } = await openSearch()
    expect(dialog().getByText("Showing the first 50.")).toBeInTheDocument()
    api().more = false
    await user.type(dialog().getByLabelText("Search words"), "nothing at all")
    await pass(300)

    await press(user, "Clear filters")

    expect(dialog().getByLabelText("Search words")).toHaveValue("")
    expect(dialog().getAllByRole("region").length).toBeGreaterThan(0)
  })

  it("opens a result in its week, also when the viewer is not invited", async () => {
    const meeting = api().named("Sprint demo")
    meeting.starts_at = "2027-01-07T05:00:00Z"
    meeting.ends_at = "2027-01-07T06:00:00Z"
    meeting.invitations = [{ person_id: 4, answer: "accepted" }]
    const { user, history } = await openSearch()

    await press(user, /Sprint demo/)

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument()
    expect(history.location.href).toContain("week=2027-01-04")
    const details = screen.getByRole("region", { name: "Meeting details" })
    expect(details).toHaveTextContent("Sprint demo")
    expect(details).toHaveTextContent("Thu 7 Jan")
  })
})

describe("markParts", () => {
  it("marks every word, and takes signs as letters", () => {
    const parts = markParts("A (b) a", ["a", "(b)"])

    expect(parts.filter((part) => part.match).map((part) => part.text)).toEqual(["A", "(b)", "a"])
  })
})
