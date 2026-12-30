/** Intent: Choose who is invited. */

import type { Person } from "@/api/types"
import { FOCUS } from "@/lib/focus"
import { FieldError } from "@/meeting/field"
import { Avatar } from "@/team/avatar"

type Props = {
  people: Person[]
  chosen: number[]
  /** Always invited. A search has no organiser. */
  organiserId?: number
  error?: string
  onChange: (chosen: number[]) => void
}

/** One toggle button for each person. An organiser is always invited. */
export function PeopleField(props: Props): React.JSX.Element {
  const { people, chosen, organiserId, error, onChange } = props
  return (
    <fieldset
      className="flex flex-col gap-1.5"
      aria-describedby={error ? "people-error" : undefined}
    >
      <legend className="mb-1.5 text-xs font-medium text-muted-foreground">People</legend>
      <div className="flex flex-wrap gap-1.5">
        {people.map((person) => {
          const organiser = person.id === organiserId
          const invited = organiser || chosen.includes(person.id)
          return (
            <button
              key={person.id}
              type="button"
              aria-pressed={invited}
              disabled={organiser}
              onClick={() =>
                onChange(invited ? chosen.filter((id) => id !== person.id) : [...chosen, person.id])
              }
              className={`flex cursor-pointer items-center gap-1.5 rounded-full border py-1 pr-3
                pl-1 text-sm transition-colors disabled:cursor-default
                motion-reduce:transition-none ${FOCUS}
                ${invited ? "border-foreground bg-muted" : "text-muted-foreground"}
                ${organiser ? "" : "hover:border-foreground"}`}
            >
              <Avatar name={person.name} />
              {person.name}
              {organiser && <span className="text-xs text-muted-foreground">organiser</span>}
            </button>
          )
        })}
      </div>
      <FieldError id="people-error" text={error} />
    </fieldset>
  )
}
