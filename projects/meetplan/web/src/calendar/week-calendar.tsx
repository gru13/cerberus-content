/** Intent: Fit the calendar to the screen: all days side by side, or one day on a phone. */

import type { Meeting, Room } from "@/api/types"
import { Calendar } from "@/calendar/calendar"
import type { Times } from "@/calendar/drag-math"
import { DayPicker } from "@/calendar/day-head"
import { phoneDay } from "@/calendar/days"
import { weekDates } from "@/time/convert"
import type { WeekView } from "@/week-view"

type Props = {
  view: WeekView
  rooms: Room[]
  hidden: (number | null)[]
  phone: boolean
  weekend: boolean
  /** True while the meeting sheet covers the lower part of a phone. */
  sheet: boolean
  onCreate: (date: string, time: string) => void
  /** The meetings with a change on its way. */
  pending: number[]
  onChange: (meeting: Meeting, times: Times) => void
}

/** The calendar of the viewed week, without the meetings of hidden rooms. */
export function WeekCalendar(props: Props): React.JSX.Element {
  const { view, rooms, hidden, phone, weekend, sheet, onCreate } = props
  const { monday, today, viewer, meetings, address, go } = view
  const zone = viewer.time_zone
  const day = phoneDay(monday, address.day, today)
  const picker = phone && (
    <DayPicker
      monday={monday}
      day={day}
      today={today}
      zone={zone}
      meetings={meetings}
      onPick={(picked) => go({ day: picked, week: monday })}
    />
  )

  return (
    <Calendar
      dates={phone ? [day] : weekDates(monday).slice(0, weekend ? 7 : 5)}
      picker={picker}
      loading={view.loading}
      sheet={sheet}
      meetings={meetings.filter((meeting) => !hidden.includes(meeting.room_id))}
      rooms={rooms}
      zone={zone}
      viewerId={viewer.id}
      now={view.now}
      workStart={viewer.work_start}
      workEnd={viewer.work_end}
      openId={address.meeting}
      onOpen={(meeting) => go({ meeting })}
      onCreate={onCreate}
      pending={props.pending}
      onChange={props.onChange}
    />
  )
}
