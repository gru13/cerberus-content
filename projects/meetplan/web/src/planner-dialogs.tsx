/** Intent: Hold the dialogs of the page: the search, the free times, and the form. */

import type { Person, Room } from "@/api/types"
import { FindTime } from "@/free-times/find-time"
import { FormDialog } from "@/meeting/form-dialog"
import type { useMeetingActions } from "@/meeting/use-actions"
import { SearchPanel } from "@/search/search-panel"
import type { WeekView } from "@/week-view"

type Props = {
  view: WeekView
  people: Person[]
  rooms: Room[]
  actions: ReturnType<typeof useMeetingActions>
}

/** Each dialog shows itself when it is asked for. */
export function PlannerDialogs({ view, people, rooms, actions }: Props): React.JSX.Element {
  return (
    <>
      <SearchPanel view={view} people={people} rooms={rooms} onOpen={actions.show} />
      <FindTime view={view} people={people} rooms={rooms} onPick={actions.open} />
      {actions.draft && (
        <FormDialog
          draft={actions.draft}
          people={people}
          rooms={rooms}
          zone={view.viewer.time_zone}
          viewerId={view.viewer.id}
          onClose={actions.close}
          onSaved={actions.onSaved}
          finalFocus={actions.returnFocus}
        />
      )}
    </>
  )
}
