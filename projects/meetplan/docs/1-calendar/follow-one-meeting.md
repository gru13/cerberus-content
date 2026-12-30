# The calendar: follow one meeting

Asha works in Kolkata. It is Wednesday, 30 December 2026. She plans the meeting "Pricing decision" with Tom, from 14:45
to 15:30. First she takes a room that is not free. Keep the code open next to this page.

The files of the API are in `api/src/meetplan/`. The files of the page are in `web/src/`.

## Part 1: open the form

**Step 1, `DayColumn` in `calendar/day-column.tsx`.** Asha clicks a free place on Wednesday. `slotAt` measures how far
down the click is, and finds the half hour: 13:30. The column calls `onCreate("2026-12-30", "13:30")`.

**Step 2, `newDraft` in `meeting/form-values.ts`.** It makes the first values of the form: this day, from 13:30 to
14:30. `Planner` in `planner.tsx` shows the dialog.

**Step 3, the form.** Asha types the title, sets the times to 14:45 and 15:30, chooses Tom, and leaves the room Banyan.

**Step 4, `useOverlaps` in `meeting/queries.ts`.** The page asks who is busy then. 14:45 in Kolkata is 09:15 in UTC:

```
GET /api/meetings?starts_at=2026-12-30T09:15:00Z&ends_at=2026-12-30T10:00:00Z
```

One meeting comes back: "API walk-through", in Banyan, from 14:30 to 15:15, with Lena, Asha, and Tom. So
`meeting/availability.ts` writes a red hint about the room and two yellow lines about Asha and Tom.

## Part 2: the API refuses

Asha presses Save without a change.

**Step 5, `useMeetingForm` in `meeting/use-meeting-form.ts`.** `rangeOf` turns the day and the times into UTC, and
`saveOf` puts everything together. `useSaveMeeting` in `meeting/changes.ts` sends it:

```
POST /api/meetings
{
  "title": "Pricing decision", "note": "", "room_id": 1,
  "starts_at": "2026-12-30T09:15:00Z", "ends_at": "2026-12-30T10:00:00Z",
  "person_ids": [1, 4], "organiser_id": 1
}
```

**Step 6, `create_meeting` in `meetings/router.py`.** FastAPI checks the body with the class `CreateInput`. The title has
1 to 80 characters, and both times have a time zone. Then the function calls `create` in `meetings/service.py`.

**Step 7, `create`.** It goes through the rules in this order:

1. `check_length`: 45 minutes is between 15 minutes and 12 hours.
2. `invitations_for`: Asha is the organiser, so she is `accepted`. Tom is `waiting`.
3. `writing` in `database.py` locks the database.
4. `check_people`: persons 1 and 4 exist. Room 1 exists too.
5. `find_room_clash`: is there a meeting in room 1 that starts before 10:00 and ends after 09:15, in UTC? Yes: "API
   walk-through" goes from 09:00 to 09:45.

`create` raises `RoomTakenError`. Nothing was written, and the lock is gone.

**Step 8, the answer.** `error_answers.py` turns the error into JSON:

```
409   {
        "code": "room.taken",
        "message": "The room is taken at this time.",
        "details": {"room_id": "Banyan is taken by \"API walk-through\" at this time."}
      }
```

**Step 9, back on the page.** The dialog stays open, and the text is still there. The reason stands below the room.
Here the red hint of step 4 already says it, with the times, so the page shows only the hint.

## Part 3: another room

Asha chooses Studio and saves again. Steps 5 to 7 are the same, but now `find_room_clash` finds nothing. Two more things
happen:

6. `check_seats`: two people need a seat, and Studio has 12.
7. `insert_meeting` in `meetings/store.py` adds one row to `meetings` and two rows to `invitations`:

```
meetings      22 | Pricing decision | (no note) | organiser 1 | room 2 | 2026-12-30T09:15:00Z | 2026-12-30T10:00:00Z | version 1

invitations   22 | 1 | accepted
              22 | 4 | waiting
```

**Step 10, the answer.** The number is 201, which means "made something new":

```json
{
  "id": 22,
  "title": "Pricing decision",
  "note": "",
  "organiser_id": 1,
  "room_id": 2,
  "starts_at": "2026-12-30T09:15:00Z",
  "ends_at": "2026-12-30T10:00:00Z",
  "version": 1,
  "invitations": [{"person_id": 1, "answer": "accepted"}, {"person_id": 4, "answer": "waiting"}],
  "series_id": null,
  "changed_alone": false
}
```

The last two fields are about repeating meetings. This meeting does not repeat.

**Step 11, `useSaveMeeting`.** `onSettled` runs after every save, also after a refused one. It invalidates the weeks, the
single meetings, and the busy times. The page asks again for what it shows:

```
GET /api/weeks/2026-12-28?person=1&tz=Asia%2FKolkata
```

`%2F` is the `/` of `Asia/Kolkata`, written so that it can stand in an address.

**Step 12, `get_week` in `meetings/weeks.py`.** `week_range` in `times.py` turns the local week into two times in UTC:

```
Monday, 28 December, 00:00 in Kolkata     2026-12-27T18:30:00Z
Monday, 4 January, 00:00 in Kolkata       2027-01-03T18:30:00Z
```

Every meeting that overlaps this time and invites Asha is in the answer, with the new one.

**Step 13, the calendar.** For Asha, the meeting starts at 14:45, which is minute 885. `placeBlocks` finds "API
walk-through" at the same time, so both blocks get half of the day.

The dialog closes, the address gets `meeting=22`, and the side panel shows the details.

## What Tom sees

Choose Tom in "View as". The address gets `person=4`, and the page asks for the week of Tom, in the zone
`Europe/London`. The same meeting starts at `2026-12-30T09:15:00Z`, and in winter London has the same time as UTC. So
Tom sees it at 09:15. Its border is dashed, because Tom did not answer yet.

## Read next

[Rules that must always be true](../rules.md)
