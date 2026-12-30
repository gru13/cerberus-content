/** Intent: Wait for the team, then show the planner. */

import { Planner } from "@/planner"
import { ProblemStrip } from "@/problem-strip"
import { usePeople, useRooms } from "@/team/queries"

/** The whole page. The planner needs the people and the rooms first. */
export function App(): React.JSX.Element {
  const people = usePeople()
  const rooms = useRooms()

  if (people.data?.length && rooms.data) {
    return <Planner people={people.data} rooms={rooms.data} errors={[people.error, rooms.error]} />
  }
  return (
    <main className="flex h-dvh flex-col">
      <ProblemStrip errors={[people.error, rooms.error]} />
      <p className="m-auto text-sm text-muted-foreground">Loading the calendar…</p>
    </main>
  )
}
