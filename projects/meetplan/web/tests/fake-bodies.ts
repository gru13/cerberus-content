/** Intent: Describe what goes to and from the fake API. */

export type Refusal = {
  status: number
  code: string
  message: string
  details?: Record<string, string>
}

/** The body of a create or a change. */
export type Sent = {
  title: string
  note: string
  organiser_id?: number
  room_id: number | null
  starts_at: string
  ends_at: string
  person_ids: number[]
  version?: number
  meeting_id?: number
  days?: number[]
  last_date?: string
}

/** The body of an answer of a person. */
export type Reply = { person_id: number; answer: "accepted" | "declined"; version: number }
