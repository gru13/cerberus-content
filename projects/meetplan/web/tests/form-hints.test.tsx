/** Intent: Check the hints of the form about the chosen time. */

import { screen, within } from "@testing-library/react"
import type { UserEvent } from "@testing-library/user-event"
import { describe, expect, it } from "vitest"
import { column, pass, press, showPage, useFakeWorld } from "./show-page"

const { api } = useFakeWorld()

/** Give the open dialog. */
function dialog(): HTMLElement {
  return screen.getByRole("dialog")
}

/** Give the input with this label in the dialog. */
function input(label: string): HTMLElement {
  return within(dialog()).getByLabelText(label)
}

/** Press on a free place of a day, this many pixels below midnight. */
async function pressPlace(user: UserEvent, day: string, pixels: number): Promise<void> {
  await user.pointer({ keys: "[MouseLeft]", target: column(day), coords: { clientY: pixels } })
  await pass()
}

describe("hints for the chosen time", () => {
  it("names the meeting in a taken room and the free rooms", async () => {
    const { user } = await showPage()
    await pressPlace(user, "Thu 31 Dec", 11 * 56)

    await user.selectOptions(input("Room"), "Studio, 12 seats, taken")

    expect(dialog()).toHaveTextContent(
      'Studio is taken from 11:00 to 12:30 by "Workshop: error messages". ' +
        "Free then: Banyan, Neem.",
    )
  })

  it("says when it cannot check, and still lets the person save", async () => {
    const { user } = await showPage()
    api().down = true

    await press(user, "New meeting")

    expect(dialog()).toHaveTextContent("Cannot check who is free. The API cannot be reached.")
    expect(within(dialog()).getByRole("button", { name: "Save meeting" })).toBeEnabled()
  })

  it("does not count the meeting that is edited", async () => {
    const { user } = await showPage("/?meeting=4")

    await press(user, "Edit")

    expect(dialog()).not.toHaveTextContent("is taken")
  })

  it("says when the room has too few seats", async () => {
    const { user } = await showPage("/?meeting=12")
    await press(user, "Edit")

    await user.selectOptions(input("Room"), "Neem, 4 seats")

    expect(dialog()).toHaveTextContent("Neem has 4 seats, but 5 people are invited.")
  })

  it("warns about another meeting of a person, but not of one who declined", async () => {
    const { user } = await showPage()
    await pressPlace(user, "Thu 31 Dec", 9 * 56)

    await user.click(within(dialog()).getByRole("button", { name: /Ravi/ }))
    await pass()

    expect(dialog()).toHaveTextContent('Ravi is also in "Office move" from 09:00 to 09:45.')
    expect(dialog()).toHaveTextContent("You can still save.")
    expect(dialog()).not.toHaveTextContent("Asha is also")
  })
})
