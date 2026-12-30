/** Intent: Draw one day of one person as a bar. */

import type { Person } from "@/api/types"
import { barPart } from "@/free-times/bars"
import type { BarPart, Interval } from "@/free-times/bars"
import type { PersonTimes } from "@/free-times/queries"
import { Avatar } from "@/team/avatar"
import { cityName, timeRangeText } from "@/time/text"

type Props = {
  person: Person
  times: PersonTimes | undefined
  window: Interval
  zone: string
  /** The selected suggestion, drawn as a band. */
  selected: Interval | null
}

/** Give the style that puts a part at its place. */
function place({ left, width }: BarPart): React.CSSProperties {
  return { left: `${left}%`, width: `${width}%` }
}

/** Three shades show outside of working hours, free, and busy. */
export function PersonBar({ person, times, window, zone, selected }: Props): React.JSX.Element {
  const range = (time: Interval): string => timeRangeText(time.starts_at, time.ends_at, zone)
  const working = (times?.working ?? []).flatMap((time) => {
    const part = barPart(time, window)
    return part ? [{ time, part }] : []
  })
  const band = selected && barPart(selected, window)
  return (
    <li className="grid items-center gap-x-3 gap-y-1 sm:grid-cols-[8.5rem_minmax(0,1fr)]">
      <p className="flex items-center gap-2 text-sm">
        <Avatar name={person.name} />
        <span className="leading-tight">
          {person.name}
          <span className="ml-1.5 text-xs text-muted-foreground sm:ml-0 sm:block">
            {cityName(person.time_zone)}
          </span>
        </span>
      </p>
      <div
        role="group"
        aria-label={`Day of ${person.name}`}
        className="relative h-8 rounded-md bg-neutral-200 dark:bg-neutral-700"
      >
        <span className="sr-only">
          {working.length
            ? `Works ${working.map(({ time }) => range(time)).join(" and ")}`
            : "Does not work in these hours"}
        </span>
        {working.map(({ time, part }) => (
          <span
            key={time.starts_at}
            data-testid="working"
            className="absolute inset-y-0.5 rounded-[3px] bg-white dark:bg-neutral-500"
            style={place(part)}
          />
        ))}
        {times?.busy.map((time) => {
          const part = barPart(time, window)
          const label = `Busy ${range(time)}: ${time.title}`
          return (
            part && (
              <span
                key={time.starts_at + time.title}
                role="img"
                aria-label={label}
                title={label}
                className="absolute inset-y-1 overflow-hidden rounded-[3px] border border-white
                  bg-neutral-600 dark:border-neutral-500 dark:bg-neutral-200"
                style={place(part)}
              />
            )
          )
        })}
        {band && (
          <span
            data-testid="band"
            aria-hidden="true"
            className="pointer-events-none absolute -inset-y-1.5 border-x-2 border-emerald-600
              bg-emerald-400/35 dark:border-emerald-400"
            style={place(band)}
          />
        )}
      </div>
    </li>
  )
}
