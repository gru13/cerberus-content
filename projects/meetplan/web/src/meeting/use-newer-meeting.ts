/** Intent: Keep the form usable when somebody else changed or deleted the meeting. */

import { useState } from "react"
import type { Meeting } from "@/api/types"
import { editDraft, initialValues } from "@/meeting/form-values"
import type { Draft } from "@/meeting/form-values"
import { hasCode } from "@/meeting/refusal-text"
import { useMeetingForm } from "@/meeting/use-meeting-form"

type Options = Parameters<typeof useMeetingForm>[0]

type Newer = ReturnType<typeof useMeetingForm> & {
  /** What the form saves against now. */
  draft: Draft
  changed: boolean
  gone: boolean
  /** Keep what is typed, and save against the newer meeting. */
  keep: (newer: Meeting) => void
  /** Fill the form with the newer meeting. */
  fill: (newer: Meeting) => void
}

/** Give the form of a draft, and the two ways on after a newer version. */
export function useNewerMeeting(options: Options): Newer {
  const { zone, viewerId } = options
  const [draft, setDraft] = useState(options.draft)
  const state = useMeetingForm({ ...options, draft })

  const keep = (newer: Meeting): void => {
    setDraft(editDraft(newer, zone))
    state.save.reset()
  }
  const fill = (newer: Meeting): void => {
    const values = initialValues(editDraft(newer, zone), viewerId)
    state.form.reset(values, { keepDefaultValues: true })
    keep(newer)
  }
  return {
    ...state,
    draft,
    changed: hasCode(state.save.error, "meeting.changed"),
    gone:
      hasCode(state.save.error, "meeting.not_found") ||
      hasCode(state.save.error, "series.not_found"),
    keep,
    fill,
  }
}
