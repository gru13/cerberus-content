# Repeating meetings and search: how it works

A meeting can repeat every week on the days that you choose, or on every weekday, until a last date. You can change or
delete one date alone, or this date and all later ones. And you can search all meetings by words, person, and room.

Think of a school timetable that is copied into a calendar. "Maths, Monday and Wednesday at 12:30" is the plan. The
calendar has one real entry for each date. When one lesson moves, you change that entry, and the plan stays.

## The words

| Word | Meaning |
|---|---|
| Series | The plan: which days, at which local time, how long, until which date |
| Date of a series | One real meeting that belongs to a series |
| Changed alone | A date that somebody changed on its own. Later changes of the series leave it as it is |
| This and later | The chosen date and all dates after it that were not changed alone |
| Split | The series ends before the chosen date, and a new series starts with it |

## One row for each date

The database has a table `series` for the plan. Every date is a normal row in `meetings`:

```
series      id  days   start_time  minutes  time_zone     last_date
            2   0,2    12:30       45       Asia/Kolkata  2027-01-20         0 is Monday, 2 is Wednesday

meetings    id  title            starts_at             series_id  changed_alone
            22  Team lunch talk  2027-01-04T07:00:00Z  2          0
            23  Team lunch talk  2027-01-06T07:00:00Z  2          0
            24  Team lunch talk  2027-01-11T07:00:00Z  2          0
            ...
```

Another way is to save only the plan, and to calculate the dates each time that somebody looks. Then every question,
such as "is the room free?", must know about plans. With one row for each date, the calendar, the room check, "Find a
time", and the search work without any change. The price is more rows. So a series ends after one year at the latest,
which is at most 366 dates.

## The local time stays

A weekly meeting at 10:00 in Berlin must stay at 10:00 when the clocks change. So the series keeps the **local** time and
the zone of the organiser, and `times_on` in `series/dates.py` calculates the UTC time of each date on its own:

```
Monday, 22 March 2027    10:00 in Berlin    09:00 in UTC
Monday, 29 March 2027    10:00 in Berlin    08:00 in UTC      the clocks went forward on 28 March
```

Adding seven days to the UTC time would give 11:00 in Berlin after the change.

## All dates or none

`create_series` in `series/service.py` does everything in one write:

```
lock the database
save the series
save one meeting for each date
check each saved meeting: is another one in the room at that time?
    a room is taken:  undo everything, and name all dates that are taken
    all are free:     keep everything
```

It saves first and checks afterwards. In this way it also finds two dates of the same series that would overlap, and it
can name **all** taken dates at once. Nobody sees the rows in between, because the write is not finished.

## Change or delete: only this one, or this and later

| You choose | What happens |
|---|---|
| Only this meeting | This row changes, and it is marked as changed alone. A new day is possible |
| This and the later ones | The chosen date and the later ones change. Each keeps its day. Dates that were changed alone stay |

`changes.py` in `series/` does the second one. When there are earlier dates, it **splits** the series:

```
before     series 2:  4 Jan   6 Jan   11 Jan   13 Jan*   18 Jan   20 Jan       * changed alone

change "this and later" from 11 January on: 13:30 instead of 12:30

after      series 2:  4 Jan   6 Jan                                            12:30, ends on 10 January
           series 3:                  11 Jan   13 Jan*   18 Jan   20 Jan       13:30
```

13 January moves to the new series too, but its own time stays. The new time asks everyone again, as with one meeting.

A drag in the calendar changes only this meeting.

## The search

`GET /api/search` looks at all meetings of the team. All filters must fit:

- **Text:** every word must be in the title or in the note. Large and small letters are the same.
- **Person:** the person is invited, with any answer.
- **Room:** one room, or online.
- **Upcoming or past:** upcoming meetings are not over yet, and the next one is first. Past meetings start with the latest.

SQL finds the meetings for the person, the room, and the time. Python then compares the words, because SQLite only knows
that `a` and `A` are the same, but not `ä` and `Ä`. At most 50 meetings come back, and `more` says if there are others.

The page waits 250 milliseconds after your last key before it asks. So typing "demo" sends one request, and not four.

## Read next

1. [Follow one series](follow-one-series.md): make a series, change one date, then change the rest.
2. [Rules that must always be true](../rules.md)
