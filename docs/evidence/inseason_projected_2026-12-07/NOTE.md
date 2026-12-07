# The in-season model: the projected complete season, blended with the start of the season — 2026-12-07

Owner word, 2026-12-07: "Your prototype sounds good"; "Happy with the faster dial."; "Yes. Approved".

## The rule
Mid-season (0 < calendar progress fE < 1) a player's board value is

    v = (1 - w) x start-of-season value + w x his value at season's end if he keeps his current pace and average
    w = 1 - (1 - fE)^2      (the "faster dial")

- The season-end value is the engine pricing a COMPLETE season: each live-season row's games are projected to a full
  season at the player's pace (games so far / fE, never fewer than played, never more than the season's 24 rounds),
  the average unchanged, and the engine reads both progress values as 1.0 (engine/rl_after/season_read.py,
  projection(); rl_model.py, the projected complete season). None of the partial-season machinery runs mid-season.
- That value is averaged over one game either side of the exact projected games, the averaging fading from full at
  the season's start to none at its end (rl_export.py): the engine's complete-season value is jagged in games played
  (Daicos 10,056 / 9,764 / 10,900 at 22 / 23 / 24 games), and a projection moves a game whenever one is played or missed.
- The start-of-season value is frozen at round 0 (data/season_values.json "start", tools/record_season_values.py
  --start, recorded from the landed round-0 board f3226fb5 -> today's 6f43b14a figures). A player with no start value
  (added after round 0) keeps the projected value.
- Round 0 and a completed season (fE = 1, the finals) are priced exactly as before.

## What it replaces
The partial-season blend (M3 click/pinned legs, the evidence handover) no longer runs mid-season, so its in-season
artefacts go with it: the mid-season dip (a player at his 2026 level fell 10-19% by round 11), the 3-game and
final-round cliffs, the reference double-count, the KPF gate step at fE = 1 and the UNCOMP C weighting.

## Also in this act
ORDER 41: the ns == 0 arm of ev() now writes the R3 hand-off (_O41_PRED8) before it returns, so R3 never reads a
stale figure from another pass. Today's board is byte-identical with it.

## Measured
- Today's board byte-identical (6f43b14a): the model is off at round 0.
- Whole board, "everyone repeats 2026" builds at rounds 4, 8, 12, 18, 23, 24: every build passes the export-to-engine
  parity gate exactly (the gate recomputes the blend independently). 5 of 798 paths dip and 12 reverse by more than
  max(2%, 50); all are low-value players with a handful of games whose projection crosses the engine's own game-count
  cliffs. Stars run smooth: Sheezel 11,434 -> 11,098 -> 10,698 -> 10,414 -> 10,199 -> 10,092; Butters 6,698 -> 5,611.
- Prototype studies (breakouts, slumps, peak-age regression, first-year players): the faster dial gives 8% of the
  eventual move after one game, 44% by round 6, 75% by round 12, never overshooting or reversing.

## Left for later (worklist)
The engine's complete-season game-count cliffs and the severity of season-end falls; the +1/+2 lenses (hidden) are
not blended.
