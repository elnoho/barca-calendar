# FC Barcelona match calendar

Self-updating iCalendar feed of every FC Barcelona men's first-team match in the 2026–27 season
(La Liga, Champions League, Copa del Rey, Supercopa, friendlies).

- Data: ESPN public API, refreshed every 6 hours by GitHub Actions.
- Times are stored in UTC, so Google Calendar shows them in your own time zone (set it to Madrid).
- Matches with an unconfirmed kick-off appear as all-day events marked "time TBC" and switch to a timed event once the time is announced.
- Played matches show the final score.

Subscribe in Google Calendar: **Other calendars → + → From URL**, and paste the raw URL of `docs/barca.ics`.
