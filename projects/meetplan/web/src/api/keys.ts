/** Intent: Name the cached data of the page. */

export const queryKeys = {
  people: ["people"],
  rooms: ["rooms"],
  /** All weeks, to refresh them together. */
  weeks: ["weeks"],
  /** One local week of one person in one time zone. */
  week: (monday: string, personId: number, zone: string) => ["weeks", monday, personId, zone],
  /** All single meetings, to refresh them together. */
  meetings: ["meetings"],
  meeting: (id: number) => ["meetings", id],
  /** All questions about a time, to refresh them together. */
  overlaps: ["overlaps"],
  /** The meetings of the team at one time. */
  overlap: (startsAt: string, endsAt: string) => ["overlaps", startsAt, endsAt],
  /** All repeats, to refresh them together. */
  allSeries: ["series"],
  series: (id: number) => ["series", id],
  /** All searches for meetings, to refresh them together. */
  searches: ["search"],
  search: (query: string) => ["search", query],
  /** All searches for a free time, to refresh them together. */
  freeTimes: ["free-times"],
  /** One search, by what it asks. */
  freeTime: (question: object) => ["free-times", question],
}
