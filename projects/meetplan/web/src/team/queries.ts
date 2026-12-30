/** Intent: Read the people and the rooms from the API. */

import { useQuery } from "@tanstack/react-query"
import type { UseQueryResult } from "@tanstack/react-query"
import { request } from "@/api/client"
import { queryKeys } from "@/api/keys"
import type { Person, Room } from "@/api/types"

/** Read all people of the team, in the order of their id. */
export function usePeople(): UseQueryResult<Person[]> {
  return useQuery({
    queryKey: queryKeys.people,
    queryFn: async () => (await request<{ people: Person[] }>("/api/people")).people,
  })
}

/** Read all rooms, in the order of their id. */
export function useRooms(): UseQueryResult<Room[]> {
  return useQuery({
    queryKey: queryKeys.rooms,
    queryFn: async () => (await request<{ rooms: Room[] }>("/api/rooms")).rooms,
  })
}
