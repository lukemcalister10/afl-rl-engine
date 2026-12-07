# 2027 season rows seeded — 2026-12-07

Owner ruling 2026-11-18 (c): every active player gets a 0-game 2027 season row, its board effect measured and
shown. The rollover (d1774541) did not seed them (its NOTE line 9); this act does. Owner, 2026-12-07: "A measured
first looks good."

## The edit
798 season adds, one per non-retired store row: `{"year": 2027, "avg": 0.0, "games": 0, "pos": <2027 eligibility,
slash-separated as the season rows write it>}`. Retired rows get none. A player added mid-season (a mid-season
draftee, a signing) needs his row added with him.

## No value moves (measured before the act)
- Round 0: a copy of main with the 798 rows seeded built byte-identical to main's board (6f43b14a).
- Synthetic mid-season (round 12, calendar 0.5, exposure 0.5; every second active player given 11 games at his 2026
  average, the five SPEC picks excluded): with the empty rows and without them, both builds e123628b.
The engine counts games, not rows: missed-season, staleness and role-decay rules all read games played, and the
live season reads positions from the eligibility column, not the season row.

## Why
The weekly import adds a game to a player's existing 2027 row (tools/ingest.py compute_edits requires exactly one);
without the row it would stop on every player in round 1.
