# Player card: value by year from the draft (year 0) — 2026-12-06

Owner word, 2026-12-04: "ideally the players year by year ratings and of year from their year 0 are visible on
their pocket profile". 2026-12-06: "Yes, go ahead with the player card values."

## What lands
- `engine/rl_after/rl_export.py`: a separate pass after every board value is formed emits `vYears`
  {season: value as of its end} for each active row, from the draft year to the season before the live one.
  Each value is `ev(p, Y)` with the clock re-pinned to the present per call, the call the -1/-2 lenses use.
  The last two seasons are the emitted -1/-2 lens values themselves.
- The pass is saved outside the repo (`/home/user/.landing_proof_stash/vyears/`) and reused while its inputs
  stand still: the engine source, every pin but board/store/round, the injury-sheet pin, and the population
  with the live season removed from each record. A 40-player sentinel recomputes a sample on every reuse; one
  mismatch discards the entry and recomputes every player.
- `ui/tools/extract_board_view.py` passes `vYears` through; `ui/app/card.js` charts the draft year to now and
  adds a year-by-year table (value, change on the season before).
- `ui/tests/ui_defects_2026-08-21.test.js`: four checks on the shipped board.

## No value moves
The board identity moves only because each active record gains the `vYears` field. Measured on the build
(board 6f43b14a against f3226fb5): every other field of all 798 active rows is identical; back rows gain
`vYears: null`; no top-level key moves.

## Measured
- Pass cost at round 0 of 2027: 3,542 ev calls, ~440 s. Full build 881 s; build reusing the saved pass 511 s;
  both byte-identical (6f43b14a). A build against a deliberately corrupted saved pass recomputed in full and
  produced the same board.
- 798 of 798 rows: one value per season, none skipped; 2025 and 2026 equal the -2/-1 lens values.
- Year 0 equals the published entry price for every end-of-season entrant (714 rows with an entry price:
  ND, RD, pool, Ireland, unregistered, speculative). The 54 that differ are mid-season (52) and supplementary (2)
  selections, who play in their draft year.

## Found, not changed here
The -1 lens (2026) is formed straight after the -2 call without a clock re-pin. For 59 players a re-pinned
2026 value differs by about 0.1% (Daicos 11,166 shipped, 11,155 re-pinned). The card shows the shipped lens
value; changing it moves board values and is for the owner.
