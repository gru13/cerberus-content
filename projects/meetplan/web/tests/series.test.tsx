/** Intent: Check creating, changing, and deleting repeating meetings. */

import { screen, within } from "@testing-library/react"
import type { UserEvent } from "@testing-library/user-event"
import { describe, expect, it } from "vitest"
import { at, drag, useColumnPlaces } from "./drag-tools"
import { block, pass, press, showPage, useFakeWorld } from "./show-page"

const { api } = useFakeWorld()
useColumnPlaces()

/** Give the dialog that is open. */
function dialog() {
  return within(screen.getByRole("dialog"))
}

/** Make the design review a date of the repeat, at version 3. */
function repeating(): void {
  Object.assign(api().named("Design review"), { series_id: 1, version: 3 })
}

/** Open a new meeting on Wednesday 30 December and give it a title. */
async function newMeeting(): Promise<UserEvent> {
  const { user } = await showPage()
  await press(user, "New meeting")
  await user.type(dialog().getByLabelText("Title"), "Standup")
  return user
}

/** Open the form of the design review. */
async function edit(): Promise<UserEvent> {
  repeating()
  const { user } = await showPage("/?meeting=4")
  await press(user, "Edit")
  return user
}

describe("repeat in the form", () => {
  it("counts the meetings and sends the days and the last date", async () => {
    const user = await newMeeting()

    await user.selectOptions(dialog().getByLabelText("Repeat"), "weekly")
    expect(dialog().getByRole("button", { name: "Wednesday" })).toBeDisabled()
    expect(dialog().getByText("9 meetings, Wed 30 Dec to Wed 24 Feb")).toBeInTheDocument()
    await press(user, "Friday")
    await press(user, "Save meeting")

    expect(api().calls).toContain("POST /api/series")
    expect(api().bodies.at(-1)).toMatchObject({ days: [2, 4], last_date: "2027-02-24" })
    expect(block("Standup")).toHaveAccessibleName(/repeats$/)
  })

  it("does not send every weekday for a day at the weekend", async () => {
    const user = await newMeeting()
    await user.clear(dialog().getByLabelText("Day"))
    await user.type(dialog().getByLabelText("Day"), "2027-01-02")

    await user.selectOptions(dialog().getByLabelText("Repeat"), "weekday")
    await press(user, "Save meeting")

    expect(dialog().getByLabelText("Repeat")).toHaveAccessibleDescription(/at the weekend/)
    expect(api().bodies).toEqual([])
  })

  it("keeps the day of the meeting out of the days when the day changes", async () => {
    const user = await newMeeting()
    await user.selectOptions(dialog().getByLabelText("Repeat"), "weekly")
    await press(user, "Monday")
    await user.clear(dialog().getByLabelText("Day"))
    await user.type(dialog().getByLabelText("Day"), "2026-12-31")

    expect(dialog().getByRole("button", { name: "Monday" })).toHaveAttribute("aria-pressed", "true")
    expect(dialog().getByRole("button", { name: "Thursday" })).toHaveAttribute(
      "aria-pressed",
      "true",
    )
    expect(dialog().getByRole("button", { name: "Wednesday" })).toHaveAttribute(
      "aria-pressed",
      "false",
    )
  })

  it("lists the dates on which the room is taken", async () => {
    const user = await newMeeting()
    await user.selectOptions(dialog().getByLabelText("Repeat"), "weekly")
    api().refuseNextChange({
      status: 409,
      code: "series.room_taken",
      message: "The room is taken on some of the dates.",
      details: { room_id: "Banyan is taken on 2 dates.", dates: "2027-01-04, 2027-01-11" },
    })

    await press(user, "Save meeting")

    const text = "Banyan is taken on 2 dates: Mon 4 Jan, Mon 11 Jan"
    expect(dialog().getByText(text)).toBeInTheDocument()
  })
})

describe("a meeting of a repeat", () => {
  it("says how it repeats and that it was changed on its own", async () => {
    repeating()
    api().named("Design review").changed_alone = true

    await showPage("/?meeting=4")

    const details = screen.getByRole("region", { name: "Meeting details" })
    expect(details).toHaveTextContent("Every week on Mon until 15 Feb 2027")
    expect(details).toHaveTextContent("Changed on its own")
  })

  it.each([
    ["Only this meeting", "PUT /api/meetings/4"],
    ["This and the later ones", "PUT /api/series/1"],
  ])("asks on save: %s", async (answer, call) => {
    const user = await edit()
    await press(user, "Save meeting")
    expect(api().bodies).toEqual([])

    await press(user, answer)

    expect(api().calls).toContain(call)
    expect(api().bodies.at(-1)).toMatchObject({ version: 3 })
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument()
  })

  it("offers only this meeting when the day changed", async () => {
    const user = await edit()
    await user.clear(dialog().getByLabelText("Day"))
    await user.type(dialog().getByLabelText("Day"), "2026-12-30")

    await press(user, "Save meeting")

    expect(dialog().getByText(/The day changed, so only this/)).toBeInTheDocument()
    expect(dialog().queryByRole("button", { name: /later ones/ })).not.toBeInTheDocument()
  })

  it("shows a newer version also for a change of the later ones", async () => {
    const user = await edit()
    api().named("Design review").version = 5
    await press(user, "Save meeting")
    await press(user, "This and the later ones")

    await press(user, "Keep my changes")
    await press(user, "Save meeting")
    await press(user, "This and the later ones")

    expect(api().bodies.at(-1)).toMatchObject({ version: 5, meeting_id: 4 })
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument()
  })

  it.each([
    ["Only this meeting", "DELETE /api/meetings/4?version=3"],
    ["This and the later ones", "DELETE /api/series/1?meeting_id=4&version=3"],
  ])("asks on delete: %s", async (answer, call) => {
    repeating()
    const { user } = await showPage("/?meeting=4")
    await press(user, "Delete")

    await press(user, answer)

    expect(api().calls).toContain(call)
  })

  it("moves only this meeting by a drag, and says so", async () => {
    repeating()
    await showPage()

    await drag("Design review", at(1, "09:45"), at(1, "11:15"))
    await pass()

    expect(api().calls).toContain("PUT /api/meetings/4")
    expect(screen.getByRole("status")).toHaveTextContent("Only this meeting moved.")
  })
})
