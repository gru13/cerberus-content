/** Intent: Decide whether Saturday and Sunday are shown. */

import { useState } from "react"
import type { Meeting } from "@/api/types"
import { needsWeekend } from "@/calendar/days"

type Weekend = { shown: boolean; fixed: boolean; onToggle: () => void }

/** The person can ask for the weekend. It is fixed when the week needs it. */
export function useWeekend(
  monday: string,
  meetings: Meeting[],
  today: string,
  zone: string,
): Weekend {
  const [asked, setAsked] = useState(false)
  const fixed = needsWeekend(monday, meetings, today, zone)
  return { shown: asked || fixed, fixed, onToggle: () => setAsked(!asked) }
}
