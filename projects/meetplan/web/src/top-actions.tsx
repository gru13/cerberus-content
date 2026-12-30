/** Intent: Offer the weekend, the searches, and the new meeting. */

import { CalendarSearchIcon, PlusIcon, SearchIcon } from "lucide-react"
import { Button } from "@/components/ui/button"
import { FOCUS } from "@/lib/focus"

export type TopActionsProps = {
  /** Saturday and Sunday: shown, and fixed when the week needs them. Null on a phone. */
  weekend: { shown: boolean; fixed: boolean; onToggle: () => void } | null
  onSearch: () => void
  onFind: () => void
  onNew: () => void
}

/** The buttons at the right of the top bar. */
export function TopActions(props: TopActionsProps): React.JSX.Element {
  const { weekend } = props
  return (
    <>
      {weekend && (
        <Button
          variant="outline"
          aria-pressed={weekend.shown}
          disabled={weekend.fixed}
          className={`aria-pressed:bg-muted ${FOCUS}`}
          onClick={weekend.onToggle}
        >
          Weekend
        </Button>
      )}
      <Button
        variant="outline"
        size="icon"
        className={FOCUS}
        aria-label="Search"
        aria-keyshortcuts="/"
        title="Search (/)"
        onClick={props.onSearch}
      >
        <SearchIcon />
      </Button>
      <Button variant="outline" className={FOCUS} onClick={props.onFind}>
        <CalendarSearchIcon data-icon="inline-start" />
        <span className="max-sm:sr-only">Find a time</span>
      </Button>
      <Button className={FOCUS} onClick={props.onNew}>
        <PlusIcon data-icon="inline-start" />
        New meeting
      </Button>
    </>
  )
}
