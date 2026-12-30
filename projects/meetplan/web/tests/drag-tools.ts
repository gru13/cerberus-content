/** Intent: Drag blocks in a page test, where nothing has a size by itself. */

import { fireEvent, screen } from "@testing-library/react"
import { afterEach, beforeEach, vi } from "vitest"
import { block, pass } from "./show-page"

const COLUMN_PIXELS = 100
const HOURS_PIXELS = 56

/** Give each day column a place: 100 pixels wide, side by side, from the top of the page. */
export function useColumnPlaces(): void {
  beforeEach(() => {
    vi.spyOn(Element.prototype, "getBoundingClientRect").mockImplementation(function (
      this: Element,
    ) {
      const index = [...document.querySelectorAll("[data-date]")].indexOf(this)
      if (index < 0) return new DOMRect()
      return new DOMRect(HOURS_PIXELS + index * COLUMN_PIXELS, 0, COLUMN_PIXELS, 24 * 56)
    })
  })
  afterEach(() => vi.restoreAllMocks())
}

export type Point = { clientX: number; clientY: number }

/** Give the point of a time in a column. Column 0 is the first day that is shown. */
export function at(column: number, time: string): Point {
  const minutes = Number(time.slice(0, 2)) * 60 + Number(time.slice(3))
  return { clientX: HOURS_PIXELS + column * COLUMN_PIXELS + 50, clientY: (minutes * 56) / 60 }
}

const MOUSE = { pointerId: 1, pointerType: "mouse", button: 0 }

/** Put the pointer down on an element, and move it, without letting go. */
export function hold(target: Element, from: Point, to: Point, pointerType = "mouse"): void {
  fireEvent.pointerDown(target, { ...MOUSE, pointerType, ...from })
  fireEvent.pointerMove(window, { ...MOUSE, pointerType, ...to })
}

/** Let the pointer go. A browser then also sends a click to the element. */
export async function release(target: Element, point: Point): Promise<void> {
  fireEvent.pointerUp(window, { ...MOUSE, ...point })
  fireEvent.click(target)
  await pass()
}

/** Drag the block of a meeting from one point to another. */
export async function drag(title: string, from: Point, to: Point): Promise<void> {
  const target = block(title)
  hold(target, from, to)
  await release(target, to)
}

/** Give the preview of the dragged block, or null. */
export function preview(): HTMLElement | null {
  return screen.queryByTestId("drag-preview")
}
