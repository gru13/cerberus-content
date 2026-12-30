/** Intent: Know if the page is dark, and switch between dark and light. */

import { useState } from "react"

/** Give the theme of the page and a switch. The script in index.html set the first theme. */
export function useTheme(): { dark: boolean; toggle: () => void } {
  const [dark, setDark] = useState(() => document.documentElement.classList.contains("dark"))

  /** Show the other theme, and remember the choice. */
  function toggle(): void {
    const next = !dark
    document.documentElement.classList.toggle("dark", next)
    document.documentElement.style.colorScheme = next ? "dark" : "light"
    setDark(next)
    try {
      localStorage.setItem("theme", next ? "dark" : "light")
    } catch {
      // Why: the browser may refuse storage. The switch still works for this visit.
    }
  }

  return { dark, toggle }
}
