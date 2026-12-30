/** Intent: Offer the times at which everyone is free. */

import type { Person, Room } from "@/api/types"
import { localTimes } from "@/free-times/local-times"
import type { Suggestion } from "@/free-times/queries"
import { FOCUS } from "@/lib/focus"
import { roomClass, roomName } from "@/team/room-style"
import { whenText } from "@/time/text"

type Props = {
  suggestions: Suggestion[]
  /** The chosen people. */
  people: Person[]
  rooms: Room[]
  zone: string
  selected: Suggestion | null
  onShow: (suggestion: Suggestion) => void
  onPick: (suggestion: Suggestion) => void
}

/** One button for each time. Pointing at it shows it on the bars. */
export function SuggestionList(props: Props): React.JSX.Element {
  const { suggestions, people, rooms, zone } = props
  if (!suggestions.length) {
    return (
      <p className="text-sm text-muted-foreground">
        No time fits everyone. Try a shorter meeting, more days, or fewer people.
      </p>
    )
  }
  return (
    <ul className="flex flex-col gap-2">
      {suggestions.map((one) => {
        const seats = rooms.find((room) => room.id === one.room_id)?.seats
        const others = localTimes(one.starts_at, people, zone)
        return (
          <li key={one.starts_at}>
            <button
              type="button"
              onClick={() => props.onPick(one)}
              onPointerEnter={() => props.onShow(one)}
              onFocus={() => props.onShow(one)}
              className={`w-full cursor-pointer rounded-lg border px-3 py-2 text-left text-sm
                hover:border-emerald-600 hover:bg-emerald-50 ${FOCUS}
                dark:hover:border-emerald-500 dark:hover:bg-emerald-950
                ${one === props.selected ? "border-emerald-600 bg-emerald-50" : ""}
                ${one === props.selected ? "dark:border-emerald-500 dark:bg-emerald-950" : ""}`}
            >
              <span className="block font-medium tabular-nums">
                {whenText(one.starts_at, one.ends_at, zone)}
              </span>
              <span className={`${roomClass(rooms, one.room_id)} flex items-center gap-2 text-xs`}>
                <span aria-hidden="true" className="size-2.5 rounded-[3px] bg-room" />
                {roomName(rooms, one.room_id)}, {seats} seats
              </span>
              {others && <span className="block text-xs text-muted-foreground">{others}</span>}
            </button>
          </li>
        )
      })}
    </ul>
  )
}
