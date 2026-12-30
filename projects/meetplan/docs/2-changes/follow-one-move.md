# Moving meetings and answering: follow one move

It is Wednesday, 30 December 2026. Asha in Kolkata wants to have the "Sprint demo" earlier. It is on Thursday from 16:00
to 17:00, in the room Studio, with all five people. Keep the code open next to this page.

The files of the page are in `web/src/`. The files of the API are in `api/src/meetplan/`.

## Part 1: a drag that is refused

**Step 1, `MeetingBlock` in `calendar/meeting-block.tsx`.** Asha presses the mouse on the block. `press` in
`calendar/use-block-drag.ts` starts to watch the pointer.

**Step 2, `watchGesture` in `calendar/pointer-gesture.ts`.** The pointer moves more than 5 pixels. So this is a drag and
not a click.

**Step 3, `dragGesture` in `calendar/drag-gesture.ts`.** For every movement, `update` finds the day and the minute under
the pointer, and `movedTimes` calculates the new times. The preview shows "11:15 to 12:15". Nothing was sent yet.

**Step 4, the drop.** Asha lets go. 11:15 in Kolkata is 05:45 in UTC. `useReschedule` in `meeting/reschedule.ts` gets the
meeting and these times:

```
startsAt   2026-12-31T05:45:00Z
endsAt     2026-12-31T06:45:00Z
```

**Step 5, `onMutate` in `meeting/optimistic.ts`.** The page shows the meeting at 11:15 at once. `movedMeeting` also sets
the answers of the four other people to `waiting`, as the API would do.

**Step 6, the request.** The body is the whole meeting, with the version that Asha saw:

```
PUT /api/meetings/19
{
  "title": "Sprint demo", "note": "Show what works now.", "room_id": 2,
  "starts_at": "2026-12-31T05:45:00Z", "ends_at": "2026-12-31T06:45:00Z",
  "person_ids": [1, 2, 3, 4, 5], "version": 1
}
```

**Step 7, `change` in `meetings/service.py`.** The length is good, and the version is still 1. Then `find_room_clash`
looks at room 2. "Workshop: error messages" is in Studio from 11:00 to 12:30. Both meetings overlap, so nothing is saved:

```
409   {
        "code": "room.taken",
        "message": "The room is taken at this time.",
        "details": {"room_id": "Studio is taken by \"Workshop: error messages\" at this time."}
      }
```

**Step 8, `onError`.** The rollback: the page puts the old meeting back, with its old answers. The block is at 16:00
again, and a red message tells why:

> Sprint demo went back. Studio is taken by "Workshop: error messages" at this time.

**Step 9, `onSettled`.** The page asks for the week again. Nothing changed, so nothing moves.

## Part 2: a drag that works

Asha drags the meeting to 14:00. The steps are the same up to the request, now with `2026-12-31T08:30:00Z` and
`2026-12-31T09:30:00Z`. Studio is free. `change` continues:

1. The start is new, so `invitations_for` makes everyone wait again. Asha is the organiser and stays `accepted`.
2. `check_seats`: five people, twelve seats.
3. `update_meeting` in `meetings/store.py` saves the meeting, and raises the version to 2.

The answer has the number 200 and the saved meeting:

```
"starts_at": "2026-12-31T08:30:00Z",
"ends_at": "2026-12-31T09:30:00Z",
"version": 2,
"invitations": [
  {"person_id": 1, "answer": "accepted"},
  {"person_id": 2, "answer": "waiting"},
  {"person_id": 3, "answer": "waiting"},
  {"person_id": 4, "answer": "waiting"},
  {"person_id": 5, "answer": "waiting"}
]
```

The block is already at 14:00, so Asha sees no jump. The message says: "Sprint demo" is now on Thu 31 Dec, 14:00 to
15:00. Everyone is asked again.

## Part 3: Lena answers

Choose Lena in "View as". In Berlin the meeting is at 09:30, and its border is dashed. Lena opens it and presses Accept.

**Step 1, `useAnswer` in `meeting/answer.ts`.** It uses the same `useOptimisticChange` as the drag. The button changes at
once, and this goes to the API:

```
PUT /api/meetings/19/answer
{"person_id": 5, "answer": "accepted", "version": 2}
```

**Step 2, `answer` in `meetings/service.py`.** The version is 2, Lena is invited, and she is not the organiser. With Lena
there are five people for twelve seats. `update_answer` changes one row of `invitations`:

```
meeting_id  person_id  answer
19          5          accepted
```

The version stays 2.

**What if Lena had an old page?** If she still saw the meeting at 16:00, her page would send version 1:

```
409   {
        "code": "meeting.changed",
        "message": "Somebody changed this meeting in the meantime. Load it again.",
        "details": {}
      }
```

Her answer goes back to what it was, the page asks again, and she sees the new time before she answers.

## Read next

[Rules that must always be true](../rules.md)
