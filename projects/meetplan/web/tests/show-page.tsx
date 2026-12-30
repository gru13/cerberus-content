/** Intent: Show the page in a test, with a clock that the test moves. */

import { QueryClientProvider } from "@tanstack/react-query"
import type { QueryClient } from "@tanstack/react-query"
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router"
import type { RouterHistory } from "@tanstack/react-router"
import { act, render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import type { UserEvent } from "@testing-library/user-event"
import { afterEach, beforeEach, vi } from "vitest"
import { createQueryClient } from "../src/api/query-client"
import { createAppRouter } from "../src/router"
import { FakeApi } from "./fake-api"

/** Wednesday 30 December 2026, 10:00 in the time zone of the tests. */
export const NOW = "2026-12-30T10:00:00+05:30"

let client: QueryClient
let phone = false

/** Give each test a stopped clock, a wide screen, and a full API. */
export function useFakeWorld(): { api: () => FakeApi } {
  let api: FakeApi
  beforeEach(() => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date(NOW))
    // Why: Testing Library only moves fake timers when it finds the global `jest`.
    vi.stubGlobal("jest", { advanceTimersByTime: vi.advanceTimersByTime.bind(vi) })
    phone = false
    vi.stubGlobal("matchMedia", () => ({
      matches: phone,
      addEventListener: () => {},
      removeEventListener: () => {},
    }))
    // Why: jsdom does not scroll, and says so loudly.
    vi.stubGlobal("scrollTo", () => {})
    api = new FakeApi()
  })
  afterEach(() => {
    client?.clear()
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })
  return { api: () => api }
}

/** Make the screen as narrow as a phone, before the page is shown. */
export function usePhoneScreen(): void {
  phone = true
}

/** Let time pass, with all timers and answers that fall in it. */
export async function pass(milliseconds = 50): Promise<void> {
  await act(() => vi.advanceTimersByTimeAsync(milliseconds))
}

/** Show the page as after a load of this address, and wait for the first answers. */
export async function showPage(address = "/"): Promise<{
  user: UserEvent
  history: RouterHistory
}> {
  client = createQueryClient()
  const history = createMemoryHistory({ initialEntries: [address] })
  render(
    <QueryClientProvider client={client}>
      <RouterProvider router={createAppRouter(history)} />
    </QueryClientProvider>,
  )
  await pass()
  return { user: userEvent.setup({ advanceTimers: vi.advanceTimersByTime }), history }
}

/** Press the button with this name, and wait for the answers. */
export async function press(user: UserEvent, name: string | RegExp): Promise<void> {
  await user.click(screen.getByRole("button", { name }))
  await pass()
}

/** Give the block of the meeting with this title. */
export function block(title: string): HTMLElement {
  return screen.getByRole("button", { name: new RegExp(`^${title},`) })
}

/** Tell if the calendar shows a meeting with this title. */
export function hasBlock(title: string): boolean {
  return screen.queryByRole("button", { name: new RegExp(`^${title},`) }) !== null
}

/** Give the column of one day, such as "Wed 30 Dec". */
export function column(day: string): HTMLElement {
  return screen.getByRole("group", { name: day })
}
