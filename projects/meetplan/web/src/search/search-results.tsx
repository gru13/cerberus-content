/** Intent: Show what a search found, or why there is nothing to show. */

import type { UseQueryResult } from "@tanstack/react-query"
import type { Meeting, Person, Room } from "@/api/types"
import { Button } from "@/components/ui/button"
import { FOCUS } from "@/lib/focus"
import type { Found } from "@/search/query"
import { Results } from "@/search/results"

type Props = {
  found: UseQueryResult<Found>
  words: string
  people: Person[]
  rooms: Room[]
  zone: string
  onClear: () => void
  onOpen: (meeting: Meeting) => void
}

/** The answer of the search. The old one stays, faded, while a new one loads. */
export function SearchResults({ found, onClear, ...props }: Props): React.JSX.Element {
  if (found.error) {
    return (
      <p role="alert" className="text-sm text-destructive">
        {found.error.message}
      </p>
    )
  }
  if (!found.data) return <p className="text-muted-foreground">Searching…</p>
  const { meetings, more } = found.data
  return (
    <div
      aria-busy={found.isPlaceholderData}
      className={`flex flex-col gap-3
        ${found.isPlaceholderData ? "opacity-60 dark:opacity-80" : ""}`}
    >
      {meetings.length === 0 && (
        <div className="flex flex-col items-start gap-2">
          <p className="text-muted-foreground">No meetings found.</p>
          <Button variant="outline" className={FOCUS} onClick={onClear}>
            Clear filters
          </Button>
        </div>
      )}
      <Results meetings={meetings} {...props} />
      {more && <p className="text-xs text-muted-foreground">Showing the first 50.</p>}
    </div>
  )
}
