/** Intent: Choose the people, the length, and the days of a search. */

import { ApiError } from "@/api/client"
import type { Person } from "@/api/types"
import { Input } from "@/components/ui/input"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import type { Search } from "@/free-times/search"
import { errorProps, Field } from "@/meeting/field"
import { PeopleField } from "@/meeting/people-field"

const LENGTHS = [
  [15, "15 minutes"],
  [30, "30 minutes"],
  [45, "45 minutes"],
  [60, "1 h"],
  [90, "1 h 30"],
  [120, "2 h"],
  [180, "3 h"],
  [240, "4 h"],
] as const

type Props = {
  search: Search
  people: Person[]
  /** The refusal of the last search. */
  error: Error | null
  onChange: (changes: Partial<Search>) => void
}

/** The fields of a search. There is no button: the answer follows them. */
export function FindFields({ search, people, error, onChange }: Props): React.JSX.Element {
  const details = error instanceof ApiError ? error.details : {}
  return (
    // Why: the bars below reach up into the gap, and must not cover a focus ring.
    <div className="flex flex-col gap-3 pb-1">
      <PeopleField
        people={people}
        chosen={search.people}
        onChange={(chosen) => onChange({ people: chosen })}
      />
      <div className="grid grid-cols-2 items-start gap-3 sm:grid-cols-[9rem_11rem_11rem]">
        <div className="col-span-2 sm:col-span-1">
          <Field label="Length" id="length">
            <NativeSelect
              id="length"
              className="w-full"
              value={search.minutes}
              onChange={(event) => onChange({ minutes: Number(event.target.value) })}
            >
              {LENGTHS.map(([minutes, label]) => (
                <NativeSelectOption key={minutes} value={minutes}>
                  {label}
                </NativeSelectOption>
              ))}
            </NativeSelect>
          </Field>
        </div>
        <Field label="From day" id="from-day" error={details.from_date}>
          <Input
            id="from-day"
            type="date"
            value={search.from}
            {...errorProps("from-day", details.from_date)}
            onChange={(event) => onChange({ from: event.target.value })}
          />
        </Field>
        <Field label="To day" id="to-day" error={details.to_date}>
          <Input
            id="to-day"
            type="date"
            value={search.to}
            {...errorProps("to-day", details.to_date)}
            onChange={(event) => onChange({ to: event.target.value })}
          />
        </Field>
      </div>
      {error && !details.from_date && !details.to_date && (
        <p role="alert" className="text-sm text-destructive">
          {error.message}
        </p>
      )}
    </div>
  )
}
