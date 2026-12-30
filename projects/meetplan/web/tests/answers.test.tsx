/** Intent: Check accepting and declining in the details. */

import { screen, within } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import { block, press, showPage, useFakeWorld } from "./show-page"

const { api } = useFakeWorld()

/** Give one of the two answer buttons. */
function choice(name: "Accept" | "Decline"): HTMLElement {
  const group = screen.getByRole("group", { name: "Your answer" })
  return within(group).getByRole("button", { name })
}

describe("answering", () => {
  it("is not offered to the organiser or to a person who is not invited", async () => {
    await showPage("/?person=2&meeting=4")
    expect(screen.queryByRole("group", { name: "Your answer" })).not.toBeInTheDocument()
  })

  it("sends the shown version, and shows the answer at once", async () => {
    api().named("Design review").version = 3
    const { user } = await showPage("/?person=3&meeting=4")
    expect(choice("Accept")).toHaveAttribute("aria-pressed", "true")
    api().holdChanges()

    await press(user, "Decline")

    expect(choice("Decline")).toHaveAttribute("aria-pressed", "true")
    expect(block("Design review")).toHaveAccessibleName(/you declined$/)
    expect(api().calls).toContain("PUT /api/meetings/4/answer")
    expect(api().bodies).toEqual([{ person_id: 3, answer: "declined", version: 3 }])
  })

  it("starts with neither button pressed for a waiting meeting", async () => {
    const { user } = await showPage("/?person=5&meeting=12")
    expect(choice("Accept")).toHaveAttribute("aria-pressed", "false")
    expect(choice("Decline")).toHaveAttribute("aria-pressed", "false")

    await press(user, "Accept")

    expect(choice("Accept")).toHaveAttribute("aria-pressed", "true")
    expect(block("Sprint demo")).not.toHaveClass("border-dashed")
  })

  it("goes back on a refusal, with the reason in red", async () => {
    const { user } = await showPage("/?person=5&meeting=12")
    api().refuseNextChange({
      status: 409,
      code: "room.too_small",
      message: "The room does not have enough seats.",
      details: { room_id: "Studio has 4 seats, but 5 people are invited." },
    })

    await press(user, "Accept")

    expect(choice("Accept")).toHaveAttribute("aria-pressed", "false")
    expect(screen.getByRole("alert")).toHaveTextContent("Studio has 4 seats")
    expect(block("Sprint demo")).toHaveClass("border-dashed")
  })
})
