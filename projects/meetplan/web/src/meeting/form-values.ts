/** Intent: Turn a meeting into the values of the form, and the values back into a meeting. */

import type { Meeting } from "@/api/types"
import type { Save } from "@/meeting/changes"
import { repeatOf } from "@/series/dates"
import type { RepeatKind } from "@/series/dates"
import {
  addDays,
  dateIn,
  minutesBetween,
  minutesOfTime,
  timeIn,
  timeOfMinutes,
  toInstant,
} from "@/time/convert"

const LENGTH_MINUTES_MIN = 15
const LENGTH_MINUTES_MAX = 12 * 60
const FIRST_TIME = "09:00"

/** What the form starts from: a meeting to change, or a day and times for a new one. */
export type Draft = {
  meeting: Meeting | null
  date: string
  start: string
  end: string
  /** The room, the people, and the exact instants of a picked suggestion. */
  picked?: { room: number; people: number[]; range: Range }
}

export type Values = {
  title: string
  note: string
  date: string
  start: string
  end: string
  /** The id of the room as text. Empty means online. */
  room: string
  people: number[]
  /** Only a new meeting can repeat. */
  repeat: RepeatKind
  /** The chosen weekdays of a weekly repeat, without the day of the meeting. */
  weekDays: number[]
  /** The last date of the repeat. Empty means 8 weeks after the day. */
  until: string
}

export type Range = { startsAt: string; endsAt: string }

/** Make the draft of a new meeting of one hour. */
export function newDraft(date: string, start: string): Draft {
  return { meeting: null, date, start, end: timeOfMinutes(minutesOfTime(start) + 60) }
}

/** Make the draft for the button: the next full hour of today, else Monday 09:00. */
export function buttonDraft(monday: string, now: string, zone: string): Draft {
  const today = dateIn(now, zone)
  if (today < monday || today > addDays(monday, 6)) return newDraft(monday, FIRST_TIME)
  const next = Temporal.Instant.from(now).add({ hours: 1 }).toString()
  return newDraft(dateIn(next, zone), `${timeIn(next, zone).slice(0, 2)}:00`)
}

/** Make the draft to change a meeting, with its times in the zone of the viewer. */
export function editDraft(meeting: Meeting, zone: string): Draft {
  return {
    meeting,
    date: dateIn(meeting.starts_at, zone),
    start: timeIn(meeting.starts_at, zone),
    end: timeIn(meeting.ends_at, zone),
  }
}

/** Make the draft of a suggested time, with its times in the zone of the viewer. */
export function suggestionDraft(
  suggestion: { starts_at: string; ends_at: string; room_id: number },
  people: number[],
  zone: string,
): Draft {
  const { starts_at: startsAt, ends_at: endsAt, room_id: room } = suggestion
  return {
    meeting: null,
    date: dateIn(startsAt, zone),
    start: timeIn(startsAt, zone),
    end: timeIn(endsAt, zone),
    picked: { room, people, range: { startsAt, endsAt } },
  }
}

/** Give the first values of the form. A new meeting has the viewer as organiser. */
export function initialValues(draft: Draft, viewerId: number): Values {
  const { meeting, date, start, end, picked } = draft
  const invited = picked?.people.filter((id) => id !== viewerId) ?? []
  return {
    title: meeting?.title ?? "",
    note: meeting?.note ?? "",
    date,
    start,
    end,
    room: (meeting ? meeting.room_id : picked?.room)?.toString() ?? "",
    repeat: "none",
    weekDays: [],
    until: "",
    people: meeting ? meeting.invitations.map((one) => one.person_id) : [viewerId, ...invited],
  }
}

/** Tell if the end is on the day after the start. */
export function endsNextDay({ start, end }: Values): boolean {
  return start !== "" && end !== "" && end <= start
}

/**
 * Give the instants of the day and times of the form.
 *
 * Functional: Gives null while a field is empty. Unchanged times keep the instants of the
 * meeting, so nobody has to answer again.
 */
export function rangeOf(values: Values, draft: Draft, zone: string): Range | null {
  const { date, start, end } = values
  if (!date || !start || !end) return null
  const { meeting, picked } = draft
  if (date === draft.date && start === draft.start && end === draft.end) {
    if (meeting) return { startsAt: meeting.starts_at, endsAt: meeting.ends_at }
    // Why: when the clock goes back, one local time names two instants.
    if (picked) return picked.range
  }
  const endDate = endsNextDay(values) ? addDays(date, 1) : date
  return { startsAt: toInstant(date, start, zone), endsAt: toInstant(endDate, end, zone) }
}

/** Say what is wrong with the length of a meeting, or nothing. */
export function lengthProblem(range: Range | null): string | undefined {
  if (!range) return "Enter the day and both times."
  const minutes = minutesBetween(range.startsAt, range.endsAt)
  if (minutes < LENGTH_MINUTES_MIN) return "A meeting lasts at least 15 minutes."
  if (minutes > LENGTH_MINUTES_MAX) return "A meeting lasts at most 12 hours."
  return undefined
}

/** Give the end that keeps the length when the start changes. */
export function movedEnd(start: string, end: string, newStart: string): string {
  if (!start || !end || !newStart) return end
  const length = minutesOfTime(end) - minutesOfTime(start)
  return timeOfMinutes(minutesOfTime(newStart) + length)
}

/** Make what the API gets. The organiser of a meeting never changes. */
export function saveOf(
  values: Values,
  range: Range,
  draft: Draft,
  viewerId: number,
  later = false,
): Save {
  const fields = {
    title: values.title.trim(),
    note: values.note,
    room_id: values.room === "" ? null : Number(values.room),
    starts_at: range.startsAt,
    ends_at: range.endsAt,
    person_ids: values.people,
  }
  const { meeting } = draft
  if (!meeting) return { ...fields, id: null, organiser_id: viewerId, repeat: repeatOf(values) }
  const laterOf = later ? (meeting.series_id ?? undefined) : undefined
  return { ...fields, id: meeting.id, version: meeting.version, laterOf }
}
