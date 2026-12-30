/** Intent: Connect the title, the time, and the note to the state of the form. */

import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { errorProps, Field } from "@/meeting/field"
import { lengthProblem, rangeOf } from "@/meeting/form-values"
import type { Draft } from "@/meeting/form-values"
import { TimeFields } from "@/meeting/time-fields"
import type { useMeetingForm } from "@/meeting/use-meeting-form"

// Why: the API refuses longer text.
const TITLE_LENGTH_MAX = 80
const NOTE_LENGTH_MAX = 500

type Props = {
  form: ReturnType<typeof useMeetingForm>["form"]
  /** Why the API refused this part. */
  refusal: string | undefined
}

/** The title, which must not be empty. */
export function TitleField({ form, refusal }: Props): React.JSX.Element {
  return (
    <form.Field
      name="title"
      validators={{ onSubmit: ({ value }) => (value.trim() ? undefined : "Enter a title.") }}
    >
      {(field) => {
        const error = field.state.meta.errors[0] ?? refusal
        return (
          <Field label="Title" id="title" error={error}>
            <Input
              id="title"
              maxLength={TITLE_LENGTH_MAX}
              value={field.state.value}
              autoComplete="off"
              {...errorProps("title", error)}
              onChange={(event) => field.handleChange(event.target.value)}
            />
          </Field>
        )
      }}
    </form.Field>
  )
}

/** The day, the start, and the end, checked together. */
export function WhenField(props: Props & { draft: Draft; zone: string }): React.JSX.Element {
  const { form, draft, zone, refusal } = props
  return (
    <form.Field
      name="end"
      validators={{
        onSubmit: ({ fieldApi }) => lengthProblem(rangeOf(fieldApi.form.state.values, draft, zone)),
      }}
    >
      {(field) => (
        <form.Subscribe selector={(state) => state.values}>
          {(values) => (
            <TimeFields
              values={values}
              zone={zone}
              error={field.state.meta.errors[0] ?? refusal}
              onChange={(name, value) => form.setFieldValue(name, value)}
            />
          )}
        </form.Subscribe>
      )}
    </form.Field>
  )
}

/** The note, which may be empty. */
export function NoteField({ form, refusal }: Props): React.JSX.Element {
  return (
    <form.Field name="note">
      {(field) => (
        <Field label="Note" id="note" error={refusal}>
          <Textarea
            id="note"
            maxLength={NOTE_LENGTH_MAX}
            value={field.state.value}
            {...errorProps("note", refusal)}
            onChange={(event) => field.handleChange(event.target.value)}
          />
        </Field>
      )}
    </form.Field>
  )
}
