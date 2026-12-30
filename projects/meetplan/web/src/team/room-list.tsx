/** Intent: Let the person hide and show the meetings of each room. */

import type { Room } from "@/api/types"
import { FOCUS } from "@/lib/focus"
import { roomClass } from "@/team/room-style"

type Props = {
  rooms: Room[]
  /** The rooms that are hidden. Null stands for online. */
  hidden: (number | null)[]
  onToggle: (roomId: number | null) => void
}

/** One button for each room, and one for online. A pressed button means shown. */
export function RoomList({ rooms, hidden, onToggle }: Props): React.JSX.Element {
  const entries = [
    ...rooms.map((room) => ({ id: room.id, name: room.name, detail: `${room.seats} seats` })),
    { id: null, name: "Online", detail: "no room" },
  ]
  return (
    <section aria-labelledby="rooms-title" className="flex flex-col gap-1 p-4">
      <h2 id="rooms-title" className="mb-1 text-xs font-semibold text-muted-foreground uppercase">
        Rooms
      </h2>
      {entries.map((entry) => {
        const shown = !hidden.includes(entry.id)
        return (
          <button
            key={entry.name}
            type="button"
            aria-pressed={shown}
            onClick={() => onToggle(entry.id)}
            className={`${roomClass(rooms, entry.id)} -mx-2 flex cursor-pointer items-center
              gap-2.5 rounded-lg px-2 py-1.5 text-left text-sm hover:bg-muted ${FOCUS}
              ${shown ? "" : "text-muted-foreground"}`}
          >
            <span
              aria-hidden="true"
              className={`size-3 rounded-[4px] border-2 border-room ${shown ? "bg-room" : ""}`}
            />
            <span className="flex-1">{entry.name}</span>
            <span className="text-xs text-muted-foreground tabular-nums">{entry.detail}</span>
          </button>
        )
      })}
    </section>
  )
}
