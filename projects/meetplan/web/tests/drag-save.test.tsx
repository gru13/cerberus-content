/** Intent: Check what shows while a dragged meeting is saved, and after a refusal. */

import { screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import { at, drag, hold, preview, useColumnPlaces } from "./drag-tools"
import { block, pass, press, showPage, useFakeWorld } from "./show-page"

const { api } = useFakeWorld()
useColumnPlaces()

/** Drag the design review from 09:30 to 11:00 on its day. */
function later(): Promise<void> {
  return drag("Design review", at(1, "09:45"), at(1, "11:15"))
}

describe("saving a move", () => {
  it("shows the new place and asks everyone again before the API answers", async () => {
    await showPage("/?meeting=4")
    api().holdChanges()

    await later()

    expect(block("Design review")).toHaveAccessibleName(/11:00 to 12:00/)
    const details = screen.getByRole("region", { name: "Meeting details" })
    expect(details).toHaveTextContent("Tue 29 Dec, 11:00 to 12:00")
    expect(details).toHaveTextContent("Raviwaiting")
    expect(details).toHaveTextContent("Meeraorganiser")
  })

  it("cannot be dragged again while it is on its way", async () => {
    await showPage()
    const release = api().holdChanges()
    await later()
    expect(block("Design review")).toHaveAttribute("aria-busy", "true")

    hold(block("Design review"), at(1, "11:15"), at(2, "15:00"))

    expect(preview()).not.toBeInTheDocument()
    release()
    await pass()
    expect(block("Design review")).toHaveAttribute("aria-busy", "false")
  })

  it("brings the old meeting back on a refusal, with the reason", async () => {
    await showPage("/?meeting=4")
    api().refuseNextChange({
      status: 409,
      code: "room.taken",
      message: "The room is taken.",
      details: { room_id: 'Banyan is taken by "Workshop" at this time.' },
    })

    await later()

    expect(block("Design review")).toHaveAccessibleName(/09:30 to 10:30/)
    expect(screen.getByRole("region", { name: "Meeting details" })).toHaveTextContent(
      "Raviaccepted",
    )
    const message = 'Design review went back. Banyan is taken by "Workshop" at this time.'
    expect(screen.getByRole("alert")).toHaveTextContent(message)
    await pass(7000)
    expect(screen.getByRole("alert")).toBeInTheDocument()
    await pass(1500)
    expect(screen.queryByRole("alert")).not.toBeInTheDocument()
  })

  it("shows the newer meeting when somebody else changed it, and says so", async () => {
    await showPage()
    const meeting = api().named("Design review")
    meeting.version = 5
    meeting.starts_at = "2026-12-29T08:30:00Z"
    meeting.ends_at = "2026-12-29T09:30:00Z"

    await later()

    expect(block("Design review")).toHaveAccessibleName(/14:00 to 15:00/)
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Design review went back. Somebody changed it in the meantime.",
    )
  })

  it("holds back Edit and Delete, and after a refusal edits the stored version", async () => {
    api().named("Design review").version = 3
    const { user } = await showPage("/?meeting=4")
    const release = api().holdChanges()
    api().refuseNextChange({ status: 409, code: "room.taken", message: "The room is taken." })

    await later()

    expect(screen.getByRole("button", { name: "Edit" })).toBeDisabled()
    expect(screen.getByRole("button", { name: "Delete" })).toBeDisabled()
    release()
    await pass()
    expect(screen.getByRole("button", { name: "Delete" })).toBeEnabled()
    await press(user, "Edit")
    await press(user, "Save meeting")
    expect(api().bodies.at(-1)).toMatchObject({ version: 3 })
  })
})
