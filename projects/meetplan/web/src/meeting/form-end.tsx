/** Intent: End the form with the refusal of the API and the two buttons. */

import { Button } from "@/components/ui/button"
import { DialogFooter } from "@/components/ui/dialog"
import { FOCUS } from "@/lib/focus"

type Props = {
  error: Error | null
  /** Reasons of fields that have no place of their own. */
  reasons: string[]
  saving: boolean
  /** True when the meeting was deleted meanwhile. Then only Cancel helps. */
  gone: boolean
  onCancel: () => void
}

/** The refusal, if there is one, then Cancel and Save. */
export function FormEnd({ error, reasons, saving, gone, onCancel }: Props): React.JSX.Element {
  return (
    <>
      {gone && (
        <p
          role="alert"
          className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800
            dark:border-red-900 dark:bg-red-950 dark:text-red-200"
        >
          This meeting was deleted while you were editing.
        </p>
      )}
      {error && (
        <div
          role="alert"
          className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800
            dark:border-red-900 dark:bg-red-950 dark:text-red-200"
        >
          <p>{error.message}</p>
          {reasons.map((reason) => (
            <p key={reason}>{reason}</p>
          ))}
        </div>
      )}
      <DialogFooter>
        <Button
          type="button"
          variant="outline"
          className={FOCUS}
          disabled={saving}
          onClick={onCancel}
        >
          Cancel
        </Button>
        <Button type="submit" className={FOCUS} disabled={saving || gone}>
          Save meeting
        </Button>
      </DialogFooter>
    </>
  )
}
