# Moving meetings and answering: how it works

You can take a meeting with the mouse and move it to another time or day. You can pull its lower edge to make it longer
or shorter. The people who are invited can accept or decline. And when two people change the same meeting, no change
gets lost without a word.

Think of a magnet board. You move a magnet, and it stays at the new place at once. Then somebody checks the plan. If the
new place is not possible, the magnet goes back, and you hear why.

## The words

| Word | Meaning |
|---|---|
| Pointer | A mouse, a pen, or a finger. The browser has the same events for all of them |
| Preview | The block that follows the pointer. It only shows where the meeting would go |
| Drop | You let go. Only now the page sends something |
| Optimistic update | The page shows the new state before the API has answered |
| Rollback | The page puts the old state back, because the API refused |
| Pending | A change is on its way, and the answer is not here yet |
| Conflict | You save a meeting that somebody else changed after you opened it |

## From a press to a drag

A press on a block can mean three things: open the meeting, move it, or scroll the page with a finger.
`watchGesture` in `calendar/pointer-gesture.ts` finds out which one it is:

| What you do | What it means |
|---|---|
| Mouse or pen: press and let go | A click. The meeting opens |
| Mouse or pen: press and move 5 pixels | A drag |
| Finger: press and move at once | A scroll |
| Finger: press, and hold still for 400 milliseconds | A drag |
| Escape, or the browser takes the pointer away | The drag ends, and nothing changes |

With the keyboard, select a block and press Alt with an arrow key. Up and down move it by 15 minutes, left and right move
it by one day. Alt, Shift, and up or down change its length.

## Where the meeting goes

The functions in `calendar/drag-math.ts` calculate the new times. They get numbers and texts and know nothing about the
screen, so they are easy to test.

**To move:** the page takes the way of the pointer, not its place. So the block does not jump when you take it in the
middle.

```
way of the pointer   -270 pixels
in minutes           -270 × 60 / 56 = -289
in steps of 15       -285                         that is 4 hours 45 minutes earlier
new start            16:00 - 4:45 = 11:15
```

The new start is a time on the **local clock** of the viewer. `toInstant` changes it into UTC. The length stays the same
in real minutes, also on a day when the clocks change.

**To change the length:** the start stays, and the end moves in steps of 15 minutes. The meeting stays 15 minutes to 12
hours long.

## Optimistic update

A request takes a moment. Without an optimistic update, the block would jump back to its old place at the drop, and then
forward again when the answer comes. `useOptimisticChange` in `meeting/optimistic.ts` prevents this:

```
drop
 │
 ├─ 1. stop reads that are on their way      an old answer must not replace the new state
 ├─ 2. show the meeting at its new place     only on the page
 ├─ 3. send the change to the API
 │
 ├──── the API says yes ──> 4a. say where the meeting is now
 ├──── the API says no ───> 4b. put the old meeting back, and say why
 │
 └─ 5. ask the API again                     in both cases
```

Step 5 is important. The page guessed the new state in step 2. After step 5 it shows what the API really has.

While a change is pending, you cannot drag this meeting again, and Edit and Delete wait too. Other meetings are free. When
several changes are on their way, only the last one asks again, so an earlier read cannot undo what you just did.

## Answers

An invitation has the answer `waiting`, `accepted`, or `declined`.

- The buttons are only there for an invited person who is not the organiser. The organiser always comes.
- A declined person is not busy at this time, and needs no seat.
- To accept again after a decline needs a free seat. Without one, the API refuses.
- A new time asks everyone again, because an answer was for the old time. So a drag sets the answers back to `waiting`.
- An answer does not raise the version. Two people can answer at the same time, and none of them disturbs a person who
  edits the meeting.

But an answer **sends** the version. When the meeting moved after you saw it, your "yes" was for another time, and the
API refuses it.

## Two people change the same meeting

Every change raises the version by 1, and every change sends the version that the person saw:

```
Meera opens the meeting            sees version 1
Asha moves it to 14:00             sends version 1, the API saves, version is now 2
Meera saves a new title            sends version 1, the API refuses: meeting.changed
```

The form of Meera then shows what is different, line by line (`differences` in `meeting/differences.ts`), and offers two
buttons:

| Button | What it does |
|---|---|
| Use the newer meeting | Fills the form with the meeting as it is now. What Meera typed is gone |
| Keep my changes | Keeps everything in the form. The next Save replaces the newer meeting with it, also its time and its people |

Nothing is saved until she presses Save again. When the meeting was deleted meanwhile, the form says so.

The question before a delete works in the same way: it shows what is different, and the person decides again.

## Read next

1. [Follow one move](follow-one-move.md): a drag that is refused, one that works, and an answer.
2. [Rules that must always be true](../rules.md)
