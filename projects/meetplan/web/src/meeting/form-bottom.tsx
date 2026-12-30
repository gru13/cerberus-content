/** Intent: End the form: a newer version, the question about a repeat, or the buttons. */

import type { Person, Room } from "@/api/types"
import { ConflictBox } from "@/meeting/conflict-box"
import { FormEnd } from "@/meeting/form-end"
import { rangeOf } from "@/meeting/form-values"
import type { Values } from "@/meeting/form-values"
import type { useNewerMeeting } from "@/meeting/use-newer-meeting"
import { ScopeChoice } from "@/series/scope-choice"
import { dateIn } from "@/time/convert"

type Props = {
  state: ReturnType<typeof useNewerMeeting>
  people: Person[]
  rooms: Room[]
  zone: string
  onCancel: () => void
}

/** Ask which meetings of the repeat change. A new day can only move this one. */
function RepeatQuestion({ state, people, zone, values }: Props & { values: Values }) {
  const { question, draft } = state
  const meeting = draft.meeting!
  const organiser = people.find((person) => person.id === meeting.organiser_id)
  // Why: the API compares the days in the zone of the organiser.
  const days = organiser?.time_zone ?? zone
  const range = rangeOf(values, draft, zone)
  const moved = range !== null && dateIn(range.startsAt, days) !== dateIn(meeting.starts_at, days)
  return (
    <ScopeChoice
      question="Change only this meeting, or this and the later ones?"
      variant="default"
      busy={state.save.isPending}
      reason={moved ? "The day changed, so only this meeting can move." : undefined}
      onOne={() => question.choose(false)}
      onLater={moved ? undefined : () => question.choose(true)}
      onCancel={question.cancel}
    />
  )
}

/** What follows the fields. */
export function FormBottom(props: Props): React.JSX.Element {
  const { state, people, rooms, zone } = props
  const { draft, changed, gone, form, save, question } = state
  return (
    <>
      {changed && draft.meeting && (
        <ConflictBox
          old={draft.meeting}
          people={people}
          rooms={rooms}
          zone={zone}
          onKeep={state.keep}
          onUseNewer={state.fill}
        />
      )}
      {question.asking ? (
        <form.Subscribe selector={(one) => one.values}>
          {(values) => <RepeatQuestion {...props} values={values} />}
        </form.Subscribe>
      ) : (
        <FormEnd
          gone={gone}
          error={changed || gone ? null : state.alert}
          reasons={state.otherReasons}
          saving={save.isPending}
          onCancel={props.onCancel}
        />
      )}
    </>
  )
}
