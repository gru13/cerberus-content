# Find a time: how it works

You choose the people, the length, and the days. Meetplan suggests every time at which all of them are at work and free,
with a room that has enough seats.

Think of one strip of paper for each person, with the hours of the day on it. You paint the hours black in which the
person is not at work or has a meeting. Then you lay all strips on top of each other. Where the light still comes
through, everyone is free.

## The words

| Word | Meaning |
|---|---|
| Interval | A time with a start and an end, such as 09:00 to 10:00. The end itself is not part of it |
| Window | The searched time: from the first local midnight to the last one |
| Slot | One possible time for the meeting, which is checked |
| Suggestion | A slot at which everyone is free, with a room |
| Working hours | When a person works, on the clock of their own city, from Monday to Friday |

## The way through the code

```
router.py ──> service.py ──> days.py           which days, and are they allowed?
                  │
                  ├────────> person_times.py   when does each person work, and when are they busy?
                  │
                  └────────> search.py         at which times does everything fit?
```

All these files are in `api/src/meetplan/free_times/`. The search only reads. It is a `POST` request, because a list of
people with dates is easier to send in a body than in an address.

## Step 1: when does each person work?

"09:00 to 17:00" is another time in every city. So the working hours of each day become UTC, for each person:

```
Thursday, 31 December 2026     local              UTC
Asha, Kolkata                  09:00 to 18:00     03:30 to 12:30
Tom, London                    09:00 to 17:00     09:00 to 17:00
Lena, Berlin                   09:00 to 17:00     08:00 to 16:00
```

`_work_time` in `person_times.py` calculates the start and the end of each day on its own. This is important when the
clocks change: in summer Tom works from 08:00 to 16:00 in UTC, and in winter from 09:00 to 17:00.

It also looks at one day before and one day after the searched days. Early on your Monday, it can still be Sunday in
another city.

## Step 2: when is each person busy?

A person is busy in every meeting with the answer `accepted` or `waiting`. A declined meeting does not count.

## Step 3: try the slots

`suggestions` in `search.py` walks through the window. It starts at a full quarter of an hour, and never before the
current time:

```
start at the first quarter
while the slot ends inside the window:
    is everyone at work and free, and is there a room?
        yes:  keep the slot, go on at its end
        no:   go on 15 minutes later
```

After a hit it goes on at the end of the slot. So two suggestions never overlap, and the list does not get full of times
that are almost the same.

This is a simple way to search, and it is fast enough: seven days have less than 700 quarters.

Two small questions do the work, both in `schemas.py`:

```
work.contains(slot)      the slot is completely inside the working hours
                         work.start <= slot.start    and    slot.end <= work.end

busy.overlaps(slot)      the meeting and the slot are at the same time
                         busy.start < slot.end       and    busy.end > slot.start
```

Look at the signs. A slot can start at the minute when a meeting ends (`<` and `>`), and it can end at the minute when
the working day ends (`<=`).

## Step 4: choose a room

`free_room` takes the **smallest** room that is free and has enough seats. So three people get Neem with 4 seats, and
Studio with 12 seats stays free for a large meeting.

## What the page does

The API sends the suggestions, and also the working hours and busy times of each person. So the page can draw the rows
without calculating them again.

A row is one day of the viewer, from midnight to midnight. The place of an interval on the row is its part of the day:

```
left  = minutes since midnight / minutes of the day
width = minutes of the interval / minutes of the day
```

The "minutes of the day" are 1440 on a normal day, 1380 when the clocks go forward, and 1500 when they go back. So the
page counts real minutes and not the numbers on the clock. On a phone, a row shows only 06:00 to 22:00.

A suggestion is **not a booking**. When you pick one, the form opens with the people, the time, and the room filled in.
Only Save books it, and the API checks everything again. A colleague can be faster than you.

## Read next

1. [Follow one search](follow-one-search.md): the search for Asha, Tom, and Lena.
2. [Rules that must always be true](../rules.md)
