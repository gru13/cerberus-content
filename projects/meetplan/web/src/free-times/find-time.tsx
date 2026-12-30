/** Intent: Open the search when the address asks for it, and turn a pick into the form. */

import { useEffect, useRef } from "react"
import type { Person, Room } from "@/api/types"
import { FindDialog } from "@/free-times/find-dialog"
import type { Suggestion } from "@/free-times/queries"
import { firstSearch } from "@/free-times/search"
import { suggestionDraft } from "@/meeting/form-values"
import type { Draft } from "@/meeting/form-values"
import type { WeekView } from "@/week-view"

type Props = {
  view: WeekView
  people: Person[]
  rooms: Room[]
  onPick: (draft: Draft) => void
}

/** The dialog of the search, or nothing. */
export function FindTime({ view, people, rooms, onPick }: Props): React.ReactNode {
  const { address, go, viewer, monday, today } = view
  const next = useRef<Draft | null>(null)
  // Why: the form opens after the search is gone, so it can take the focus.
  useEffect(() => {
    if (address.find || !next.current) return
    onPick(next.current)
    next.current = null
  }, [address.find, onPick])
  if (!address.find) return null
  // Why: closing replaces the entry, so back does not open the search again.
  const close = (): Promise<void> => go({ find: undefined }, true)
  const pick = (suggestion: Suggestion, chosen: number[]): void => {
    next.current = suggestionDraft(suggestion, chosen, viewer.time_zone)
    void close()
  }
  return (
    <FindDialog
      first={firstSearch(viewer.id, monday, today)}
      people={people}
      rooms={rooms}
      zone={viewer.time_zone}
      onClose={() => void close()}
      onPick={pick}
    />
  )
}
