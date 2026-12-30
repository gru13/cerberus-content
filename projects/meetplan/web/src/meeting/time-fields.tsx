/** Intent: Ask for the day and the times of a meeting. */

import { Input } from "@/components/ui/input"
import { Field, FieldError } from "@/meeting/field"
import { endsNextDay, movedEnd } from "@/meeting/form-values"
import type { Values } from "@/meeting/form-values"
import { cityName } from "@/time/text"

type Props = {
  values: Values
  zone: string
  error?: string
  onChange: (name: "date" | "start" | "end", value: string) => void
}

/** Day, start, and end. A new start moves the end, so the length stays. */
export function TimeFields({ values, zone, error, onChange }: Props): React.JSX.Element {
  const described = error ? { "aria-invalid": true, "aria-describedby": "time-error" } : {}
  return (
    <div className="flex flex-col gap-1.5">
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-[1.4fr_1fr_1fr]">
        <div className="col-span-2 sm:col-span-1">
          <Field label="Day" id="date">
            <Input
              id="date"
              type="date"
              value={values.date}
              {...described}
              onChange={(event) => onChange("date", event.target.value)}
            />
          </Field>
        </div>
        <Field label="Starts" id="start">
          <Input
            id="start"
            type="time"
            step={900}
            value={values.start}
            {...described}
            onChange={(event) => {
              const start = event.target.value
              onChange("end", movedEnd(values.start, values.end, start))
              onChange("start", start)
            }}
          />
        </Field>
        <Field label="Ends" id="end">
          <Input
            id="end"
            type="time"
            step={900}
            value={values.end}
            {...described}
            onChange={(event) => onChange("end", event.target.value)}
          />
        </Field>
      </div>
      <p className="text-xs text-muted-foreground">
        Times are in {cityName(zone)} time.
        {endsNextDay(values) && " Ends the next day."}
      </p>
      <FieldError id="time-error" text={error} />
    </div>
  )
}
