/** Intent: Remember which rooms are hidden. */

import { useState } from "react"

type Filter = { hidden: (number | null)[]; toggleRoom: (room: number | null) => void }

/** Give the hidden rooms (null stands for online), and a way to hide or show one. */
export function useRoomFilter(): Filter {
  const [hidden, setHidden] = useState<(number | null)[]>([])
  const toggleRoom = (room: number | null): void =>
    setHidden(hidden.includes(room) ? hidden.filter((one) => one !== room) : [...hidden, room])
  return { hidden, toggleRoom }
}
