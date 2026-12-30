/** Intent: Ask if a change is for one meeting of a repeat or also for the later ones. */

import { Button } from "@/components/ui/button"
import { FOCUS } from "@/lib/focus"

type Props = {
  question: string
  variant: "default" | "destructive"
  busy: boolean
  onOne: () => void
  /** Missing when only this meeting can change. */
  onLater?: () => void
  onCancel: () => void
  /** Why only this meeting can change. */
  reason?: string
}

/** The question with its two answers and Cancel. */
export function ScopeChoice(props: Props): React.JSX.Element {
  const shared = { type: "button", className: FOCUS, disabled: props.busy } as const
  // Why: the red text of a dark delete button needs a paler fill to stay readable.
  const look = props.variant === "destructive" ? `${FOCUS} dark:bg-destructive/15` : FOCUS
  return (
    <div
      role="group"
      aria-label={props.question}
      className="flex flex-col gap-2 rounded-lg border-2 border-foreground p-3"
    >
      <p className="text-sm font-semibold">{props.question}</p>
      {props.reason && <p className="text-xs text-muted-foreground">{props.reason}</p>}
      <div className="flex flex-wrap justify-end gap-2">
        <Button {...shared} variant="ghost" className={`mr-auto ${FOCUS}`} onClick={props.onCancel}>
          Cancel
        </Button>
        <Button {...shared} variant={props.variant} className={look} onClick={props.onOne}>
          Only this meeting
        </Button>
        {props.onLater && (
          <Button {...shared} variant={props.variant} className={look} onClick={props.onLater}>
            This and the later ones
          </Button>
        )}
      </div>
    </div>
  )
}
