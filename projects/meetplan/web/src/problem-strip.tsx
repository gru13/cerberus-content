/** Intent: Say under the top bar why data could not be read. */

/** A red strip with the message of the first failed read, or nothing. */
export function ProblemStrip({ errors }: { errors: (Error | null)[] }): React.ReactNode {
  const error = errors.find((one) => one !== null)
  if (!error) return null
  return (
    <p
      role="alert"
      className="border-b border-red-200 bg-red-50 px-4 py-2 text-sm text-red-800
        dark:border-red-900 dark:bg-red-950 dark:text-red-200"
    >
      {error.message}
    </p>
  )
}
