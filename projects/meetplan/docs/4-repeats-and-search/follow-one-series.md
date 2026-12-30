# Repeating meetings: follow one series

Asha in Kolkata plans a "Team lunch talk" with Meera: every Monday and Wednesday from 4 to 20 January 2027, for 45
minutes, in Banyan. Keep the code open next to this page.

The files of the API are in `api/src/meetplan/`. The files of the page are in `web/src/`.

## Part 1: a room that is not free

**Step 1, the form.** Asha chooses 4 January, 10:30 to 11:15. At "Repeat" she chooses the weekly repeat, adds Wednesday,
and sets the last date. The page sends:

```
POST /api/series
{
  "title": "Team lunch talk", "note": "", "room_id": 1,
  "starts_at": "2027-01-04T05:00:00Z", "ends_at": "2027-01-04T05:45:00Z",
  "person_ids": [1, 2], "organiser_id": 1,
  "days": [0, 2], "last_date": "2027-01-20"
}
```

The times are those of the first date. In `days`, 0 is Monday.

**Step 2, `create_series` in `series/service.py`.** It locks the database. `repeat_of` in `series/dates.py` makes the
plan: Monday and Wednesday, 10:30, 45 minutes, in the zone of Asha. It also checks that Monday, the weekday of the first
date, is one of the days.

**Step 3, `repeat_dates`.** It gives every Monday and Wednesday from the first to the last date: 4, 6, 11, 13, 18, and 20
January. `_insert_dates` saves one meeting for each.

**Step 4, `check_saved` in `series/checks.py`.** "Monday planning" is in Banyan every Monday from 10:00 to 11:00. So three
dates are taken:

```
409   {
        "code": "series.room_taken",
        "message": "The room is taken on some of the dates.",
        "details": {
          "room_id": "Banyan is taken on 3 dates.",
          "dates": "2027-01-04, 2027-01-11, 2027-01-18"
        }
      }
```

The error ends the write, and the database forgets all six rows and the series. The page shows the three dates at the
room, and the form keeps everything.

## Part 2: a free time

Asha changes the time to 12:30. This is 07:00 in UTC. Now `check_saved` finds nothing, and the answer has the number 201.
The series got the id 2:

```
id  starts_at             series_id  changed_alone  version
22  2027-01-04T07:00:00Z  2          0              1
23  2027-01-06T07:00:00Z  2          0              1
24  2027-01-11T07:00:00Z  2          0              1
25  2027-01-13T07:00:00Z  2          0              1
26  2027-01-18T07:00:00Z  2          0              1
27  2027-01-20T07:00:00Z  2          0              1
```

## Part 3: only one date

On 13 January, Asha has a visitor. She opens this date, sets it to 14:30, and chooses "only this meeting". The page
sends a normal change:

```
PUT /api/meetings/25
```

`change` in `meetings/service.py` sees that the meeting has a series, and marks it: `changed_alone` is now 1, and the
version is 2.

## Part 4: this and the later ones

From 11 January on, the talk is at 13:30. Asha opens 11 January, changes the time, and chooses this and the later ones:

```
PUT /api/series/2
{
  "meeting_id": 24, "version": 1,
  "title": "Team lunch talk", "note": "", "room_id": 1, "person_ids": [1, 2],
  "starts_at": "2027-01-11T08:00:00Z", "ends_at": "2027-01-11T08:45:00Z"
}
```

`change_series` in `series/changes.py` does this in one write:

1. `_chosen` finds the series and the meeting, and compares the version.
2. The day is still 11 January. Another day would be refused.
3. `_series_from` sees the earlier dates 4 and 6 January, so it splits. Series 2 now ends on 10 January. The new series 3
   gets 11, 13, 18, and 20 January.
4. `_affected` takes 11, 18, and 20 January. The 13th was changed alone, so it is not in the list.
5. `_save_change` saves the three dates. Each one keeps its day and gets 13:30. Meera waits again on all three.
6. `check_saved` looks at the room for the three dates. It is free.

```
id  starts_at             series_id  changed_alone  version
22  2027-01-04T07:00:00Z  2          0              1
23  2027-01-06T07:00:00Z  2          0              1
24  2027-01-11T08:00:00Z  3          0              2
25  2027-01-13T09:00:00Z  3          1              2          still at 14:30
26  2027-01-18T08:00:00Z  3          0              2
27  2027-01-20T08:00:00Z  3          0              2
```

## Part 5: find it again

Asha opens the search and types "lunch". After a short wait, the page asks:

```
GET /api/search?text=lunch&when=upcoming
```

`search` in `search/service.py` gives all six dates, the next one first. A click on one goes to its week and opens it.

## Read next

[Rules that must always be true](../rules.md)
