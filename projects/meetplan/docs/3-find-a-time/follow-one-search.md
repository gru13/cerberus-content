# Find a time: follow one search

It is Wednesday, 30 December 2026. Asha in Kolkata wants one hour with Tom in London and Lena in Berlin, on Thursday,
31 December. Keep the code open next to this page.

The files of the page are in `web/src/free-times/`. The files of the API are in `api/src/meetplan/free_times/`.

## Part 1: the question

**Step 1, `find-time.tsx`.** Asha presses "Find a time". The address gets `find=1`, and `FindTime` shows the dialog. So
the back button closes it.

**Step 2, `firstSearch` in `search.ts`.** The first values are Asha alone, one hour, and from today to the end of the
week. Asha adds Tom and Lena and sets both days to Thursday. There is no search button: every change asks again.

**Step 3, `useFreeTimes` in `queries.ts`.** It sends:

```
POST /api/free-times
{
  "person_ids": [1, 4, 5], "minutes": 60,
  "from_date": "2026-12-31", "to_date": "2026-12-31",
  "time_zone": "Asia/Kolkata"
}
```

## Part 2: the API calculates

**Step 4, `searched_days` in `days.py`.** One day is allowed. It goes from midnight to midnight in Kolkata:

```
window     2026-12-30T18:30:00Z  to  2026-12-31T18:30:00Z
```

**Step 5, `find_free_times` in `service.py`.** It reads the people, the rooms, and all meetings of this window.

**Step 6, `person_times` in `person_times.py`.** All times are in UTC:

```
         works               busy
Asha     03:30 to 12:30      05:30 to 07:00  Workshop: error messages
                             10:30 to 11:30  Sprint demo
Tom      09:00 to 17:00      10:30 to 11:30  Sprint demo
Lena     08:00 to 16:00      10:30 to 11:30  Sprint demo
```

Asha declined "Office move", so it is not in the list. Lena did not answer to "Sprint demo" yet, and it counts as busy.

**Step 7, `suggestions` in `search.py`.** The walk starts at 18:30 on Wednesday and goes on in quarters:

```
slot               result
...                Tom does not work before 09:00
09:00 to 10:00     everyone works, nobody is busy       keep it, go on at 10:00
10:00 to 11:00     Sprint demo starts at 10:30
10:15 to 11:15     the same
...
11:15 to 12:15     Sprint demo ends at 11:30
11:30 to 12:30     it starts when the demo ends, and it ends when Asha stops work       keep it, go on at 12:30
12:30 to 13:30     Asha does not work after 12:30
...
17:30 to 18:30     the last slot of the window
```

**Step 8, `free_room` in `search.py`.** Three people need three seats. The smallest room is Neem with 4 seats, and no
meeting uses it at these times.

**Step 9, the answer.** It also has the times of step 6, for the rows:

```
"suggestions": [
  {"starts_at": "2026-12-31T09:00:00Z", "ends_at": "2026-12-31T10:00:00Z", "room_id": 3},
  {"starts_at": "2026-12-31T11:30:00Z", "ends_at": "2026-12-31T12:30:00Z", "room_id": 3}
]
```

## Part 3: the page draws it

**Step 10, `barPart` in `bars.ts`.** Asha looks at a day from midnight to midnight in Kolkata, which has 1440 minutes.
The first suggestion is at 14:30 for her, which is minute 870:

```
left    870 / 1440 = 60.4 %
width    60 / 1440 =  4.2 %
```

`PersonBar` draws the working hours, the busy times, and the green band of the suggestion with this function.

**Step 11, `localTimes` in `local-times.ts`.** Each suggestion also tells the time in the other cities:

```
Thu 31 Dec, 14:30 to 15:30
Neem, 4 seats
Tom 09:00, Lena 10:00
```

## Part 4: Asha picks the first one

**Step 12, `pick` in `find-time.tsx`.** `suggestionDraft` in `meeting/form-values.ts` makes the first values of the form:
Thursday, 14:30 to 15:30, Neem, and Asha, Tom, and Lena. `find` leaves the address, the dialog closes, and the form
opens. The cursor is in the title.

**Step 13, Save.** From here, everything is as in [Follow one meeting](../1-calendar/follow-one-meeting.md). The API
checks the room and the seats again, because the suggestion was only a proposal.

## Read next

[Rules that must always be true](../rules.md)
