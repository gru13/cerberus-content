/** Intent: Tell the page the time of the computer, minute by minute. */

import { useEffect, useState } from "react"

const READ_AGAIN_MILLISECONDS = 1000

/** Read the computer time as the instant at the start of the minute. */
function currentMinute(): string {
  const milliseconds = Math.floor(Date.now() / 60_000) * 60_000
  return Temporal.Instant.fromEpochMilliseconds(milliseconds).toString()
}

/** Give the current minute, and draw the page again when it changes. */
export function useNowMinute(): string {
  const [now, setNow] = useState(currentMinute)

  useEffect(() => {
    // Why: React does not draw again when the value is the same as before.
    const interval = setInterval(() => setNow(currentMinute()), READ_AGAIN_MILLISECONDS)
    return () => clearInterval(interval)
  }, [])

  return now
}
