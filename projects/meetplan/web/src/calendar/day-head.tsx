/** Intent: Head the calendar with the days, or with the day buttons of a phone. */

import type { Meeting } from "@/api/types"
import { hasMeeting } from "@/calendar/days"
import { FOCUS } from "@/lib/focus"
import { weekDates } from "@/time/convert"
import { dayText, weekdayText } from "@/time/text"

/** Give the day number of a date. */
function dayNumber(date: string): number {
  return Temporal.PlainDate.from(date).day
}

/** The name and the number of one day. Today's number is in a black circle. */
export function DayHead({ date, today }: { date: string; today: string }): React.JSX.Element {
  const isToday = date === today
  return (
    <div
      aria-current={isToday ? "date" : undefined}
      className="flex min-w-0 flex-col items-center gap-0.5 border-l py-2"
    >
      <span className="text-xs font-medium text-muted-foreground">{weekdayText(date)}</span>
      <span
        className={`flex size-9 items-center justify-center rounded-full text-[22px] leading-none
          font-medium tabular-nums ${isToday ? "bg-primary text-primary-foreground" : ""}`}
      >
        {dayNumber(date)}
      </span>
    </div>
  )
}

type PickerProps = {
  monday: string
  day: string
  today: string
  zone: string
  meetings: Meeting[]
  onPick: (date: string) => void
}

/** Seven day buttons in one line. A dot marks a day with meetings. */
export function DayPicker(props: PickerProps): React.JSX.Element {
  return (
    <div role="group" aria-label="Day" className="grid grid-cols-7 gap-1 p-2">
      {weekDates(props.monday).map((date) => {
        const busy = hasMeeting(props.meetings, date, props.zone)
        const picked = date === props.day
        const today = date === props.today ? "font-bold underline underline-offset-4" : ""
        return (
          <button
            key={date}
            type="button"
            aria-label={`${dayText(date)}${busy ? ", has meetings" : ""}`}
            aria-pressed={picked}
            onClick={() => props.onPick(date)}
            className={`flex cursor-pointer flex-col items-center gap-1 rounded-lg py-1.5 ${FOCUS}
              ${picked ? "bg-primary text-primary-foreground" : "hover:bg-muted"}`}
          >
            <span className="text-[11px] opacity-70">{weekdayText(date)}</span>
            <span className={`text-base leading-none tabular-nums ${today}`}>
              {dayNumber(date)}
            </span>
            <span className={`size-1 rounded-full ${busy ? "bg-current" : ""}`} />
          </button>
        )
      })}
    </div>
  )
}
