# The calendar: how it works

Meetplan is a shared calendar for a small team. You see one week, you make a meeting with people and a room, and you
change or delete it.

Think of a large paper calendar on the wall of an office, with one rule: before you write a meeting on it, somebody at
a desk checks that the room is free. The page is the paper. The API is the person at the desk.

## The words

| Word | Meaning |
|---|---|
| Meeting | A title, a note, a start, an end, a room, and people |
| Organiser | The person who made the meeting. The organiser always comes |
| Invitation | One person in one meeting, with an answer: `waiting`, `accepted`, or `declined` |
| Online | A meeting without a room |
| Viewer | The person that you chose in "View as". You see the week of this person, in the local time of this person |
| Version | A number of the meeting that goes up by 1 with every change |

There is no login. "View as" takes its place, so you can try the app as every person.

## The three parts

| Part | Its job | Code |
|---|---|---|
| Page | Draws the week, and sends what you do to the API | `web/src/` |
| API | Checks the rules, and says yes or no | `api/src/meetplan/` |
| Database | Keeps the data in one file, `data/meetplan.db` | The tables are in `database.py` |

```
you ──> page ───────> Vite ───────> API ───────> database
        React         port 5173     FastAPI      SQLite
        (browser)     passes on     port 8000    (one file)
                      /api/...
```

The page never touches the database. It sends a **request** to an address such as `/api/meetings`, and it gets an
**answer** in JSON, which is text that looks like a Python dictionary. **Vite** is a small server for the page. It
passes every request that starts with `/api` on to the API.

## What the database keeps

Four tables. This is one meeting with three people:

```
meetings      id  title          organiser_id  room_id  starts_at             ends_at               version
              11  Design review  2             1        2026-12-29T04:00:00Z  2026-12-29T05:00:00Z  1

invitations   meeting_id  person_id  answer
              11          2          accepted      Meera, the organiser
              11          1          accepted      Asha
              11          3          accepted      Ravi
```

`people` holds the name, the time zone, and the working hours of each person. `rooms` holds the name and the seats. The
numbers in `organiser_id`, `person_id`, and `room_id` point to rows of these two tables.

The table `meetings` has two more columns, for meetings that repeat. They are empty here.

An empty `room_id` means that the meeting is online. SQL calls an empty value `NULL`, and Python calls it `None`.

### Times

The database keeps every time in **UTC**, the same clock for the whole world. The `Z` at the end says so. The page
changes UTC into the local time of the viewer:

```
stored                   2026-12-29T04:00:00Z
Asha, in Kolkata         09:30        UTC + 5 hours 30 minutes
Tom, in London           04:00        UTC + 0, in winter
Lena, in Berlin          05:00        UTC + 1, in winter
```

So another viewer sees the meeting at another place in the week, but it is always the same hour of work.

## Inside the API

A request goes through these files, and the answer comes back the same way:

```
router.py ──> service.py ──> store.py ──> database file
the address   the steps      the SQL
                  │
                  └──> rules.py   checks that need no database
```

1. **`router.py`** connects each address to one Python function. This is the job of **FastAPI**.
2. **`schemas.py`** describes what goes in and out, with classes. FastAPI checks the input before your function runs.
3. **`service.py`** has the steps of one action: check, save, answer.
4. **`store.py`** has the SQL of the meetings, and only the SQL.

`team/` has the same kind of files for people and rooms.

### Is the room free?

Two meetings are at the same time when **each one starts before the other one ends**:

```
        10:00       11:00       12:00
A         |───────────|
B               |───────────|              A starts before B ends, and B starts before A ends: together
C                     |───────────|        A ends when C starts: they only touch, so both can have the room
```

In `store.py` this is one line of SQL, `OVERLAPS`. All code that asks "at the same time?" uses it.

### Check and save as one step

Two people can press Save at the same moment, for the same room. `writing` in `database.py` begins each change with
`BEGIN IMMEDIATE`. That is a lock: the second change waits until the first one is done. Then it checks, finds the new
meeting, and is refused.

A change is also **all or nothing**. A meeting and its invitations are saved together, or nothing is saved.

### The version

You open a meeting, and a colleague changes it. Then you press Save, but your form still holds the old data. So the
page sends the version that it saw. When the number in the database is different, the API refuses, and the change of
your colleague stays.

## Inside the page

These words help you to read the code:

| Word | Meaning |
|---|---|
| Component | A function that returns a piece of the page. `MeetingBlock` in `meeting-block.tsx` is one |
| Hook | A function that a component calls to remember something or to get data. Its name starts with `use` |
| Query | A read from the API. **TanStack Query** sends it, and keeps the answer under a name, the *key* |
| Mutation | A change through the API, such as a save or a delete |
| Invalidate | To tell TanStack Query "the answer under this key is old". It then asks the API again |

The folders of `web/src/`:

| Folder | What is in it |
|---|---|
| `api/` | Sends requests, and names the keys and the kinds of data |
| `time/` | Changes UTC into local dates and times, and into text |
| `calendar/` | The week: days, hours, and blocks |
| `meeting/` | The form, the details, and the delete question |
| `team/` | People and rooms |
| `theme/` | The light and the dark theme |

### The address

The address of the page holds what you see, for example `/?week=2026-12-28&person=1&meeting=11`. **TanStack Router**
reads it. When you go to the next week, the page changes the address, and the calendar follows it. So the back button, a
reload, and a link that you send to a colleague all work.

### Light and dark

The page has a light and a dark theme. Most colours have a name in `index.css`, for example `--background`. The class
`dark` on the `<html>` element gives these names other values, so a component does not need to know the theme. For a
colour that only one place uses, the component names both: `bg-red-50 dark:bg-red-950` is a light red, and a dark red in
the dark theme.

A small script in `web/index.html` decides which theme to use, before the browser draws anything:

1. Did you choose a theme in this browser? Then take it.
2. If not, take the theme of your computer.

The button in the top bar changes the theme, and `use-theme.ts` stores your choice in the browser. When the browser does
not allow that, the button still works until you load the page again.

### Where a block goes

One hour is 56 pixels high. So the place of a block is a small calculation:

```
top    = minutes since midnight × 56 / 60        09:30 is minute 570      570 × 56 / 60 = 532
height = minutes of the meeting × 56 / 60        60 minutes                60 × 56 / 60 =  56
```

### Meetings side by side

`placeBlocks` in `calendar/layout.ts` puts the blocks of one day into columns:

1. Sort the blocks by their start.
2. Make groups. A group goes on as long as the next block starts before the group ends.
3. In a group, each block takes the first column that is free.
4. All blocks of a group get the same width.

```
10:00  |  A   |              |
       |      |              |     A and B are together, B and C are together.
11:00  |      |      B       |     A and C are not, so C can use the column of A.
       |______|              |
11:30  |  C   |              |     One group, two columns: each block is half as wide as the day.
       |      |______________|
```

### The form

**TanStack Form** keeps the values of the form and the checks. While you choose a time and a room, the page asks the API
who and what is busy then. A taken room shows a red hint, and a person with another meeting shows a yellow one.

These hints only help. The API has the last word. When it refuses, the form keeps everything that you typed and shows
the reason at the field.

After a save, the page **invalidates** the weeks, the open meeting, and the busy times. TanStack Query asks for them
again, so the page shows what the API has, without a reload.

## Read next

1. [Follow one meeting](follow-one-meeting.md): one example, from the click to the database and back.
2. [Rules that must always be true](../rules.md): what correct code always does.
