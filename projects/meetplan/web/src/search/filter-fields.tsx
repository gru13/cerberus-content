/** Intent: Choose the words, the person, the room, and the time of a search. */

import type { Person, Room } from "@/api/types"
import { Input } from "@/components/ui/input"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { FOCUS } from "@/lib/focus"
import type { Filters } from "@/search/query"

// Why: the API refuses longer text.
const TEXT_LENGTH_MAX = 80

type Props = {
  /** What the text field shows. The search follows a little later. */
  text: string
  onText: (text: string) => void
  filters: Filters
  onFilter: (changes: Filters) => void
  people: Person[]
  rooms: Room[]
}

/** Two buttons, one of them pressed. */
function WhenButtons({ filters, onFilter }: Pick<Props, "filters" | "onFilter">) {
  const choices = [
    [undefined, "Upcoming"],
    ["past", "Past"],
  ] as const
  return (
    <div role="group" aria-label="When" className="flex rounded-lg border p-0.5">
      {choices.map(([when, label]) => (
        <button
          key={label}
          type="button"
          aria-pressed={filters.when === when}
          onClick={() => onFilter({ when })}
          className={`cursor-pointer rounded-md px-3 py-1 text-sm aria-pressed:bg-primary
            aria-pressed:text-primary-foreground ${FOCUS}`}
        >
          {label}
        </button>
      ))}
    </div>
  )
}

/** The fields of the search. There is no button: the results follow them. */
export function FilterFields(props: Props): React.JSX.Element {
  const { filters, onFilter } = props
  return (
    <div className="flex flex-col gap-2">
      <Input
        type="search"
        aria-label="Search words"
        placeholder="Words in the title or the note"
        maxLength={TEXT_LENGTH_MAX}
        value={props.text}
        onChange={(event) => props.onText(event.target.value)}
      />
      <div className="flex flex-wrap items-center gap-2">
        <NativeSelect
          aria-label="Person"
          value={filters.who ?? ""}
          onChange={(event) => onFilter({ who: Number(event.target.value) || undefined })}
        >
          <NativeSelectOption value="">Anyone</NativeSelectOption>
          {props.people.map((person) => (
            <NativeSelectOption key={person.id} value={person.id}>
              {person.name}
            </NativeSelectOption>
          ))}
        </NativeSelect>
        <NativeSelect
          aria-label="Room"
          value={filters.room ?? ""}
          onChange={(event) => {
            const { value } = event.target
            onFilter({ room: value === "online" ? value : Number(value) || undefined })
          }}
        >
          <NativeSelectOption value="">Any room</NativeSelectOption>
          {props.rooms.map((room) => (
            <NativeSelectOption key={room.id} value={room.id}>
              {room.name}
            </NativeSelectOption>
          ))}
          <NativeSelectOption value="online">Online</NativeSelectOption>
        </NativeSelect>
        <WhenButtons filters={filters} onFilter={onFilter} />
      </div>
    </div>
  )
}
