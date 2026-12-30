/** Intent: Say why the API refused a change. */

import { ApiError } from "@/api/client"

/** Give the reason of the field, else the message. */
export function reasonText(error: Error): string {
  const reasons = error instanceof ApiError ? Object.values(error.details) : []
  return reasons[0] ?? error.message
}

/** Tell if the API refused with this code. */
export function hasCode(error: Error | null, code: string): boolean {
  return error instanceof ApiError && error.code === code
}
