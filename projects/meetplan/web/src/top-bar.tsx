/** Intent: Offer the actions that belong to the whole page. */

import { CalendarDaysIcon, ChevronLeftIcon, ChevronRightIcon } from "lucide-react"
import type { Person } from "@/api/types"
import { Button } from "@/components/ui/button"
import { FOCUS } from "@/lib/focus"
import { ThemeButton } from "@/theme/theme-button"
import { weekRangeText } from "@/time/text"
import { TopActions } from "@/top-actions"
import type { TopActionsProps } from "@/top-actions"
import { ViewAs } from "@/view-as"

type Props = TopActionsProps & {
  monday: string
  people: Person[]
  viewerId: number
  onToday: () => void
  onStep: (weeks: number) => void
  onPerson: (id: number) => void
}

/** The buttons to the week before and after. */
function WeekArrows({ onStep }: Pick<Props, "onStep">): React.JSX.Element {
  return (
    <div className="flex">
      <Button
        variant="ghost"
        size="icon"
        className={FOCUS}
        aria-label="Previous week"
        onClick={() => onStep(-1)}
      >
        <ChevronLeftIcon />
      </Button>
      <Button
        variant="ghost"
        size="icon"
        className={FOCUS}
        aria-label="Next week"
        onClick={() => onStep(1)}
      >
        <ChevronRightIcon />
      </Button>
    </div>
  )
}

/** The name, the week with its arrows, the new meeting, whose week, the theme. */
export function TopBar(props: Props): React.JSX.Element {
  return (
    <header className="flex flex-wrap items-center gap-x-3 gap-y-2 border-b px-4 py-2.5">
      <h1 className="mr-2 flex items-center gap-2 text-[15px] font-semibold">
        <span
          className="flex size-7 items-center justify-center rounded-lg bg-primary
          text-primary-foreground"
        >
          <CalendarDaysIcon className="size-4" aria-hidden="true" />
        </span>
        meetplan
      </h1>
      <Button variant="outline" className={FOCUS} onClick={props.onToday}>
        Today
      </Button>
      <WeekArrows onStep={props.onStep} />
      <h2 aria-live="polite" className="text-lg font-semibold tracking-tight tabular-nums">
        {weekRangeText(props.monday)}
      </h2>
      <div className="flex-1" />
      <TopActions {...props} />
      <ViewAs people={props.people} viewerId={props.viewerId} onPerson={props.onPerson} />
      <ThemeButton />
    </header>
  )
}
