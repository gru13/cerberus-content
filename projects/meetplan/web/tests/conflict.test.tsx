/** Intent: Check saving and deleting a meeting that somebody else changed meanwhile. */

import { screen, within } from "@testing-library/react"
import type { UserEvent } from "@testing-library/user-event"
import { describe, expect, it } from "vitest"
import { pass, press, showPage, useFakeWorld } from "./show-page"

const { api } = useFakeWorld()

/** Give the input with this label. */
function input(label: string): HTMLElement {
  return within(screen.getByRole("dialog")).getByLabelText(label)
}

/** Change the design review as somebody else would: later, in the Studio, with Tom. */
function changeElsewhere(): void {
  const meeting = api().named("Design review")
  meeting.version = 4
  meeting.starts_at = "2026-12-29T08:30:00Z"
  meeting.ends_at = "2026-12-29T09:30:00Z"
  meeting.room_id = 2
  meeting.invitations.push({ person_id: 4, answer: "waiting" })
}

/** Edit the note, let somebody else change the meeting, and save. */
async function saveTooLate(): Promise<UserEvent> {
  api().named("Design review").version = 3
  const { user } = await showPage("/?meeting=4")
  await press(user, "Edit")
  await user.clear(input("Note"))
  await user.type(input("Note"), "My own note.")
  changeElsewhere()
  await press(user, "Save meeting")
  return user
}

describe("an old form", () => {
  it("says what is different, and keeps what was typed", async () => {
    await saveTooLate()

    const box = within(screen.getByRole("dialog")).getByRole("alert")
    expect(box).toHaveTextContent("Somebody changed this meeting while you were editing.")
    expect(box).toHaveTextContent("Time: 09:30 to 10:30 is now 14:00 to 15:00")
    expect(box).toHaveTextContent("Room: Banyan is now Studio")
    expect(box).toHaveTextContent("People: added Tom")
    expect(input("Note")).toHaveValue("My own note.")
    expect(input("Starts")).toHaveValue("09:30")
  })

  it("fills the form with the newer meeting", async () => {
    const user = await saveTooLate()

    await press(user, "Use the newer meeting")

    expect(input("Starts")).toHaveValue("14:00")
    expect(input("Note")).toHaveValue("Notes for Design review.")
    expect(input("Room")).toHaveValue("2")
    await press(user, "Save meeting")
    expect(api().bodies.at(-1)).toMatchObject({
      version: 4,
      starts_at: "2026-12-29T08:30:00Z",
      person_ids: [2, 1, 3, 4],
    })
  })

  it("keeps my changes and sends them with the newer version", async () => {
    const user = await saveTooLate()

    await press(user, "Keep my changes")
    expect(within(screen.getByRole("dialog")).queryByRole("alert")).not.toBeInTheDocument()
    expect(input("Note")).toHaveValue("My own note.")
    await press(user, "Save meeting")

    expect(api().bodies.at(-1)).toMatchObject({
      version: 4,
      note: "My own note.",
      starts_at: "2026-12-29T04:00:00Z",
      room_id: 1,
    })
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument()
  })

  it("says that the meeting was deleted, and only Cancel helps", async () => {
    const { user } = await showPage("/?meeting=4")
    await press(user, "Edit")
    api().meetings = api().meetings.filter((one) => one.id !== 4)

    await press(user, "Save meeting")

    const dialog = within(screen.getByRole("dialog"))
    expect(dialog.getByRole("alert")).toHaveTextContent("was deleted while you were editing")
    expect(dialog.getByRole("button", { name: "Save meeting" })).toBeDisabled()
    expect(dialog.getByRole("button", { name: "Cancel" })).toBeEnabled()
  })
})

describe("an old delete", () => {
  it("shows what is different first, then deletes the newer version", async () => {
    api().named("Design review").version = 3
    const { user } = await showPage("/?meeting=4")
    await press(user, "Delete")
    changeElsewhere()

    await press(user, "Delete meeting")

    const box = within(screen.getByRole("dialog")).getByRole("alert")
    expect(box).toHaveTextContent("Room: Banyan is now Studio")
    await press(user, "Delete meeting")
    await pass()
    expect(api().calls).toContain("DELETE /api/meetings/4?version=3")
    expect(api().calls).toContain("DELETE /api/meetings/4?version=4")
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument()
  })
})
