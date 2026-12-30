/** Intent: Keep the rooms and the open meeting beside the calendar. */

import { useEffect } from "react"
import type { Person, Room } from "@/api/types"
import { Details } from "@/meeting/details"
import type { DetailsActions } from "@/meeting/details"
import { RoomList } from "@/team/room-list"

const SHEET =
  "fixed inset-x-0 bottom-0 z-40 max-h-[60dvh] overflow-y-auto overscroll-contain " +
  "rounded-t-2xl border-t bg-background shadow-[0_-8px_30px_rgb(0_0_0/0.16)]"

type Props = DetailsActions & {
  ref: React.RefObject<HTMLElement | null>
  people: Person[]
  rooms: Room[]
  zone: string
  viewerId: number
  openId: number | undefined
  /** On a phone, the open meeting is a sheet at the bottom of the screen. */
  phone: boolean
  hidden: (number | null)[]
  onToggleRoom: (roomId: number | null) => void
}

/** The rooms, and below them the open meeting or a hint. */
export function SidePanel(props: Props): React.JSX.Element {
  const { ref, openId, phone, hidden, onToggleRoom, ...rest } = props
  const sheet = phone && openId !== undefined
  // Why: on a narrow screen the panel is below the calendar, maybe out of sight.
  useEffect(() => {
    if (openId !== undefined && !phone) ref.current?.scrollIntoView?.({ block: "nearest" })
  }, [openId, phone, ref])

  return (
    <aside
      ref={ref}
      tabIndex={-1}
      aria-label="Side panel"
      className="min-h-0 border-t outline-none lg:overflow-y-auto lg:border-t-0 lg:border-l"
    >
      <RoomList rooms={rest.rooms} hidden={hidden} onToggle={onToggleRoom} />
      <div className={sheet ? SHEET : "border-t"}>
        {openId === undefined ? (
          <p className="p-4 text-sm text-muted-foreground">Click a meeting to see who is coming.</p>
        ) : (
          <Details key={openId} id={openId} {...rest} />
        )}
      </div>
    </aside>
  )
}
