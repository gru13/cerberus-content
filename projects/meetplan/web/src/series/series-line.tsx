/** Intent: Say in the details how a meeting repeats. */

import { useQuery } from "@tanstack/react-query"
import { RepeatIcon } from "lucide-react"
import { request } from "@/api/client"
import { queryKeys } from "@/api/keys"
import type { Meeting, Series } from "@/api/types"
import { rhythmText } from "@/series/dates"
import { cityName, dateText } from "@/time/text"

/** The rhythm and the last date, and if this meeting was changed on its own. */
export function SeriesLine({ meeting, zone }: { meeting: Meeting; zone: string }) {
  const id = meeting.series_id!
  const { data: series, error } = useQuery({
    queryKey: queryKeys.series(id),
    queryFn: () => request<Series>(`/api/series/${id}`),
  })
  // Why: the days belong to the zone of the organiser.
  const where = series && series.time_zone !== zone ? `, ${cityName(series.time_zone)} days` : ""
  return (
    <div className="flex items-start gap-2 text-muted-foreground">
      <RepeatIcon aria-hidden="true" className="mt-0.5 size-3.5 shrink-0" />
      <p>
        {series
          ? `${rhythmText(series.days)} until ${dateText(series.last_date)}${where}`
          : (error?.message ?? "Repeats")}
        {meeting.changed_alone && <span className="block">Changed on its own</span>}
      </p>
    </div>
  )
}
