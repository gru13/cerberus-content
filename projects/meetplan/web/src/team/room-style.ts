/** Intent: Name a room and pick its colors. */

import type { Room } from "@/api/types"

/** Give the name of the room of a meeting. No room means that it is online. */
export function roomName(rooms: Room[], roomId: number | null): string {
  if (roomId === null) return "Online"
  return rooms.find((room) => room.id === roomId)?.name ?? "Unknown room"
}

/** Give the class that sets the colors of a room, such as "room-neem". */
export function roomClass(rooms: Room[], roomId: number | null): string {
  return `room-${roomName(rooms, roomId).toLowerCase()}`
}
