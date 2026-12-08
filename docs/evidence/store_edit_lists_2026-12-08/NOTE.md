# AFFL list corrections: store-edit act, 2026-12-08

Owner words (verbatim): "Van Dyk was drafted to Fremantle. Kane Johnston was drafted to Brisbane on AFFL, should not
be on Adelaide. Harley Barker should be at Geelong. Fred Rodriguez should be at West Coast. Lorenz is at Port now, as he
is trialling with the bulldogs in real AFL. So treat him like Stone and Perez please. Stevens is at Geelong on AFFL.
Treat him like Perez/Stone/Lorenz." and "Process all the changes that aside."

## The edits
The three AFFL-side changes are couriered from the sheet by `ui/tools/ownership_store_apply.py` (store a272e1df ->
8e5962e5, board unmoved), committed before this act. This act is Stevens' delisting only.

- archie-van-dyk: affl_team Geelong Cats -> Fremantle Dockers.
- kane-johnston: affl_team Adelaide Crows -> Brisbane Lions.
- will-lorenz: affl_team Free Agents -> Port Adelaide Power (stays retired from the AFL, `_last_listed` 2026, as Stone
  and Perez).
- george-stevens: delisted by Geelong (the AFL's 2026 list-changes page; the owner: now at Tasmania, VFL). `_retired`
  false -> true, `_last_listed` null -> 2026; AFFL team Geelong Cats unchanged. The 4 Dec courier had kept him listed
  because his AFL club was blank on the sheet; blank meant delisted. The sheet's AFL Club cell is blanked to match.

Barker (Geelong) and Rodriguez (West Coast) are unchanged. Brisbane, Geelong and West Coast each hold one player more
than the league limit (Brisbane kept Jeremy Sharp unlodged; Geelong and West Coast drafted one too many); the owner is
resolving those with the league and they are left as they stand.

## Movers
Stevens leaves the active board (140 today). The board is normalised to its pool, so removing one active row may move
other rows by a point in rounding (the Coe act moved 61 rows by -1 adding four). No dry run (small act); movers
reported after.
