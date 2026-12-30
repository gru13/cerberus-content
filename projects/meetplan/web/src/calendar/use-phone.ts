/** Intent: Tell if the screen is as narrow as a phone. */

import { useSyncExternalStore } from "react"

const PHONE = "(max-width: 700px)"

/** Call `changed` when the screen becomes narrow or wide. */
function watch(changed: () => void): () => void {
  const media = window.matchMedia(PHONE)
  media.addEventListener("change", changed)
  return () => media.removeEventListener("change", changed)
}

/** Give true on a narrow screen, and draw the page again when that changes. */
export function usePhone(): boolean {
  return useSyncExternalStore(watch, () => window.matchMedia(PHONE).matches)
}
