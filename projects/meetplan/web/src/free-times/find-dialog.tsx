/** Intent: Put the search for a free time into a large dialog. */

import { useRef, useState } from "react"
import type { Person, Room } from "@/api/types"
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog"
import { FindFields } from "@/free-times/find-fields"
import { FindResults } from "@/free-times/find-results"
import { useFreeTimes } from "@/free-times/queries"
import type { Suggestion } from "@/free-times/queries"
import { searchedDates } from "@/free-times/search"
import type { Search } from "@/free-times/search"

type Props = {
  first: Search
  people: Person[]
  rooms: Room[]
  zone: string
  onClose: () => void
  onPick: (suggestion: Suggestion, chosen: number[]) => void
}

/** The fields, and below them the answer that follows them. */
export function FindDialog(props: Props): React.JSX.Element {
  const { people, zone } = props
  const [search, setSearch] = useState(props.first)
  const picked = useRef(false)
  const found = useFreeTimes(search, zone)
  const dates = searchedDates(search)
  const chosen = people.filter((person) => search.people.includes(person.id))
  const hint = !chosen.length
    ? "Choose at least one person."
    : !search.from || !search.to
      ? "Choose both days."
      : null

  return (
    <Dialog open onOpenChange={(open) => !open && props.onClose()}>
      <DialogContent
        // Why: after a pick the form takes the focus.
        finalFocus={() => !picked.current}
        className="flex h-dvh max-w-full flex-col overflow-x-hidden overflow-y-auto rounded-none
          motion-reduce:animate-none sm:h-[min(42rem,calc(100dvh-2rem))] sm:max-w-4xl
          sm:rounded-xl"
      >
        <DialogTitle>Find a time</DialogTitle>
        <FindFields
          search={search}
          people={people}
          error={hint ? null : found.error}
          onChange={(changes) => setSearch({ ...search, ...changes })}
        />
        {hint && <p className="text-sm text-muted-foreground">{hint}</p>}
        {!hint && found.isFetching && !found.data && (
          <p className="text-sm text-muted-foreground">Looking for times…</p>
        )}
        {!hint && found.data && dates.length > 0 && (
          <div
            aria-busy={found.isPlaceholderData}
            className={found.isPlaceholderData ? "opacity-60 dark:opacity-80" : ""}
          >
            <FindResults
              found={found.data}
              dates={dates}
              people={chosen}
              rooms={props.rooms}
              zone={zone}
              onPick={(suggestion) => {
                picked.current = true
                props.onPick(suggestion, search.people)
              }}
            />
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}
