# Meetplan: rules that must always be true

Correct code follows every rule here, on every call. When something looks wrong, ask which rule it breaks.

## Meetings and rooms

1. **A meeting ends after it starts, and it lasts 15 minutes to 12 hours.** Both limits are allowed.
2. **A room never has two meetings at once.** A meeting can start at the minute when another one ends.
3. **A room has a seat for everyone who is invited and did not decline,** with the organiser.
4. **Online meetings have no room.** They never clash, and they need no seats.
5. **A person can have two meetings at once.** The page warns, and the API allows it.
6. **The organiser is always one of the people, always comes, and never changes.**
7. **A new person starts with the answer `waiting`.**
8. **A new start or end asks everyone again:** all answers go back to `waiting`, but not the one of the organiser. A new
   title, note, or room keeps the answers.

## Saving

9. **A refused call changes nothing.**
10. **The check and the save are one step.** When two people book the same room at the same moment, one of them gets it
    and the other one is refused.
11. **A change is saved completely or not at all.**
12. **Every change of a meeting makes its version 1 higher.** A change or a delete that names an old version is refused.
13. **Every error answer has a `code`, a `message`, and `details`.** `details` names the field and the reason.

## Moving and answering

14. **Only an invited person has an answer, and nobody answers for the organiser.** Without a login, the page takes the
    person of "View as".
15. **An answer changes only this one answer.** It does not raise the version, but it is refused for an old version.
16. **A declined person is not busy.** To accept again needs a free seat.
17. **A drag moves in steps of 15 minutes and keeps the length.** Pulling the edge changes only the end.
18. **Nothing is sent before the drop.** Escape puts everything back.
19. **A refused move or answer goes back completely,** and the page shows the reason.
20. **While a change of a meeting is on its way, no second change of this meeting starts.**
21. **A conflict never loses text without a click.** The person sees what is different, and chooses.

## Finding a time

22. **A suggestion fits everyone:** each chosen person is at work on the clock of their own city, and is not
    busy.
23. **A suggestion has a free room with enough seats,** the smallest one that fits.
24. **No suggestion starts in the past.** Each one starts at a full quarter of an hour.
25. **Suggestions never overlap, and they are in the order of time.** Every
    other quarter that fits overlaps one of them.
26. **A search changes nothing.** Picking a suggestion only fills the form, and Save checks all rules again.

## Repeating meetings

27. **Every date of a series is a meeting of its own.** All rules for meetings are true for each date.
28. **The local time stays the same in the zone of the organiser,** also when the clocks change.
29. **A series is saved with all its dates or not at all.** When a room is taken, the answer names every taken date.
30. **The weekday of the first date is one of the days. The last date is at most one year after the first.**
31. **"Only this meeting" changes no other date,** and marks this one as changed alone.
32. **"This and the later ones" never changes an earlier date or a date that was changed alone.** Each date keeps its day.
33. **A series without dates does not exist.** It goes away with its last date.

## Searching

34. **A found meeting fits all filters.** Every word is in the title or in the note, in large or small letters.
35. **Upcoming means not over yet, the next one first. Past means over, the latest one first.**
36. **The page shows the answer to the last question,** even when an older answer comes later.

## Time

37. **The database holds UTC in whole minutes. The page shows the local time of the viewer.**
38. **Another viewer moves a meeting on the screen, but never changes how long it is.**
39. **A week goes from local Monday 00:00 to the next local Monday 00:00.** With a clock change it is one hour shorter
    or longer.
40. **A meeting past midnight shows on both days.** Past Sunday midnight, it shows in both weeks.

## The page

41. **The calendar shows the meetings of the viewer,** also the ones that the viewer declined.
42. **No block covers another block.** Meetings at the same time are side by side, and meetings that only touch have the
    full width.
43. **The address holds the week, the person, and the open meeting.** Back, a reload, and a copied link show the same
    thing.
44. **After every change, the page shows what the API has,** without a reload.
45. **A refused form keeps what you typed,** and shows the reason.
46. **A hidden room hides its meetings on the page only.** The data stays the same.
47. **When a read fails, the page says so and asks again** every 3 seconds, until it works.
48. **A chosen theme stays in this browser.** Without a choice, the page takes the theme of the computer.
