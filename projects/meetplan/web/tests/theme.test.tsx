/** Intent: Check the first theme of the page, and the button that switches it. */

import { screen } from "@testing-library/react"
import { readFileSync } from "node:fs"
import { afterEach, describe, expect, it, vi } from "vitest"
import { press, showPage, useFakeWorld } from "./show-page"

const SCRIPT = /<script>([\s\S]*?)<\/script>/.exec(readFileSync("index.html", "utf8"))![1]!
const root = document.documentElement

/** Give a storage that holds these values. */
function storage(values: Record<string, string> = {}) {
  return {
    getItem: (key: string) => values[key] ?? null,
    setItem: (key: string, value: string) => {
      values[key] = value
    },
  }
}

/** A storage that the browser refuses. */
const REFUSED = {
  getItem: (): string => {
    throw new Error("refused")
  },
  setItem: (): void => {
    throw new Error("refused")
  },
}

/** Run the script of index.html on a computer with this theme. */
function load(computerDark: boolean, store: object = storage()): void {
  vi.stubGlobal("localStorage", store)
  vi.stubGlobal("matchMedia", () => ({ matches: computerDark }))
  new Function(SCRIPT)()
}

/** Expect the page to be in this theme. */
function expectTheme(theme: "dark" | "light"): void {
  expect(root.classList.contains("dark")).toBe(theme === "dark")
  expect(root.style.colorScheme).toBe(theme)
}

afterEach(() => {
  root.classList.remove("dark")
  root.style.colorScheme = ""
  vi.unstubAllGlobals()
})

describe("the first theme", () => {
  it("is the theme of a dark computer", () => {
    load(true)
    expectTheme("dark")
  })

  it("is the theme of a light computer", () => {
    load(false)
    expectTheme("light")
  })

  it("is the stored choice, not the theme of the computer", () => {
    load(true, storage({ theme: "light" }))
    expectTheme("light")
    load(false, storage({ theme: "dark" }))
    expectTheme("dark")
  })

  it("is the theme of the computer when storage is refused", () => {
    load(true, REFUSED)
    expectTheme("dark")
  })
})

describe("the theme button", () => {
  useFakeWorld()

  it("switches the page and stores the choice", async () => {
    const store = storage()
    vi.stubGlobal("localStorage", store)
    const { user } = await showPage()
    await press(user, "Switch to dark theme")
    expectTheme("dark")
    expect(store.getItem("theme")).toBe("dark")
    await press(user, "Switch to light theme")
    expectTheme("light")
    expect(store.getItem("theme")).toBe("light")
  })

  it("still switches when storage is refused", async () => {
    vi.stubGlobal("localStorage", REFUSED)
    const { user } = await showPage()
    await press(user, "Switch to dark theme")
    expectTheme("dark")
    expect(screen.getByRole("button", { name: "Switch to light theme" })).toBeInTheDocument()
  })
})
