/** Intent: Check the search for a free time. */

import { act, screen, within } from "@testing-library/react"
import type { UserEvent } from "@testing-library/user-event"
import { beforeEach, describe, expect, it } from "vitest"
import { pass, press, showPage, useFakeWorld } from "./show-page"

const { api } = useFakeWorld()

/** Thursday 15:30 to 16:30 and Friday 10:00 to 11:00 in Kolkata. */
const ANSWER = {
  suggestions: [
    { starts_at: "2026-12-31T10:00:00Z", ends_at: "2026-12-31T11:00:00Z", room_id: 3 },
    { starts_at: "2027-01-01T04:30:00Z", ends_at: "2027-01-01T05:30:00Z", room_id: 2 },
  ],
  people: [
    {
      person_id: 1,
      working: [{ starts_at: "2026-12-31T03:30:00Z", ends_at: "2026-12-31T12:30:00Z" }],
      busy: [
        { starts_at: "2026-12-31T05:30:00Z", ends_at: "2026-12-31T07:00:00Z", title: "Workshop" },
      ],
    },
  ],
}

beforeEach(() => {
  api().freeTimes = ANSWER
})

/** Give the number of searches that were sent. */
function searches(): number {
  return api().calls.filter((call) => call === "POST /api/free-times").length
}

/** Give the dialog that is open. */
function dialog() {
  return within(screen.getByRole("dialog"))
}

/** Open the page and then the search. */
async function openSearch(address = "/") {
  const page = await showPage(address)
  await press(page.user, "Find a time")
  return page
}

/** Choose also Tom. */
async function addTom(user: UserEvent): Promise<void> {
  await user.click(dialog().getByRole("button", { name: /Tom/ }))
  await pass()
}

describe("finding a time", () => {
  it("searches at once, from today to the end of the week", async () => {
    await openSearch()

    expect(api().bodies.at(-1)).toEqual({
      person_ids: [1],
      minutes: 60,
      from_date: "2026-12-30",
      to_date: "2027-01-03",
      time_zone: "Asia/Kolkata",
    })
    expect(dialog().getByRole("img", { name: "Busy 11:00 to 12:30: Workshop" })).toBeVisible()
    expect(dialog().getByText("Works 09:00 to 18:00")).toBeInTheDocument()
  })

  it("lists the times with the room and the local times", async () => {
    const { user } = await openSearch()

    await addTom(user)

    const first = dialog().getByRole("button", { name: /Thu 31 Dec, 15:30 to 16:30/ })
    expect(first).toHaveTextContent("Neem, 4 seats")
    expect(first).toHaveTextContent("Tom 10:00")
  })

  it("moves the rows to the day of the pointed suggestion", async () => {
    const { user } = await openSearch()
    const tab = (name: string) => dialog().getByRole("button", { name })
    expect(tab("Thu 31 Dec")).toHaveAttribute("aria-pressed", "true")

    await user.hover(dialog().getByRole("button", { name: /Fri 1 Jan, 10:00/ }))

    expect(tab("Fri 1 Jan")).toHaveAttribute("aria-pressed", "true")
    expect(dialog().getByTestId("band")).toBeInTheDocument()
  })

  it("shows a refusal at the date field", async () => {
    const { user } = await openSearch()
    api().refuseNextChange({
      status: 422,
      code: "dates.invalid",
      message: "These dates are not valid.",
      details: { to_date: "Choose at most 7 days." },
    })

    await addTom(user)

    expect(dialog().getByLabelText("To day")).toHaveAccessibleDescription("Choose at most 7 days.")
  })

  it("does not search without a person", async () => {
    const { user } = await openSearch()
    const before = searches()

    await user.click(dialog().getByRole("button", { name: /Asha/ }))
    await pass()

    expect(dialog().getByText("Choose at least one person.")).toBeInTheDocument()
    expect(searches()).toBe(before)
  })

  it("gives help when no time fits", async () => {
    api().freeTimes = { suggestions: [], people: [] }

    await openSearch()

    expect(dialog().getByText(/No time fits everyone\. Try a shorter/)).toBeInTheDocument()
  })

  it("closes on back", async () => {
    const { history } = await openSearch()
    expect(history.location.href).toContain("find=1")

    act(() => history.back())
    await pass()

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument()
  })
})

describe("picking a time", () => {
  /** Choose only Tom, and pick the first suggestion, in London. */
  it("opens the filled form, with the viewer added", async () => {
    const { user } = await openSearch("/?person=4")
    await user.click(dialog().getByRole("button", { name: /Tom/ }))
    await user.click(dialog().getByRole("button", { name: /Lena/ }))
    await pass()

    await press(user, /Thu 31 Dec, 10:00 to 11:00/)

    expect(dialog().getByText("New meeting")).toBeInTheDocument()
    expect(dialog().getByLabelText("Title")).toHaveFocus()
    expect(dialog().getByLabelText("Day")).toHaveValue("2026-12-31")
    expect(dialog().getByLabelText("Starts")).toHaveValue("10:00")
    expect(dialog().getByLabelText("Ends")).toHaveValue("11:00")
    expect(dialog().getByLabelText("Room")).toHaveValue("3")
    await user.type(dialog().getByLabelText("Title"), "Pricing")
    await press(user, "Save meeting")
    expect(api().bodies.at(-1)).toMatchObject({
      organiser_id: 4,
      person_ids: [4, 5],
      starts_at: "2026-12-31T10:00:00Z",
    })

    const before = searches()
    await press(user, "Find a time")
    expect(searches()).toBe(before + 1)
  })
})

describe("what a search depends on", () => {
  it("saves a time in the repeated hour with exactly its instants", async () => {
    const times = { starts_at: "2027-10-31T01:30:00Z", ends_at: "2027-10-31T02:30:00Z" }
    api().freeTimes = { suggestions: [{ ...times, room_id: 3 }], people: [] }
    const { user } = await openSearch("/?person=5&week=2027-10-25")
    await press(user, /Sun 31 Oct, 02:30/)

    await user.type(dialog().getByLabelText("Title"), "Night shift")
    await press(user, "Save meeting")

    expect(api().bodies.at(-1)).toMatchObject(times)
  })

  it("asks again after a meeting is saved", async () => {
    const { user } = await showPage("/?person=3&meeting=4")
    const release = api().holdChanges()
    await press(user, "Decline")
    await press(user, "Find a time")
    const before = searches()

    release()
    await pass()

    expect(searches()).toBe(before + 1)
  })
})
