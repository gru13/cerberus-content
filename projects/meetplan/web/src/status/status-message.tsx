/** Intent: Say for a short time how an action went. */

import { useEffect } from "react"

const SHOWN_MILLISECONDS = 5000
/** A problem takes longer to read. */
const PROBLEM_MILLISECONDS = 8000

/** A message to show. A new object starts the time again. */
export type Notice = { text: string; problem?: boolean }

type Props = {
  notice: Notice | null
  /** True while a sheet is at the bottom, so the message does not cover its buttons. */
  atTop: boolean
  onDone: () => void
}

/** A black pill, or a red one for a problem. It goes away by itself. */
export function StatusMessage({ notice, atTop, onDone }: Props): React.JSX.Element {
  useEffect(() => {
    if (!notice) return
    const shown = notice.problem ? PROBLEM_MILLISECONDS : SHOWN_MILLISECONDS
    const timer = setTimeout(onDone, shown)
    return () => clearTimeout(timer)
  }, [notice, onDone])
  const pill = "max-w-[calc(100%-2rem)] rounded-2xl px-4 py-2 text-center text-sm shadow-lg"

  return (
    <div
      className={`pointer-events-none fixed inset-x-0 z-50 flex justify-center
        ${atTop ? "top-3" : "bottom-5"}`}
    >
      <div role="status" className="contents">
        {notice && !notice.problem && (
          <p className={`${pill} bg-primary text-primary-foreground`}>{notice.text}</p>
        )}
      </div>
      {notice?.problem && (
        <p role="alert" className={`${pill} bg-destructive text-white dark:text-neutral-950`}>
          {notice.text}
        </p>
      )}
    </div>
  )
}
