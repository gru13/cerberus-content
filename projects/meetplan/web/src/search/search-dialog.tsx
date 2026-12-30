/** Intent: Put the search for meetings into a dialog. */

import { useEffect, useRef, useState } from "react"
import type { Meeting, Person, Room } from "@/api/types"
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog"
import { FilterFields } from "@/search/filter-fields"
import { useSearchMeetings } from "@/search/query"
import type { Filters } from "@/search/query"
import { SearchResults } from "@/search/search-results"

/** The search waits until the person stops typing for this long. */
const TYPING_MILLISECONDS = 250

type Props = {
  filters: Filters
  people: Person[]
  rooms: Room[]
  zone: string
  onFilter: (changes: Filters) => void
  onClose: () => void
  onOpen: (meeting: Meeting) => void
}

/** Hold the typed text, and hand it on when the typing pauses. */
function useTypedText({ filters, onFilter }: Props): [string, (text: string) => void] {
  const [text, setText] = useState(filters.q ?? "")
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined)
  useEffect(() => () => clearTimeout(timer.current), [])
  const type = (next: string): void => {
    setText(next)
    clearTimeout(timer.current)
    timer.current = setTimeout(() => onFilter({ q: next || undefined }), TYPING_MILLISECONDS)
  }
  return [text, type]
}

/** The fields, and below them what was found. */
export function SearchDialog(props: Props): React.JSX.Element {
  const { filters, onFilter } = props
  const [text, setText] = useTypedText(props)
  const found = useSearchMeetings(filters)
  const opened = useRef(false)
  const clear = (): void => {
    setText("")
    onFilter({ q: undefined, who: undefined, room: undefined, when: undefined })
  }

  return (
    <Dialog open onOpenChange={(open) => !open && props.onClose()}>
      <DialogContent
        // Why: after a result is opened, the details take the focus.
        finalFocus={() => !opened.current}
        className="flex h-dvh max-w-full flex-col overflow-x-hidden overflow-y-auto rounded-none
          motion-reduce:animate-none sm:h-[min(40rem,calc(100dvh-2rem))] sm:max-w-xl
          sm:rounded-xl"
      >
        <DialogTitle>Search meetings</DialogTitle>
        <FilterFields {...props} text={text} onText={setText} />
        <SearchResults
          found={found}
          words={filters.q ?? ""}
          people={props.people}
          rooms={props.rooms}
          zone={props.zone}
          onClear={clear}
          onOpen={(meeting) => {
            opened.current = true
            props.onOpen(meeting)
          }}
        />
      </DialogContent>
    </Dialog>
  )
}
