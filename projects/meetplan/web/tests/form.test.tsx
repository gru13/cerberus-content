/** Intent: Check creating and changing a meeting with the form. */

import { fireEvent, screen, within } from "@testing-library/react"
import type { UserEvent } from "@testing-library/user-event"
import { describe, expect, it } from "vitest"
import { block, column, pass, press, showPage, useFakeWorld } from "./show-page"

const { api } = useFakeWorld()

/** Give the open dialog. */
function dialog(): HTMLElement {
  return screen.getByRole("dialog")
}

/** Give the input with this label in the dialog. */
function input(label: string): HTMLElement {
  return within(dialog()).getByLabelText(label)
}

/** Put a value into a date or time input, which a person picks and does not type. */
async function set(label: string, value: string): Promise<void> {
  fireEvent.change(input(label), { target: { value } })
  await pass()
}

/** Give the values of the day and the times. */
function times(): string[] {
  return ["Day", "Starts", "Ends"].map((label) => (input(label) as HTMLInputElement).value)
}

/** Press on a free place of a day, this many pixels below midnight. */
async function pressPlace(user: UserEvent, day: string, pixels: number): Promise<void> {
  await user.pointer({ keys: "[MouseLeft]", target: column(day), coords: { clientY: pixels } })
  await pass()
}

describe("starting a new meeting", () => {
  it("from a free place takes its day and half hour, for one hour", async () => {
    const { user } = await showPage()

    await pressPlace(user, "Thu 31 Dec", 13 * 56 + 40)

    expect(screen.getByRole("dialog", { name: "New meeting" })).toBeInTheDocument()
    expect(times()).toEqual(["2026-12-31", "13:30", "14:30"])
  })

  it("from the button takes the next full hour of today", async () => {
    const { user } = await showPage()

    await press(user, "New meeting")

    expect(times()).toEqual(["2026-12-30", "11:00", "12:00"])
    expect(input("Title")).toHaveFocus()
  })

  it("from the button in another week takes Monday 09:00", async () => {
    const { user } = await showPage("/?week=2027-01-11")

    await press(user, "New meeting")

    expect(times()).toEqual(["2027-01-11", "09:00", "10:00"])
  })

  it("has the viewer as organiser, who cannot be taken away", async () => {
    const { user } = await showPage("/?person=3")

    await press(user, "New meeting")

    const ravi = within(dialog()).getByRole("button", { name: /Ravi/ })
    expect(ravi).toBeDisabled()
    expect(ravi).toHaveAttribute("aria-pressed", "true")
    expect(ravi).toHaveTextContent("organiser")
  })
})

describe("saving", () => {
  it("sends the instants, opens the meeting, asks again, and says so", async () => {
    const { user, history } = await showPage()
    await press(user, "New meeting")
    await user.type(input("Title"), "Garden talk")
    await set("Starts", "13:00")
    await user.selectOptions(input("Room"), "Neem, 4 seats")
    await user.click(within(dialog()).getByRole("button", { name: /Meera/ }))
    await user.type(input("Note"), "Bring seeds.")
    const before = api().calls.length

    await press(user, "Save meeting")

    expect(api().bodies).toEqual([
      {
        title: "Garden talk",
        note: "Bring seeds.",
        organiser_id: 1,
        room_id: 3,
        starts_at: "2026-12-30T07:30:00Z",
        ends_at: "2026-12-30T08:30:00Z",
        person_ids: [1, 2],
      },
    ])
    expect(api().calls.slice(before)).toContain(
      "GET /api/weeks/2026-12-28?person=1&tz=Asia%2FKolkata",
    )
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument()
    expect(block("Garden talk")).toHaveAttribute("aria-pressed", "true")
    expect(history.location.search).toContain("meeting=15")
    expect(screen.getByText("Meeting saved.")).toBeInTheDocument()
    expect(screen.getByRole("complementary")).toHaveFocus()
  })

  it("goes to the week and the day of the saved meeting", async () => {
    const { user, history } = await showPage()
    await press(user, "New meeting")
    await user.type(input("Title"), "Kick off")
    await set("Day", "2027-01-13")

    await press(user, "Save meeting")

    expect(history.location.search).toContain("week=2027-01-11")
    expect(history.location.search).toContain("day=2027-01-13")
    expect(column("Wed 13 Jan")).toContainElement(block("Kick off"))
  })

  it("an edit sends the version, and unchanged times stay the same instants", async () => {
    api().named("Release check").version = 3
    const { user } = await showPage("/?person=4&meeting=2")
    await press(user, "Edit")
    expect(screen.getByRole("dialog", { name: "Edit meeting" })).toBeInTheDocument()
    expect(times()).toEqual(["2026-12-28", "09:00", "10:00"])

    await user.clear(input("Title"))
    await user.type(input("Title"), "Release talk")
    await press(user, "Save meeting")

    expect(api().calls).toContain("PUT /api/meetings/2")
    expect(api().bodies[0]).toMatchObject({
      version: 3,
      title: "Release talk",
      starts_at: "2026-12-28T09:00:00Z",
      ends_at: "2026-12-28T10:00:00Z",
    })
    expect(api().named("Release talk").version).toBe(4)
    expect(block("Release talk")).toBeInTheDocument()
  })

  it("Cancel and Escape close without a change", async () => {
    const { user } = await showPage()
    await press(user, "New meeting")
    await press(user, "Cancel")
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument()

    await press(user, "New meeting")
    await user.keyboard("{Escape}")
    await pass()

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument()
    expect(screen.getByRole("button", { name: "New meeting" })).toHaveFocus()
    expect(api().bodies).toEqual([])
  })
})

describe("the times", () => {
  it("move together, and say the zone", async () => {
    const { user } = await showPage("/?person=4")
    await press(user, "New meeting")
    await set("Starts", "14:00")
    await set("Ends", "14:45")

    await set("Starts", "16:00")

    expect(times().slice(1)).toEqual(["16:00", "16:45"])
    expect(dialog()).toHaveTextContent("Times are in London time.")
    expect(dialog()).not.toHaveTextContent("Ends the next day")
  })

  it("an end before the start means the next day", async () => {
    const { user } = await showPage()
    await press(user, "New meeting")
    await user.type(input("Title"), "Night shift")
    await set("Starts", "23:00")
    await set("Ends", "01:00")
    expect(dialog()).toHaveTextContent("Ends the next day.")

    await press(user, "Save meeting")

    expect(api().bodies[0]).toMatchObject({
      starts_at: "2026-12-30T17:30:00Z",
      ends_at: "2026-12-30T19:30:00Z",
    })
  })
})
