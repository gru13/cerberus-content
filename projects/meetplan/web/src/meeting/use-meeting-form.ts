/** Intent: Hold the values of the meeting form, check them, and save them. */

import { useForm } from "@tanstack/react-form"
import { useRef, useState } from "react"
import { ApiError } from "@/api/client"
import type { Meeting } from "@/api/types"
import { useSaveMeeting } from "@/meeting/changes"
import { initialValues, rangeOf, saveOf } from "@/meeting/form-values"
import type { Draft } from "@/meeting/form-values"
import { withDates } from "@/series/dates"

/** The fields of the API that have their own place in the form. */
const PLACED = [
  "title",
  "note",
  "room_id",
  "person_ids",
  "starts_at",
  "ends_at",
  "days",
  "last_date",
]

type Options = {
  draft: Draft
  zone: string
  viewerId: number
  onSaved: (meeting: Meeting) => void
}

/** Make the form of one draft. A refused save keeps every value. */
export function useMeetingForm({ draft, zone, viewerId, onSaved }: Options) {
  const save = useSaveMeeting()
  // Why: the form starts once. A newer meeting comes in only with a button.
  const [defaultValues] = useState(() => initialValues(draft, viewerId))
  // Why: a meeting of a repeat needs one more answer before it is saved.
  const [asking, setAsking] = useState(false)
  const scope = useRef<"one" | "later">(null)
  const form = useForm({
    defaultValues,
    // Why: a press on Save checks everything again, also after an earlier problem.
    canSubmitWhenInvalid: true,
    onSubmit: async ({ value }) => {
      const range = rangeOf(value, draft, zone)
      if (!range) return
      const chosen = scope.current
      scope.current = null
      if (draft.meeting?.series_id && !chosen) return setAsking(true)
      const sent = saveOf(value, range, draft, viewerId, chosen === "later")
      try {
        onSaved(await save.mutateAsync(sent))
      } catch {
        // Why: the form shows the refusal from `save.error`.
      }
    },
  })
  const choose = (later: boolean): void => {
    scope.current = later ? "later" : "one"
    setAsking(false)
    void form.handleSubmit()
  }
  const details = save.error instanceof ApiError ? withDates(save.error.details) : {}
  const code = save.error instanceof ApiError ? save.error.code : undefined
  const otherReasons = Object.entries(details)
    .filter(([field]) => !PLACED.includes(field))
    .map(([, reason]) => reason)
  // Why: a reason beside a field is enough. The alert is for what has no other place.
  const atField = Object.keys(details).some((field) => PLACED.includes(field))
  const alert = atField && otherReasons.length === 0 ? null : save.error
  const timeReason = [details.starts_at, details.ends_at].filter(Boolean).join(" ") || undefined
  const question = { asking, choose, cancel: () => setAsking(false) }
  return { form, save, code, alert, details, timeReason, otherReasons, question }
}
