/** Intent: Lay out the fields of a meeting, each with its reason when it is refused. */

import type { Meeting, Person, Room } from "@/api/types"
import { FormBottom } from "@/meeting/form-bottom"
import { NoteField, TitleField, WhenField } from "@/meeting/form-fields"
import type { Draft } from "@/meeting/form-values"
import { RoomAndPeople } from "@/meeting/room-and-people"
import { useNewerMeeting } from "@/meeting/use-newer-meeting"
import { RepeatField } from "@/series/repeat-field"

export type FormProps = {
  draft: Draft
  people: Person[]
  rooms: Room[]
  zone: string
  viewerId: number
  onClose: () => void
  onSaved: (meeting: Meeting) => void
}

/** The form of one draft. */
export function MeetingForm(props: FormProps): React.JSX.Element {
  const { zone } = props
  const state = useNewerMeeting(props)
  const { form, code, details, timeReason, draft } = state
  const organiserId = draft.meeting?.organiser_id ?? props.viewerId

  return (
    <form
      noValidate
      className="flex min-w-0 flex-col gap-4"
      onSubmit={(event) => {
        // Why: without this, the browser loads the page again.
        event.preventDefault()
        void form.handleSubmit()
      }}
    >
      <TitleField form={form} refusal={details.title} />
      <WhenField form={form} draft={draft} zone={zone} refusal={timeReason} />
      {!draft.meeting && <RepeatField form={form} refusal={details.days ?? details.last_date} />}
      <form.Subscribe selector={(state) => state.values}>
        {(values) => (
          <RoomAndPeople
            values={values}
            draft={draft}
            people={props.people}
            rooms={props.rooms}
            zone={zone}
            organiserId={organiserId}
            errors={{ room: details.room_id, people: details.person_ids }}
            refusal={code}
            onRoom={(room) => form.setFieldValue("room", room)}
            onPeople={(chosen) => form.setFieldValue("people", chosen)}
          />
        )}
      </form.Subscribe>
      <NoteField form={form} refusal={details.note} />
      <FormBottom
        state={state}
        people={props.people}
        rooms={props.rooms}
        zone={zone}
        onCancel={props.onClose}
      />
    </form>
  )
}
