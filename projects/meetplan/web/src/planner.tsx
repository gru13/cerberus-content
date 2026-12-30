/** Intent: Arrange the top bar, the calendar, the side panel, and the dialogs. */

import type { Person, Room } from "@/api/types"
import { usePhone } from "@/calendar/use-phone"
import { useWeekend } from "@/calendar/use-weekend"
import { WeekCalendar } from "@/calendar/week-calendar"
import { buttonDraft, editDraft, newDraft } from "@/meeting/form-values"
import { useMeetingActions } from "@/meeting/use-actions"
import { PlannerDialogs } from "@/planner-dialogs"
import { ProblemStrip } from "@/problem-strip"
import { SidePanel } from "@/side-panel"
import { StatusMessage } from "@/status/status-message"
import { useRoomFilter } from "@/team/use-room-filter"
import { WeekBar } from "@/week-bar"
import { useWeekView } from "@/week-view"

type Props = { people: Person[]; rooms: Room[]; errors: (Error | null)[] }

/** The page of one person and one week, both taken from the address. */
export function Planner({ people, rooms, errors }: Props): React.JSX.Element {
  const view = useWeekView(people)
  const { viewer, monday, today, go } = view
  const zone = viewer.time_zone
  const phone = usePhone()
  const { hidden, toggleRoom } = useRoomFilter()
  const actions = useMeetingActions(go, zone)
  const weekend = useWeekend(monday, view.meetings, today, zone)
  const sheet = phone && view.address.meeting !== undefined

  return (
    <div className="flex h-dvh flex-col">
      <WeekBar
        view={view}
        people={people}
        weekend={phone ? null : weekend}
        onNew={() => actions.open(buttonDraft(monday, view.now, zone))}
      />
      <ProblemStrip errors={[...errors, view.error]} />
      <main
        className="flex min-h-0 flex-1 flex-col overflow-y-auto motion-safe:scroll-smooth
        lg:grid lg:grid-cols-[minmax(0,1fr)_280px] lg:grid-rows-[minmax(0,1fr)]
        lg:overflow-hidden"
      >
        <div className="flex h-[75dvh] shrink-0 flex-col *:flex-1 lg:h-auto lg:min-h-0">
          <WeekCalendar
            view={view}
            rooms={rooms}
            hidden={hidden}
            phone={phone}
            weekend={weekend.shown}
            sheet={sheet}
            onCreate={(date, time) => actions.open(newDraft(date, time))}
            pending={actions.pending}
            onChange={actions.reschedule}
          />
        </div>
        <SidePanel
          ref={actions.panel}
          people={people}
          rooms={rooms}
          zone={zone}
          viewerId={viewer.id}
          openId={view.address.meeting}
          phone={phone}
          hidden={hidden}
          onToggleRoom={toggleRoom}
          onClose={() => go({ meeting: undefined })}
          onEdit={(meeting) => actions.open(editDraft(meeting, zone))}
          onDeleted={actions.onDeleted}
          notify={actions.notify}
        />
      </main>
      <PlannerDialogs view={view} people={people} rooms={rooms} actions={actions} />
      <StatusMessage notice={actions.notice} atTop={sheet} onDone={actions.clearNotice} />
    </div>
  )
}
