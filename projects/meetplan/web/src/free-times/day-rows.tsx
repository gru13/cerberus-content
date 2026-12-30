/** Intent: Show one local day of the viewer for every chosen person. */

import type { Person } from "@/api/types"
import { usePhone } from "@/calendar/use-phone"
import { barPosition, barWindow } from "@/free-times/bars"
import type { Interval } from "@/free-times/bars"
import { PersonBar } from "@/free-times/person-bar"
import type { PersonTimes } from "@/free-times/queries"
import { FOCUS } from "@/lib/focus"
import { toInstant } from "@/time/convert"
import { dayText } from "@/time/text"

type Props = {
  dates: string[]
  date: string
  onDate: (date: string) => void
  people: Person[]
  times: PersonTimes[]
  zone: string
  selected: Interval | null
}

/** Small tabs for the searched days, only when there is more than one. */
function DayTabs({ dates, date, onDate }: Pick<Props, "dates" | "date" | "onDate">) {
  if (dates.length < 2) return null
  return (
    <div role="group" aria-label="Shown day" className="flex flex-wrap gap-1">
      {dates.map((one) => (
        <button
          key={one}
          type="button"
          aria-pressed={one === date}
          onClick={() => onDate(one)}
          className={`cursor-pointer rounded-full border px-2.5 py-0.5 text-xs
            aria-pressed:border-primary aria-pressed:bg-primary
            aria-pressed:text-primary-foreground ${FOCUS}`}
        >
          {dayText(one)}
        </button>
      ))}
    </div>
  )
}

/** The hours above the bars, at their real places also on a clock-change day. */
function Hours({ date, zone, window }: { date: string; zone: string; window: Interval }) {
  const step = 3
  const hours = Array.from({ length: 24 / step }, (_, index) => index * step)
  const places = hours.map((hour) => {
    const label = String(hour).padStart(2, "0")
    return { label, left: barPosition(toInstant(date, `${label}:00`, zone), window) }
  })
  return (
    <div aria-hidden="true" className="grid gap-x-3 sm:grid-cols-[8.5rem_minmax(0,1fr)]">
      <span className="max-sm:hidden" />
      <div className="relative h-4 text-[11px] text-muted-foreground tabular-nums">
        {places
          .filter(({ left }) => left >= 0 && left < 100)
          .map(({ label, left }) => (
            <span key={label} className="absolute" style={{ left: `${left}%` }}>
              {label}
            </span>
          ))}
      </div>
    </div>
  )
}

const KINDS = [
  ["Free", "border bg-white dark:bg-neutral-500"],
  ["Outside working hours", "bg-neutral-200 dark:bg-neutral-700"],
  ["Busy", "bg-neutral-600 dark:bg-neutral-200"],
] as const

/** What the colours of the bars mean. */
function Legend(): React.JSX.Element {
  return (
    <ul aria-label="Colours" className="flex flex-wrap gap-x-4 gap-y-1">
      {KINDS.map(([label, colour]) => (
        <li key={label} className="flex items-center gap-1.5 text-xs text-muted-foreground">
          <span aria-hidden="true" className={`size-3 rounded-[3px] ${colour}`} />
          {label}
        </li>
      ))}
    </ul>
  )
}

/** The tabs, the hours, and one bar for each person. A phone shows 06:00 to 22:00. */
export function DayRows(props: Props): React.JSX.Element {
  const { date, zone, people, times, selected } = props
  const window = barWindow(date, zone, usePhone())
  return (
    <section
      aria-label="Days of the people"
      // Why: the bars stay in view while the person goes down a long list.
      className="flex min-w-0 flex-col gap-2 bg-popover md:sticky md:-top-4 md:z-10 md:-mt-4
        md:pt-4"
    >
      <DayTabs dates={props.dates} date={date} onDate={props.onDate} />
      <Hours date={date} zone={zone} window={window} />
      <ul className="flex flex-col gap-3">
        {people.map((person) => (
          <PersonBar
            key={person.id}
            person={person}
            times={times.find((one) => one.person_id === person.id)}
            window={window}
            zone={zone}
            selected={selected}
          />
        ))}
      </ul>
      <Legend />
    </section>
  )
}
