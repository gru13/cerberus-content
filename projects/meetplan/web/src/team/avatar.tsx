/** Intent: Show a person as a round black mark with the first letter. */

/** The first letter of a name in a circle. The name is beside it, so it is not read out. */
export function Avatar({ name }: { name: string }): React.JSX.Element {
  return (
    <span
      aria-hidden="true"
      className="flex size-6 shrink-0 items-center justify-center rounded-full bg-primary
        text-[11px] font-semibold text-primary-foreground"
    >
      {name.slice(0, 1).toUpperCase()}
    </span>
  )
}
