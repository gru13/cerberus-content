# meetplan

A meeting planner for a small team: a shared calendar with people, rooms, and time zones. You see a week, plan
meetings, and book rooms. The planner makes sure that no room is booked twice.

Meetplan has three parts: a web page (React), an API (Python with FastAPI), and a database in one file (SQLite).

There is no login. With "View as" you choose which person you are, so you can try every side of a meeting. This also
means that anyone who can open the page can act as anyone.

When the database is empty, meetplan adds an example team, three rooms, and a full week of meetings.

## Learn how it works

Read the documents from left to right.

| Part | How it works | One example, step by step |
|---|---|---|
| 1. The calendar | [How it works](docs/1-calendar/how-it-works.md) | [Follow one meeting](docs/1-calendar/follow-one-meeting.md) |
| 2. Moving and answering | [How it works](docs/2-changes/how-it-works.md) | [Follow one move](docs/2-changes/follow-one-move.md) |
| 3. Find a time | [How it works](docs/3-find-a-time/how-it-works.md) | [Follow one search](docs/3-find-a-time/follow-one-search.md) |
| 4. Repeating meetings and search | [How it works](docs/4-repeats-and-search/how-it-works.md) | [Follow one series](docs/4-repeats-and-search/follow-one-series.md) |

[Rules that must always be true](docs/rules.md) lists what correct code always does.

## Run it

**In an editor that knows the tasks of this project:** use the task `run-project` to start the API and the page, and
`run-tests` to run all tests. The page is on port 5173.

**On your own computer with Docker:** open a terminal in this folder. Build the image one time, and again after each
change of the code:

```sh
docker build -t meetplan .
```

Then start the API and the page together:

```sh
docker run --rm -it --name meetplan -p 127.0.0.1:5173:5173 \
  -e MEETPLAN_DB=/home/runner/meetplan.db -v meetplan-data:/home/runner \
  meetplan sh -c '(cd api/src && python -m uvicorn meetplan.app:app --port 8000) & cd web && vite'
```

Open <http://localhost:5173>. Press Ctrl+C in the terminal to stop everything. Your meetings stay in the Docker volume
`meetplan-data`. To start again with a new example week, stop meetplan and delete the volume:

```sh
docker volume rm meetplan-data
```

Run all tests:

```sh
docker run --rm meetplan sh -c '(cd api && python -m pytest) && cd web && vitest run'
```

When you start, the first lines in the terminal can show a `proxy error`. The page asked before the API was ready, and
it asks again by itself.

The page needs a browser with the `Temporal` functions for dates, such as Chrome or Edge 144 or Firefox 139, or a newer
one.

## The API

| Request | What it does | Answer when it works |
|---|---|---|
| `GET /api/people`, `GET /api/rooms` | Give the team and the rooms | 200 |
| `GET /api/weeks/2026-12-28?person=1&tz=Asia/Kolkata` | Gives the meetings of one person in one local week | 200 |
| `GET /api/meetings?starts_at=...&ends_at=...` | Gives all meetings at a time, to see who and what is busy | 200 |
| `GET /api/meetings/11` | Gives one meeting | 200 |
| `POST /api/meetings` | Makes a meeting | 201 |
| `PUT /api/meetings/11` | Changes a meeting. The body has the `version` that you saw | 200 |
| `PUT /api/meetings/11/answer` | Saves the answer of one person | 200 |
| `DELETE /api/meetings/11?version=1` | Deletes a meeting | 204 |
| `POST /api/free-times` | Suggests times for some people. It changes nothing | 200 |
| `POST /api/series` | Makes a repeating meeting with all its dates | 201 |
| `GET /api/series/1` | Gives the days, the time, and the last date of a series | 200 |
| `PUT /api/series/1` | Changes one date and the later ones. The body has the `meeting_id` and its `version` | 200 |
| `DELETE /api/series/1?meeting_id=1&version=1` | Deletes one date and the later ones | 204 |
| `GET /api/search?text=...&person=1&room=2&when=past` | Finds meetings. `room` can be `online`, and every filter can be left out | 200 |

An error answer always has the same form: `{"code": "...", "message": "...", "details": {}}`.

## Folders

| Folder | What is in it |
|---|---|
| `api/src/meetplan/` | `app.py` starts the API, `factory.py` puts its parts together, `database.py` makes the tables and opens the database, `times.py` calculates with time zones |
| `api/src/meetplan/team/` | The people and the rooms |
| `api/src/meetplan/meetings/` | The meetings: addresses, steps, rules, and SQL |
| `api/src/meetplan/free_times/` | The search for a time at which everyone is free |
| `api/src/meetplan/series/` | The repeating meetings |
| `api/src/meetplan/search/` | The search by words, person, and room |
| `api/src/meetplan/example/` | The example team and the example week |
| `api/tests/` | The tests of the API |
| `web/src/` | `main.tsx` starts the page, `planner.tsx` arranges it, `address.ts` reads the address |
| `web/src/api/` | Sends requests, and names the data that the page keeps |
| `web/src/time/` | Changes UTC into local dates, times, and text |
| `web/src/calendar/` | The week with its days, hours, and blocks, and the drag |
| `web/src/meeting/` | The form, the details, the answers, and the delete question |
| `web/src/free-times/` | The dialog that finds a time |
| `web/src/series/` | The repeat in the form, and the choice between one date and the later ones |
| `web/src/search/` | The search dialog |
| `web/src/team/` | The people and the rooms on the page |
| `web/src/theme/` | The button for the light and the dark theme |
| `web/src/components/ui/` | Buttons, inputs, and dialogs that the shadcn tool wrote. Nobody changes them by hand |
| `web/tests/` | The tests of the page, with a small copy of the API in `fake-api.ts` |
| `docs/` | How everything works |
