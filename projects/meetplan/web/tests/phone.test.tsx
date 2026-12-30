/** Intent: Check the page on a phone and with the keyboard only. */

import { screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import {
  block,
  column,
  hasBlock,
  pass,
  press,
  showPage,
  useFakeWorld,
  usePhoneScreen,
} from "./show-page"

useFakeWorld()

describe("on a phone", () => {
  it("shows today only, with seven day buttons", async () => {
    usePhoneScreen()
    await showPage()

    expect(column("Wed 30 Dec")).toBeInTheDocument()
    expect(screen.queryByRole("group", { name: "Tue 29 Dec" })).not.toBeInTheDocument()
    expect(screen.getByRole("group", { name: "Day" }).children).toHaveLength(7)
    expect(screen.getByRole("button", { name: "Sat 2 Jan" })).toBeInTheDocument()
    expect(screen.queryByRole("button", { name: "Weekend" })).not.toBeInTheDocument()
  })

  it("shows the picked day, keeps it in the address, and goes back", async () => {
    usePhoneScreen()
    const { user, history } = await showPage()

    await press(user, "Tue 29 Dec, has meetings")

    expect(history.location.search).toContain("day=2026-12-29")
    expect(hasBlock("Design review")).toBe(true)
    expect(hasBlock("Hiring sync")).toBe(false)

    history.back()
    await pass()
    expect(hasBlock("Hiring sync")).toBe(true)
  })

  it("starts another week at its Monday", async () => {
    usePhoneScreen()
    const { user } = await showPage("/?day=2026-12-29")

    await press(user, "Next week")

    expect(column("Mon 4 Jan")).toBeInTheDocument()
  })
})

describe("the open meeting on a phone", () => {
  it("is a sheet at the bottom, and the message moves to the top", async () => {
    usePhoneScreen()
    const { user } = await showPage("/?meeting=7")
    const sheet = screen.getByRole("region", { name: "Meeting details" }).parentElement
    expect(sheet).toHaveClass("fixed", "bottom-0", "max-h-[60dvh]", "overflow-y-auto")

    await press(user, "Edit")
    await press(user, "Save meeting")

    expect(screen.getByRole("status").parentElement).toHaveClass("top-3")
    await press(user, "Close meeting")
    expect(screen.getByRole("status").parentElement).toHaveClass("bottom-5")
  })

  it("is in the side panel on a wide screen", async () => {
    await showPage("/?meeting=7")

    const panel = screen.getByRole("region", { name: "Meeting details" }).parentElement
    expect(panel).not.toHaveClass("fixed")
  })
})

describe("with the keyboard only", () => {
  it("opens a meeting with Enter and closes the dialog with Escape", async () => {
    const { user } = await showPage()
    block("Design review").focus()

    await user.keyboard("{Enter}")
    await pass()
    screen.getByRole("button", { name: "Edit" }).focus()
    await user.keyboard("{Enter}")
    await pass()
    expect(screen.getByRole("dialog", { name: "Edit meeting" })).toBeInTheDocument()
    await user.keyboard("{Escape}")
    await pass()

    expect(screen.getByRole("button", { name: "Edit" })).toHaveFocus()
  })

  it("reaches the controls of the top bar in order", async () => {
    const { user } = await showPage()

    for (const name of [
      "Today",
      "Previous week",
      "Next week",
      "Weekend",
      "Search",
      "Find a time",
      "New meeting",
    ]) {
      await user.tab()
      expect(screen.getByRole("button", { name })).toHaveFocus()
    }
    await user.tab()
    expect(screen.getByRole("combobox", { name: "View as" })).toHaveFocus()
    await user.tab()
    expect(screen.getByRole("button", { name: "Switch to dark theme" })).toHaveFocus()
  })
})
