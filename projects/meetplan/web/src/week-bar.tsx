/** Intent: Connect the top bar to the week in the address. */

import type { Person } from "@/api/types"
import { addDays, mondayOf } from "@/time/convert"
import { TopBar } from "@/top-bar"
import type { useWeekView } from "@/week-view"

type Props = {
  view: ReturnType<typeof useWeekView>
  people: Person[]
  weekend: React.ComponentProps<typeof TopBar>["weekend"]
  onNew: () => void
}

/** The top bar, whose buttons change the address. */
export function WeekBar({ view, people, weekend, onNew }: Props): React.JSX.Element {
  const { viewer, monday, today, go } = view
  return (
    <TopBar
      monday={monday}
      people={people}
      viewerId={viewer.id}
      weekend={weekend}
      onToday={() => go({ week: mondayOf(today), day: today })}
      onStep={(weeks) => go({ week: addDays(monday, weeks * 7), day: undefined })}
      onNew={onNew}
      onFind={() => go({ find: 1 })}
      onSearch={() => go({ search: 1 })}
      // Why: the week stays, also when the other zone is already in another week.
      onPerson={(person) => go({ person, week: monday })}
    />
  )
}
