/** Intent: Check the week calendar: what it shows, and what it says when reading fails. */

import { screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import { block, column, hasBlock, pass, press, showPage, useFakeWorld } from "./show-page"
import { teamMeetings } from "./team"

const { api } = useFakeWorld()

/** Give the heading with the week range. */
function range(): string {
  return screen.getByRole("heading", { level: 2, name: /\d{4}$/ }).textContent
}

describe("the first week", () => {
  it("shows every meeting of the first person, in Kolkata times", async () => {
    await showPage()

    expect(range()).toBe("28 December 2026 to 3 January 2027")
    expect(screen.getByRole("combobox", { name: "View as" })).toHaveDisplayValue("Asha, Kolkata")
    for (const meeting of teamMeetings()) expect(hasBlock(meeting.title)).toBe(true)
    expect(api().calls).toContain("GET /api/weeks/2026-12-28?person=1&tz=Asia%2FKolkata")
  })

  it("names each block with day, time, room, and my answer", async () => {
    await showPage()

    expect(block("Design review")).toHaveAccessibleName(
      "Design review, Tue 29 Dec, 09:30 to 10:30, Banyan",
    )
    expect(block("Hiring sync")).toHaveAccessibleName(/Neem, waiting for your answer$/)
    expect(block("Office move")).toHaveAccessibleName(/Studio, you declined$/)
    expect(block("Customer call")).toHaveAccessibleName(/Online$/)
    expect(column("Tue 29 Dec")).toContainElement(block("Design review"))
  })

  it("shows waiting with a dashed border and declined struck through", async () => {
    await showPage()

    expect(block("Hiring sync")).toHaveClass("border-dashed", "room-neem")
    expect(block("Office move")).toHaveClass("opacity-50")
    expect(screen.getByText("Office move")).toHaveClass("line-through")
    expect(block("Customer call")).toHaveClass("room-online")
  })

  it("places a block by its time, and puts meetings at one time side by side", async () => {
    await showPage()

    expect(block("Monday planning")).toHaveStyle({ top: "560px", height: "56px" })
    expect(block("Budget for next year").style.width).toBe("calc(50% - 4px)")
    expect(block("Hiring sync").style.left).toBe("calc(50% + 2px)")
  })

  it("marks today and the current time, which moves with the clock", async () => {
    await showPage()

    expect(document.querySelector('[aria-current="date"]')).toHaveTextContent("Wed30")
    expect(column("Wed 30 Dec")).toContainElement(screen.getByTestId("now-line"))
    expect(screen.getByTestId("now-line")).toHaveStyle({ top: "560px" })

    await pass(30 * 60_000)

    expect(screen.getByTestId("now-line")).toHaveStyle({ top: "588px" })
  })

  it("shows five days, and seven with the Weekend button", async () => {
    const { user } = await showPage()
    expect(screen.queryByRole("group", { name: "Sat 2 Jan" })).not.toBeInTheDocument()

    await press(user, "Weekend")

    expect(column("Sat 2 Jan")).toBeInTheDocument()
    expect(column("Sun 3 Jan")).toBeInTheDocument()
    expect(screen.getByRole("button", { name: "Weekend" })).toHaveAttribute("aria-pressed", "true")
  })

  it("shows the weekend by itself when a meeting is there", async () => {
    const meeting = api().named("Monday planning")
    meeting.starts_at = "2027-01-02T04:30:00Z"
    meeting.ends_at = "2027-01-02T05:30:00Z"

    await showPage()

    expect(column("Sat 2 Jan")).toContainElement(block("Monday planning"))
    expect(screen.getByRole("button", { name: "Weekend" })).toBeDisabled()
  })

  it("centres the one line of a half hour block", async () => {
    await showPage()

    expect(block("Asha and Meera")).toHaveClass("justify-center")
    expect(block("Design review")).toHaveClass("justify-start")
  })

  it("draws a meeting past midnight on both days", async () => {
    const meeting = api().named("Monday planning")
    meeting.starts_at = "2026-12-28T17:30:00Z"
    meeting.ends_at = "2026-12-28T19:30:00Z"

    await showPage()

    const parts = screen.getAllByRole("button", { name: /^Monday planning,/ })
    expect(column("Mon 28 Dec")).toContainElement(parts[0]!)
    expect(column("Tue 29 Dec")).toContainElement(parts[1]!)
  })
})

describe("reading that fails", () => {
  it("says why, and recovers when the API is back", async () => {
    api().down = true
    await showPage()
    expect(screen.getByRole("alert")).toHaveTextContent("The API cannot be reached.")

    api().down = false
    await pass(3100)
    await pass()

    expect(screen.queryByRole("alert")).not.toBeInTheDocument()
    expect(hasBlock("Design review")).toBe(true)
  })

  it("keeps the frame and shows the reason when only the week fails", async () => {
    const { user } = await showPage()
    api().down = true

    await press(user, "Next week")

    expect(screen.getByRole("alert")).toHaveTextContent("The API cannot be reached.")
    expect(column("Mon 4 Jan")).toBeInTheDocument()
  })
})
