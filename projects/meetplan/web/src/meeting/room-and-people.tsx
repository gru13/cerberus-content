/** Intent: Choose the room and the people, and say who and what is not free then. */

import type { Person, Room } from "@/api/types"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { busyLines, seatCount, seatHint, takenHint } from "@/meeting/availability"
import { errorProps, Field } from "@/meeting/field"
import { lengthProblem, rangeOf } from "@/meeting/form-values"
import type { Draft, Values } from "@/meeting/form-values"
import { PeopleField } from "@/meeting/people-field"
import { useOverlaps } from "@/meeting/queries"

type Props = {
  values: Values
  draft: Draft
  people: Person[]
  rooms: Room[]
  zone: string
  organiserId: number
  errors: { room?: string; people?: string }
  /** The code of a refused save. */
  refusal?: string
  onRoom: (room: string) => void
  onPeople: (people: number[]) => void
}

/** The room select and the people, with live hints for the chosen time. */
export function RoomAndPeople(props: Props): React.JSX.Element {
  const { values, draft, people, rooms, zone, ...rest } = props
  const range = rangeOf(values, draft, zone)
  const usable = lengthProblem(range) ? null : range
  const overlaps = useOverlaps(usable)
  const others = (overlaps.data ?? []).filter((meeting) => meeting.id !== draft.meeting?.id)
  const roomId = values.room === "" ? null : Number(values.room)
  const moved =
    range?.startsAt !== draft.meeting?.starts_at || range?.endsAt !== draft.meeting?.ends_at
  const taken = takenHint(others, rooms, roomId, zone)
  const small = seatHint(rooms, roomId, seatCount(values.people, draft.meeting, moved))
  const busy = busyLines(others, people, values.people, zone)
  // Why: the live hint then already says why the API refused the room.
  const said =
    (rest.refusal === "room.taken" && taken) || (rest.refusal === "room.too_small" && small)
  const roomError = said ? undefined : rest.errors.room

  return (
    <>
      <div className="flex flex-col gap-1.5">
        <Field label="Room" id="room" error={roomError}>
          <NativeSelect
            id="room"
            className="w-full"
            value={values.room}
            {...errorProps("room", roomError)}
            onChange={(event) => rest.onRoom(event.target.value)}
          >
            {rooms.map((room) => (
              <NativeSelectOption key={room.id} value={room.id}>
                {room.name}, {room.seats} seats
                {others.some((one) => one.room_id === room.id) ? ", taken" : ""}
              </NativeSelectOption>
            ))}
            <NativeSelectOption value="">Online, no room</NativeSelectOption>
          </NativeSelect>
        </Field>
        <div aria-live="polite" className="text-xs text-destructive empty:hidden">
          {overlaps.error && <p>Cannot check who is free. {overlaps.error.message}</p>}
          {taken && <p>{taken}</p>}
          {small && <p>{small}</p>}
        </div>
      </div>
      <PeopleField
        people={people}
        chosen={values.people}
        organiserId={rest.organiserId}
        error={rest.errors.people}
        onChange={rest.onPeople}
      />
      <div aria-live="polite" className="empty:hidden">
        {busy.length > 0 && (
          <div
            className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-xs
            text-amber-900 dark:border-amber-700 dark:bg-amber-950 dark:text-amber-100"
          >
            {busy.map((line) => (
              <p key={line}>{line}</p>
            ))}
            <p className="mt-1 font-medium">You can still save.</p>
          </div>
        )}
      </div>
    </>
  )
}
