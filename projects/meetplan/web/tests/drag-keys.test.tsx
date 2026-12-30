/** Intent: Check moving and resizing a block with the keyboard. */

import type { UserEvent } from "@testing-library/user-event"
import { describe, expect, it } from "vitest"
import { block, column, pass, showPage, useFakeWorld } from "./show-page"

const { api } = useFakeWorld()

/** Press keys with the focus on the block of a meeting. */
async function type(user: UserEvent, title: string, keys: string): Promise<void> {
  block(title).focus()
  await user.keyboard(keys)
  await pass()
}

describe("the keyboard", () => {
  it("moves by 15 minutes with Alt and up or down", async () => {
    const { user } = await showPage()

    await type(user, "Design review", "{Alt>}{ArrowDown}{/Alt}")
    expect(block("Design review")).toHaveAccessibleName(/09:45 to 10:45/)

    await type(user, "Design review", "{Alt>}{ArrowUp}{/Alt}")
    expect(block("Design review")).toHaveAccessibleName(/09:30 to 10:30/)
  })

  it("changes the length with Alt, Shift, and down", async () => {
    const { user } = await showPage()

    await type(user, "Design review", "{Alt>}{Shift>}{ArrowDown}{/Shift}{/Alt}")

    expect(block("Design review")).toHaveAccessibleName(/09:30 to 10:45/)
  })

  it("moves by a day, and the focus goes with the block", async () => {
    const { user } = await showPage()

    await type(user, "Design review", "{Alt>}{ArrowRight}{/Alt}")

    expect(column("Wed 30 Dec")).toContainElement(block("Design review"))
    expect(block("Design review")).toHaveFocus()
  })

  it("keeps the focus when a refusal brings the block back", async () => {
    const { user } = await showPage()
    api().refuseNextChange({ status: 409, code: "room.taken", message: "The room is taken." })

    await type(user, "Design review", "{Alt>}{ArrowRight}{/Alt}")

    expect(column("Tue 29 Dec")).toContainElement(block("Design review"))
    expect(block("Design review")).toHaveFocus()
  })

  it("stays on the shown days", async () => {
    const { user } = await showPage()

    await type(user, "Monday planning", "{Alt>}{ArrowLeft}{/Alt}")

    expect(api().bodies).toEqual([])
    expect(column("Mon 28 Dec")).toContainElement(block("Monday planning"))
  })

  it("names the keys on the block and in the details", async () => {
    await showPage("/?meeting=4")

    expect(block("Design review")).toHaveAttribute(
      "aria-keyshortcuts",
      expect.stringContaining("Alt+ArrowUp"),
    )
    expect(block("Design review")).toHaveAccessibleDescription(/Alt with the arrow keys/)
    expect(document.body).toHaveTextContent("Keyboard: Alt+arrows move")
  })
})
