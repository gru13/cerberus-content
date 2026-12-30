/** Intent: Choose whose week the page shows. */

import type { Person } from "@/api/types"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { cityName } from "@/time/text"

type Props = { people: Person[]; viewerId: number; onPerson: (id: number) => void }

/** A select with each person and the city. */
export function ViewAs({ people, viewerId, onPerson }: Props): React.JSX.Element {
  return (
    <label className="flex items-center gap-2 text-sm text-muted-foreground">
      View as
      <NativeSelect
        className="text-foreground"
        value={viewerId}
        onChange={(event) => onPerson(Number(event.target.value))}
      >
        {people.map((person) => (
          <NativeSelectOption key={person.id} value={person.id}>
            {person.name}, {cityName(person.time_zone)}
          </NativeSelectOption>
        ))}
      </NativeSelect>
    </label>
  )
}
