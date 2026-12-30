/** Intent: Show the answer of a search: the days of the people, and the suggestions. */

import { useState } from "react"
import type { Person, Room } from "@/api/types"
import { DayRows } from "@/free-times/day-rows"
import type { FreeTimes, Suggestion } from "@/free-times/queries"
import { SuggestionList } from "@/free-times/suggestion-list"
import { dateIn } from "@/time/convert"

type Props = {
  found: FreeTimes
  dates: string[]
  people: Person[]
  rooms: Room[]
  zone: string
  onPick: (suggestion: Suggestion) => void
}

/** The bars beside the list on a wide screen, the list below them on a phone. */
export function FindResults(props: Props): React.JSX.Element {
  const { found, dates, people, zone } = props
  const [day, setDay] = useState<string | null>(null)
  const [pointed, setPointed] = useState<string | null>(null)
  const dayOf = (one: Suggestion): string => dateIn(one.starts_at, zone)
  const wanted = found.suggestions.find((one) => one.starts_at === pointed)
  const first = found.suggestions[0]
  const asked = day ?? (first ? dayOf(first) : null)
  const date = asked && dates.includes(asked) ? asked : dates[0]!
  const selected =
    wanted && dayOf(wanted) === date
      ? wanted
      : (found.suggestions.find((one) => dayOf(one) === date) ?? null)

  return (
    <div className="grid items-start gap-5 md:grid-cols-[minmax(0,1fr)_17rem]">
      <DayRows
        dates={dates}
        date={date}
        onDate={setDay}
        people={people}
        times={found.people}
        zone={zone}
        selected={selected}
      />
      <section aria-label="Suggestions" className="flex flex-col gap-2">
        <h3 className="text-xs font-medium text-muted-foreground">Suggestions</h3>
        <SuggestionList
          suggestions={found.suggestions}
          people={people}
          rooms={props.rooms}
          zone={zone}
          selected={selected}
          onShow={(one) => {
            setPointed(one.starts_at)
            setDay(dayOf(one))
          }}
          onPick={props.onPick}
        />
      </section>
    </div>
  )
}
