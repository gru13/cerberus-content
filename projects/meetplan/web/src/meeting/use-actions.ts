/** Intent: Hold the open form, the status message, and what follows a save or a delete. */

import { useCallback, useRef, useState } from "react"
import type { Address } from "@/address"
import type { Meeting } from "@/api/types"
import type { Draft } from "@/meeting/form-values"
import { usePendingIds } from "@/meeting/optimistic"
import { useReschedule } from "@/meeting/reschedule"
import type { Notice } from "@/status/status-message"
import { dateIn, mondayOf } from "@/time/convert"

type Go = (changes: Address, replace?: boolean) => Promise<void>

/** Open and close the form, move meetings, and keep the message of the last action. */
export function useMeetingActions(go: Go, zone: string) {
  const [draft, setDraft] = useState<Draft | null>(null)
  const [notice, setNotice] = useState<Notice | null>(null)
  const panel = useRef<HTMLElement>(null)
  const saved = useRef(false)

  // Why: without this option, a phone scrolls away from the calendar.
  const focusPanel = (): void => panel.current?.focus({ preventScroll: true })
  const open = (next: Draft): void => {
    saved.current = false
    setDraft(next)
  }
  const onSaved = (meeting: Meeting): void => {
    saved.current = true
    setDraft(null)
    setNotice({ text: "Meeting saved." })
    show(meeting)
  }
  /** Go to the week of a meeting and open it. */
  const show = (meeting: Meeting, changes: Address = {}): void => {
    // Why: a dialog then gives the focus to nothing, so it moves to the open meeting here.
    const day = dateIn(meeting.starts_at, zone)
    void go({ ...changes, meeting: meeting.id, week: mondayOf(day), day }).then(focusPanel)
  }
  const onDeleted = async (): Promise<void> => {
    setNotice({ text: "Meeting deleted." })
    await go({ meeting: undefined }, true)
    focusPanel()
  }

  return {
    reschedule: useReschedule(zone, setNotice),
    pending: usePendingIds(),
    notify: setNotice,
    draft,
    notice,
    panel,
    open,
    onSaved,
    show,
    onDeleted,
    close: (): void => setDraft(null),
    clearNotice: useCallback(() => setNotice(null), []),
    returnFocus: (): boolean => !saved.current,
  }
}
