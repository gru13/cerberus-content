/** Intent: Check the checks and refusals of the meeting form. */

import { fireEvent, screen, within } from "@testing-library/react"
import type { UserEvent } from "@testing-library/user-event"
import { describe, expect, it } from "vitest"
import { pass, press, showPage, useFakeWorld } from "./show-page"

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

describe("checks", () => {
  it("asks for a title and a fitting length before it sends", async () => {
    const { user } = await showPage()
    await press(user, "New meeting")
    await set("Ends", "11:05")

    await press(user, "Save meeting")

    expect(input("Title")).toHaveAccessibleDescription("Enter a title.")
    expect(input("Ends")).toHaveAccessibleDescription("A meeting lasts at least 15 minutes.")
    expect(api().bodies).toEqual([])

    await user.type(input("Title"), "Short")
    await set("Ends", "23:30")
    await press(user, "Save meeting")
    expect(input("Ends")).toHaveAccessibleDescription("A meeting lasts at most 12 hours.")

    await set("Ends", "12:00")
    await press(user, "Save meeting")
    expect(api().bodies).toHaveLength(1)
  })

  it("says that somebody changed the meeting, and reads the newer one", async () => {
    const { user } = await showPage("/?meeting=4")
    await press(user, "Edit")
    const meeting = api().named("Design review")
    meeting.version = 2
    meeting.note = "A newer note."

    await press(user, "Save meeting")

    expect(within(dialog()).getByRole("alert")).toHaveTextContent("Somebody changed this")
    await press(user, "Cancel")
    expect(screen.getByRole("region", { name: "Meeting details" })).toHaveTextContent(
      "A newer note.",
    )
  })
})

/** Fill a new meeting in this room, and let the API refuse the save. */
async function saveRefused(room: string, code: string, reason: string): Promise<UserEvent> {
  const { user } = await showPage()
  await press(user, "New meeting")
  await user.type(input("Title"), "Garden talk")
  await user.selectOptions(input("Room"), room)
  api().refuseNextChange({
    status: 409,
    code,
    message: "The room does not fit.",
    details: { room_id: reason },
  })
  await press(user, "Save meeting")
  return user
}

describe("a refused save", () => {
  it("keeps the values, and says the reason once, beside the room", async () => {
    await saveRefused("Banyan, 8 seats", "room.taken", "Banyan is taken.")

    expect(within(dialog()).getAllByRole("alert")).toHaveLength(1)
    expect(input("Room")).toHaveAccessibleDescription("Banyan is taken.")
    expect(dialog()).not.toHaveTextContent("The room does not fit.")
    expect(input("Title")).toHaveValue("Garden talk")
    expect(input("Room")).toHaveValue("1")
    expect(api().calls.filter((call) => call.includes("/api/weeks/"))).toHaveLength(2)
  })

  it("leaves the reason out when the live hint already says that the room is taken", async () => {
    await saveRefused("Studio, 12 seats, taken", "room.taken", "Studio is taken by a meeting.")

    expect(dialog()).toHaveTextContent('Studio is taken from 10:00 to 11:30 by "Budget')
    expect(dialog()).not.toHaveTextContent("Studio is taken by a meeting.")
    expect(within(dialog()).queryByRole("alert")).not.toBeInTheDocument()
  })

  it("leaves the reason out when the live hint already counts the seats", async () => {
    const user = await saveRefused("Banyan, 8 seats", "room.too_small", "Too few seats.")
    for (const name of [/Meera/, /Ravi/, /Tom/, /Lena/]) {
      await user.click(within(dialog()).getByRole("button", { name }))
    }
    await user.selectOptions(input("Room"), "Neem, 4 seats, taken")
    await pass()

    expect(dialog()).toHaveTextContent("Neem has 4 seats, but 5 people are invited.")
    expect(dialog()).not.toHaveTextContent("Too few seats.")
  })

  it("keeps a reason that the live hint does not say", async () => {
    await saveRefused("Studio, 12 seats, taken", "room.too_small", "Too few seats.")

    expect(input("Room")).toHaveAccessibleDescription("Too few seats.")
  })

  it("shows other reasons, with the message, above the buttons", async () => {
    const { user } = await showPage()
    await press(user, "New meeting")
    await user.type(input("Title"), "Garden talk")
    api().refuseNextChange({
      status: 422,
      code: "person.unknown",
      message: "A person is not known.",
      details: { organiser_id: "There is no such person." },
    })

    await press(user, "Save meeting")

    const alert = within(dialog()).getByRole("alert")
    expect(alert).toHaveTextContent("A person is not known.")
    expect(alert).toHaveTextContent("There is no such person.")
  })
})
