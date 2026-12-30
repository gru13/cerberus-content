/** Intent: Open the search when the address asks for it, or when "/" is pressed. */

import { useEffect } from "react"
import type { Address } from "@/address"
import type { Meeting, Person, Room } from "@/api/types"
import { SearchDialog } from "@/search/search-dialog"
import type { WeekView } from "@/week-view"

const CLOSED: Address = {
  search: undefined,
  q: undefined,
  who: undefined,
  room: undefined,
  when: undefined,
}

type Props = {
  view: WeekView
  people: Person[]
  rooms: Room[]
  onOpen: (meeting: Meeting, changes: Address) => void
}

/** Call `open` on "/", but not while the person types or a dialog is open. */
function useSlashKey(open: () => void): void {
  useEffect(() => {
    const press = (event: KeyboardEvent): void => {
      if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) return
      const target = event.target instanceof Element ? event.target : null
      if (target?.closest("input, textarea, select, [contenteditable], [role=dialog]")) return
      event.preventDefault()
      open()
    }
    window.addEventListener("keydown", press)
    return () => window.removeEventListener("keydown", press)
  }, [open])
}

/** The dialog of the search, or nothing. */
export function SearchPanel({ view, people, rooms, onOpen }: Props): React.ReactNode {
  const { address, go, viewer } = view
  useSlashKey(() => void go({ search: 1 }))
  if (!address.search) return null
  return (
    <SearchDialog
      filters={address}
      people={people}
      rooms={rooms}
      zone={viewer.time_zone}
      // Why: typing must not fill the history of the browser.
      onFilter={(changes) => void go(changes, true)}
      onClose={() => void go(CLOSED, true)}
      onOpen={(meeting) => onOpen(meeting, CLOSED)}
    />
  )
}
