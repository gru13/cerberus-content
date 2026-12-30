/** Intent: Choose if and how a new meeting repeats. */

import { Input } from "@/components/ui/input"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { FOCUS } from "@/lib/focus"
import { errorProps, Field, FieldError } from "@/meeting/field"
import type { useMeetingForm } from "@/meeting/use-meeting-form"
import { countText, daysOf, repeatProblem, untilOf, weekdayOf } from "@/series/dates"
import type { RepeatKind, RepeatValues } from "@/series/dates"
import { addDays } from "@/time/convert"

const DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
const KINDS: [RepeatKind, string][] = [
  ["none", "Does not repeat"],
  ["weekday", "Every weekday"],
  ["weekly", "Every week on ..."],
]

type Form = ReturnType<typeof useMeetingForm>["form"]

/** Seven toggles. The day of the meeting is always on. */
function DayToggles({ form, values }: { form: Form; values: RepeatValues }): React.JSX.Element {
  const chosen = daysOf(values)
  const own = weekdayOf(values.date)
  const toggle = (day: number): void => {
    const picked = values.weekDays
    const next = picked.includes(day) ? picked.filter((one) => one !== day) : [...picked, day]
    form.setFieldValue("weekDays", next)
  }
  return (
    <div role="group" aria-label="Days" className="flex flex-wrap gap-1.5">
      {DAY_NAMES.map((name, day) => (
        <button
          key={name}
          type="button"
          aria-label={name}
          aria-pressed={chosen.includes(day)}
          disabled={day === own}
          onClick={() => toggle(day)}
          className={`size-8 cursor-pointer rounded-full border text-xs font-medium
            aria-pressed:border-primary aria-pressed:bg-primary
            aria-pressed:text-primary-foreground disabled:cursor-default ${FOCUS}`}
        >
          {name.slice(0, 1)}
        </button>
      ))}
    </div>
  )
}

/** The select, and for a repeat its days, its last date, and the number of meetings. */
function RepeatInputs({ form, values }: { form: Form; values: RepeatValues }) {
  const reason = repeatProblem(values)
  const repeats = values.repeat !== "none" && values.date !== ""
  return (
    <div className="flex flex-col gap-2">
      <Field label="Repeat" id="repeat" error={reason}>
        <NativeSelect
          id="repeat"
          className="w-full"
          value={values.repeat}
          {...errorProps("repeat", reason)}
          onChange={(event) => {
            const kind = KINDS.find(([value]) => value === event.target.value)
            form.setFieldValue("repeat", kind?.[0] ?? "none")
          }}
        >
          {KINDS.map(([value, label]) => (
            <NativeSelectOption key={value} value={value}>
              {label}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      </Field>
      {repeats && values.repeat === "weekly" && <DayToggles form={form} values={values} />}
      {repeats && (
        <Field label="Until" id="until">
          <Input
            id="until"
            type="date"
            min={values.date}
            max={addDays(values.date, 365)}
            value={untilOf(values)}
            onChange={(event) => form.setFieldValue("until", event.target.value)}
          />
        </Field>
      )}
      <p aria-live="polite" className="text-xs text-muted-foreground empty:hidden">
        {repeats && !reason ? countText(values) : null}
      </p>
    </div>
  )
}

/** The repeat of a new meeting, with a reason when the day does not fit. */
export function RepeatField(props: { form: Form; refusal?: string }): React.JSX.Element {
  const { form, refusal } = props
  return (
    <form.Field
      name="repeat"
      validators={{ onSubmit: ({ fieldApi }) => repeatProblem(fieldApi.form.state.values) }}
    >
      {() => (
        <form.Subscribe selector={(state) => state.values}>
          {(values) => (
            <>
              <RepeatInputs form={form} values={values} />
              <FieldError id="repeat-refusal" text={refusal} />
            </>
          )}
        </form.Subscribe>
      )}
    </form.Field>
  )
}
