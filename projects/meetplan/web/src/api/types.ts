/** Intent: Describe the data that the API sends. */

/** One person of the team. The working hours are local, such as "09:00". */
export type Person = {
  id: number
  name: string
  time_zone: string
  work_start: string
  work_end: string
}

export type Room = {
  id: number
  name: string
  seats: number
}

export type Answer = "waiting" | "accepted" | "declined"

export type Invitation = {
  person_id: number
  answer: Answer
}

/** One meeting on one date. The times are UTC. No room means that it is online. */
export type Meeting = {
  id: number
  title: string
  note: string
  organiser_id: number
  room_id: number | null
  starts_at: string
  ends_at: string
  /** Grows with every change. A change must name the version that it was made from. */
  version: number
  /** The repeat that this meeting is a date of, or null. */
  series_id: number | null
  /** True for a date of a repeat that was changed on its own. */
  changed_alone: boolean
  /** The organiser is always first, and always accepted. */
  invitations: Invitation[]
}

/** The meetings of one person in one local week, in the order of their start. */
export type Week = {
  monday: string
  time_zone: string
  meetings: Meeting[]
}

/** How a meeting repeats. The days (0 is Monday) and the start are local to the zone. */
export type Series = {
  id: number
  days: number[]
  start_time: string
  minutes: number
  time_zone: string
  last_date: string
}
