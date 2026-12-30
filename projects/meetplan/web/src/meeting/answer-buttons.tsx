/** Intent: Let an invited person accept or decline. */

import type { Meeting } from "@/api/types"
import { Button } from "@/components/ui/button"
import { FOCUS } from "@/lib/focus"
import { useAnswer } from "@/meeting/answer"
import { usePendingIds } from "@/meeting/optimistic"
import type { Notice } from "@/status/status-message"

type Props = { meeting: Meeting; viewerId: number; notify: (notice: Notice) => void }

const CHOICES = [
  { answer: "accepted", label: "Accept" },
  { answer: "declined", label: "Decline" },
] as const

/** Two toggle buttons, for a person who is invited and is not the organiser. */
export function AnswerButtons({ meeting, viewerId, notify }: Props): React.ReactNode {
  const reply = useAnswer(notify)
  const busy = usePendingIds().includes(meeting.id)
  const own = meeting.invitations.find((one) => one.person_id === viewerId)
  if (!own || viewerId === meeting.organiser_id) return null
  const waiting = own.answer === "waiting"
  // Why: an open question must be the first thing that the person sees.
  const box = waiting ? "rounded-xl border-2 border-foreground p-3" : ""

  return (
    <div className={`flex flex-col gap-2 ${box}`}>
      <p className={waiting ? "text-sm font-semibold" : "text-xs text-muted-foreground"}>
        Your answer
      </p>
      <div role="group" aria-label="Your answer" className="grid grid-cols-2 gap-2">
        {CHOICES.map(({ answer, label }) => {
          const chosen = own.answer === answer
          const strong = chosen || (waiting && answer === "accepted")
          return (
            <Button
              key={answer}
              variant={strong ? "default" : "outline"}
              size={waiting ? "lg" : "default"}
              className={FOCUS}
              aria-pressed={chosen}
              disabled={busy}
              onClick={() => {
                if (!chosen) reply.mutate({ meeting, personId: viewerId, answer })
              }}
            >
              {label}
            </Button>
          )
        })}
      </div>
    </div>
  )
}
