/** Intent: Check the side panel: the room filter, the details, and deleting. */

import { screen, within } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import { block, hasBlock, pass, press, showPage, useFakeWorld } from "./show-page"

const { api } = useFakeWorld()

/** Give the details of the open meeting. */
function details(): HTMLElement {
  return screen.getByRole("region", { name: "Meeting details" })
}

/** Give the text of each line in the list of people. */
function invited(): (string | null)[] {
  const list = within(details()).getByRole("list", { name: "People" })
  return within(list)
    .getAllByRole("listitem")
    .map((line) => line.textContent)
}

describe("the room filter", () => {
  it("lists the rooms with their seats, all shown", async () => {
    await showPage()

    const rooms = within(screen.getByRole("region", { name: "Rooms" })).getAllByRole("button")
    expect(rooms.map((room) => room.textContent)).toEqual([
      "Banyan8 seats",
      "Studio12 seats",
      "Neem4 seats",
      "Onlineno room",
    ])
    for (const room of rooms) expect(room).toHaveAttribute("aria-pressed", "true")
  })

  it("hides and shows the meetings of one room, also online", async () => {
    const { user } = await showPage()

    await press(user, /^Banyan/)
    await press(user, /^Online/)

    expect(hasBlock("Design review")).toBe(false)
    expect(hasBlock("Customer call")).toBe(false)
    expect(hasBlock("Release check")).toBe(true)

    await press(user, /^Banyan/)
    expect(hasBlock("Design review")).toBe(true)
  })
})

describe("the details", () => {
  it("hint until a meeting is opened", async () => {
    await showPage()

    expect(screen.getByText("Click a meeting to see who is coming.")).toBeInTheDocument()
  })

  it("show time, room, note, and everybody with the answer", async () => {
    const { user, history } = await showPage()

    await press(user, /^Sprint demo,/)

    expect(history.location.search).toContain("meeting=12")
    expect(details()).toHaveTextContent("Thu 31 Dec, 16:00 to 17:00")
    expect(details()).toHaveTextContent("Studio")
    expect(details()).toHaveTextContent("Notes for Sprint demo.")
    expect(invited()).toEqual([
      "AAshaorganiser",
      "MMeeraaccepted",
      "RRaviaccepted",
      "TTomaccepted",
      "LLenawaiting",
    ])
  })

  it("close with the close button, and the back button opens them again", async () => {
    const { user, history } = await showPage()
    await press(user, /^Design review,/)

    await press(user, "Close meeting")
    expect(screen.queryByRole("region", { name: "Meeting details" })).not.toBeInTheDocument()

    history.back()
    await pass()
    expect(details()).toHaveTextContent("Design review")
  })

  it("open from a link for a meeting of another week", async () => {
    await showPage("/?week=2027-01-11&meeting=4")

    expect(hasBlock("Design review")).toBe(false)
    expect(details()).toHaveTextContent("Tue 29 Dec, 09:30 to 10:30")
  })

  it("say that a meeting no longer exists, and offer to close", async () => {
    const { user, history } = await showPage("/?meeting=999")
    expect(screen.getByText("This meeting no longer exists.")).toBeInTheDocument()

    await press(user, "Close")

    expect(history.location.search).not.toContain("meeting")
  })
})

describe("deleting", () => {
  it("asks first, and Cancel keeps the meeting", async () => {
    const { user } = await showPage("/?meeting=4")

    await press(user, "Delete")
    const dialog = screen.getByRole("dialog", { name: 'Delete "Design review"?' })
    await user.click(within(dialog).getByRole("button", { name: "Cancel" }))
    await pass()

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument()
    expect(api().calls.some((call) => call.startsWith("DELETE"))).toBe(false)
  })

  it("deletes with the version, asks for the week again, and says so", async () => {
    api().named("Design review").version = 3
    const { user, history } = await showPage("/?meeting=4")
    await press(user, "Delete")
    const before = api().calls.length

    await press(user, "Delete meeting")

    const calls = api().calls.slice(before)
    expect(calls[0]).toBe("DELETE /api/meetings/4?version=3")
    expect(calls.some((call) => call.startsWith("GET /api/weeks/"))).toBe(true)
    expect(calls).not.toContain("GET /api/meetings/4")
    expect(hasBlock("Design review")).toBe(false)
    expect(history.location.search).not.toContain("meeting")
    expect(screen.getByText("Meeting deleted.")).toBeInTheDocument()
    expect(screen.getByRole("complementary")).toHaveFocus()

    await pass(5000)
    expect(screen.queryByText("Meeting deleted.")).not.toBeInTheDocument()
  })

  it("shows a refusal in the dialog, and works with the newer version", async () => {
    const { user } = await showPage("/?meeting=4")
    await press(user, "Delete")
    api().named("Design review").version = 2

    await press(user, "Delete meeting")
    expect(within(screen.getByRole("dialog")).getByRole("alert")).toHaveTextContent(
      "Somebody changed this meeting in the meantime.",
    )

    await press(user, "Delete meeting")
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument()
    expect(block("Monday planning")).toBeInTheDocument()
    expect(hasBlock("Design review")).toBe(false)
  })
})
