/** Intent: Stand in for the API in the page tests. */

import { vi } from "vitest"
import type { Meeting, Series } from "../src/api/types"
import type { Refusal, Reply, Sent } from "./fake-bodies"
import { found, overlaps, weekOf } from "./fake-search"
import { PEOPLE, ROOMS, teamMeetings } from "./team"

/** Build an answer with a JSON body. */
function answer(status: number, body: object): Response {
  return new Response(JSON.stringify(body), { status })
}

/** Build the answer for a refused call. */
function refuse({ status, code, message, details = {} }: Refusal): Response {
  return answer(status, { code, message, details })
}

/** A small API in memory. It replaces `fetch`. */
export class FakeApi {
  /** Each call as "METHOD /path". */
  calls: string[] = []
  bodies: unknown[] = []
  meetings: Meeting[] = teamMeetings()
  /** While true, every call fails to reach the API. */
  down = false
  /** What a search for a free time answers. A test sets it. */
  freeTimes: object = { suggestions: [], people: [] }
  /** The one repeat that the fake knows. */
  series: Series = {
    id: 1,
    days: [0],
    start_time: "10:00",
    minutes: 60,
    time_zone: "Asia/Kolkata",
    last_date: "2027-02-15",
  }
  /** True when a search has more results than it gives. */
  more = false
  private nextRefusal: Refusal | null = null
  private held: Promise<void> | null = null

  /** Put this API in the place of `fetch`. */
  constructor() {
    vi.stubGlobal("fetch", this.fetch)
  }

  /** Refuse the next change with this answer. */
  refuseNextChange(refusal: Refusal): void {
    this.nextRefusal = refusal
  }

  /** Let the next changes wait, until the returned function runs. */
  holdChanges(): () => void {
    let release = (): void => {}
    this.held = new Promise<void>((resolve) => {
      release = resolve
    })
    return release
  }

  /** Give the meeting with this title. */
  named(title: string): Meeting {
    const meeting = this.meetings.find((one) => one.title === title)
    if (!meeting) throw new Error(`no meeting called ${title}`)
    return meeting
  }

  /** Answer one call. */
  private fetch = async (path: string, init?: RequestInit): Promise<Response> => {
    const method = init?.method ?? "GET"
    this.calls.push(`${method} ${path}`)
    const sent = typeof init?.body === "string" ? (JSON.parse(init.body) as Sent) : null
    if (sent) this.bodies.push(sent)
    if (this.down) throw new TypeError("fetch failed")
    const url = new URL(path, "http://test")
    if (method === "GET") return this.read(url)
    // Why: a search is a read, so it is not held. A test can still refuse it.
    if (url.pathname === "/api/free-times" && !this.nextRefusal) {
      return answer(200, this.freeTimes)
    }
    if (this.held) await this.held
    if (this.nextRefusal) {
      const refusal = this.nextRefusal
      this.nextRefusal = null
      return refuse(refusal)
    }
    const id = Number(url.pathname.split("/")[3])
    if (url.pathname.startsWith("/api/series")) return this.repeat(method, url, sent!)
    if (method === "DELETE") return this.remove(id, Number(url.searchParams.get("version")))
    if (url.pathname.endsWith("/answer")) return this.answer(id, sent as unknown as Reply)
    return this.save(sent!, method === "PUT" ? id : null)
  }

  /** Answer a question. */
  private read(url: URL): Response {
    const [, , topic, part] = url.pathname.split("/")
    if (topic === "people") return answer(200, { people: PEOPLE })
    if (topic === "rooms") return answer(200, { rooms: ROOMS })
    if (topic === "weeks") return answer(200, weekOf(this.meetings, part!, url.searchParams))
    if (topic === "series") return answer(200, this.series)
    if (topic === "search") {
      return answer(200, { meetings: found(this.meetings, url.searchParams), more: this.more })
    }
    if (part) {
      const meeting = this.meetings.find((one) => one.id === Number(part))
      return meeting ? answer(200, meeting) : this.gone()
    }
    const from = url.searchParams.get("starts_at")!
    const to = url.searchParams.get("ends_at")!
    return answer(200, { meetings: this.meetings.filter((one) => overlaps(one, from, to)) })
  }

  /** Refuse a call for a meeting that is not there. */
  private gone(): Response {
    return refuse({ status: 404, code: "meeting.not_found", message: "There is no meeting." })
  }

  /** Refuse a change that was made from an old version. */
  private changed(): Response {
    const message = "Somebody changed this meeting. Look at it again."
    return refuse({ status: 409, code: "meeting.changed", message })
  }

  /** Make, change, or delete a repeat. The fake touches one meeting of it only. */
  private async repeat(method: string, url: URL, sent: Sent): Promise<Response> {
    if (method === "DELETE") {
      const id = Number(url.searchParams.get("meeting_id"))
      return this.remove(id, Number(url.searchParams.get("version")))
    }
    const saved = this.save(sent, method === "PUT" ? sent.meeting_id! : null)
    if (!saved.ok) return saved
    const meeting = (await saved.json()) as Meeting
    const inRepeat = { ...meeting, series_id: this.series.id }
    this.meetings = this.meetings.map((one) => (one.id === meeting.id ? inRepeat : one))
    return answer(saved.status, { ...this.series, meetings: [inRepeat] })
  }

  /** Save the answer of a person. The version stays. */
  private answer(id: number, sent: Reply): Response {
    const meeting = this.meetings.find((one) => one.id === id)
    if (!meeting) return this.gone()
    if (meeting.version !== sent.version) return this.changed()
    const invitations = meeting.invitations.map((one) =>
      one.person_id === sent.person_id ? { ...one, answer: sent.answer } : one,
    )
    const after = { ...meeting, invitations }
    this.meetings = this.meetings.map((one) => (one === meeting ? after : one))
    return answer(200, after)
  }

  /** Delete one meeting. */
  private remove(id: number, version: number): Response {
    const meeting = this.meetings.find((one) => one.id === id)
    if (!meeting) return this.gone()
    if (meeting.version !== version) return this.changed()
    this.meetings = this.meetings.filter((one) => one !== meeting)
    return new Response(null, { status: 204 })
  }

  /** Create a meeting, or change the one with this id. */
  private save(sent: Sent, id: number | null): Response {
    const old = this.meetings.find((one) => one.id === id)
    if (id !== null && !old) return this.gone()
    if (old && old.version !== sent.version) return this.changed()
    const organiser = old?.organiser_id ?? sent.organiser_id!
    const moved = old?.starts_at !== sent.starts_at || old.ends_at !== sent.ends_at
    const others = sent.person_ids.filter((person) => person !== organiser).sort((a, b) => a - b)
    const invitations = [organiser, ...others].map((person) => {
      const before = old?.invitations.find((one) => one.person_id === person)
      const kept = before && !moved ? before.answer : "waiting"
      return { person_id: person, answer: person === organiser ? "accepted" : kept } as const
    })
    const meeting: Meeting = {
      id: old?.id ?? Math.max(...this.meetings.map((one) => one.id)) + 1,
      title: sent.title.trim(),
      note: sent.note,
      organiser_id: organiser,
      room_id: sent.room_id,
      starts_at: sent.starts_at,
      ends_at: sent.ends_at,
      version: (old?.version ?? 0) + 1,
      invitations,
      series_id: old?.series_id ?? null,
      changed_alone: false,
    }
    this.meetings = [...this.meetings.filter((one) => one !== old), meeting]
    return answer(old ? 200 : 201, meeting)
  }
}
