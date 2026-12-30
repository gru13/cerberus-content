/** Intent: Put the meeting form into a dialog. */

import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog"
import { MeetingForm } from "@/meeting/meeting-form"
import type { FormProps } from "@/meeting/meeting-form"

type Props = FormProps & {
  /** False after a save: then the dialog does not move the focus back. */
  finalFocus: () => boolean
}

/** The dialog to create or change a meeting. */
export function FormDialog({ finalFocus, ...form }: Props): React.JSX.Element {
  return (
    <Dialog open onOpenChange={(open) => !open && form.onClose()}>
      <DialogContent
        finalFocus={finalFocus}
        className="max-h-[calc(100dvh-2rem)] overflow-y-auto motion-reduce:animate-none
          sm:max-w-lg"
      >
        <DialogTitle>{form.draft.meeting ? "Edit meeting" : "New meeting"}</DialogTitle>
        <MeetingForm {...form} />
      </DialogContent>
    </Dialog>
  )
}
