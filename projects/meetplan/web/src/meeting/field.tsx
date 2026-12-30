/** Intent: Put a label above one input of the form, and the reason of a refusal below. */

type Props = {
  label: string
  /** The id of the input. */
  id: string
  error?: string
  children: React.ReactNode
}

/** One labelled input. */
export function Field({ label, id, error, children }: Props): React.JSX.Element {
  return (
    <div className="flex min-w-0 flex-col gap-1.5">
      <label htmlFor={id} className="text-xs font-medium text-muted-foreground">
        {label}
      </label>
      {children}
      <FieldError id={`${id}-error`} text={error} />
    </div>
  )
}

/** The reason why a value is refused, or nothing. */
export function FieldError({ id, text }: { id: string; text?: string }): React.ReactNode {
  if (!text) return null
  return (
    <p id={id} role="alert" className="text-xs text-destructive">
      {text}
    </p>
  )
}

/** Give the attributes that connect an input with its reason. */
export function errorProps(id: string, error?: string): React.AriaAttributes {
  return error ? { "aria-invalid": true, "aria-describedby": `${id}-error` } : {}
}
