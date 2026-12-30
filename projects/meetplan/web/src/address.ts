/** Intent: Keep what a link must show in the search part of the address. */

import { useNavigate, useSearch } from "@tanstack/react-router"
import { useCallback } from "react"
import { isDate } from "@/time/convert"

/** The values of the address. A missing value has a fallback on the page. */
export type Address = {
  week?: string
  person?: number
  meeting?: number
  day?: string
  /** 1 while the search for a free time is open. */
  find?: 1
  /** 1 while the search for meetings is open. */
  search?: 1
  /** The words, the person, the room, and the time of that search. */
  q?: string
  who?: number
  room?: number | "online"
  when?: "past"
}

/** Give a value as a date, or nothing. */
function dateValue(value: unknown): string | undefined {
  return typeof value === "string" && isDate(value) ? value : undefined
}

/** Give a value as an id, or nothing. */
function idValue(value: unknown): number | undefined {
  return typeof value === "number" && Number.isSafeInteger(value) && value > 0 ? value : undefined
}

/** Give a value as words. A number typed into the address counts as words too. */
function textValue(value: unknown): string | undefined {
  if (typeof value !== "string" && typeof value !== "number") return undefined
  return String(value) || undefined
}

/**
 * Check the search part of the address.
 *
 * Functional: A wrong value counts as missing.
 * Technical: Names every key, so a wrong value of the address does not stay.
 */
export function parseAddress(search: Record<string, unknown>): Address {
  return {
    week: dateValue(search.week),
    person: idValue(search.person),
    meeting: idValue(search.meeting),
    day: dateValue(search.day),
    find: search.find === 1 ? 1 : undefined,
    search: search.search === 1 ? 1 : undefined,
    q: textValue(search.q),
    who: idValue(search.who),
    room: search.room === "online" ? "online" : idValue(search.room),
    when: search.when === "past" ? "past" : undefined,
  }
}

/** Read the address, and give a way to go to a changed one. */
export function useAddress(): [Address, (changes: Address, replace?: boolean) => Promise<void>] {
  const address = useSearch({ from: "/" })
  const navigate = useNavigate()
  const go = useCallback(
    (changes: Address, replace = false) =>
      navigate({ to: "/", search: (before) => ({ ...before, ...changes }), replace }),
    [navigate],
  )
  return [address, go]
}
