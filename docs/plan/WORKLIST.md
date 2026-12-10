# Worklist — the running list (owner order agreed 2026-12-07)

Updated at every step. An item leaves this list only by landing (commit cited) or by the owner dropping it.
Briefs referred to are in docs/plan/ (status audited at d1774541, 2026-12-06).

## Now
- [x] Player card: value by year from the draft (year 0). Landed fd594d07 (board 6f43b14a, no value moves), with the
      AFL-club courier test fix (Ben Camporeale, 32a4b314).
- [x] CI has been red on main since the rollover push (d1774541): final-integration failed on round-0 checks (fixed (resolved; CI green through 9c49d950 and c2ce1688)
      in 42d133c5, with invariant_proof's lens years, which the rollover spec's own gate list had left out);
      fv-provenance hit its 30-minute limit (it ran 28-29 min before; the year-by-year pass adds ~7 min per fresh
      CI build). Raise fv-provenance timeout-minutes 30 -> 60 after the card lands; confirm CI green on the push.
- [x] Lander round-0 fixes so any landing can pass its self-test on a 2027 tree: 401af6dd, d16e8bf2.

## Done: the in-season act (owner word 2026-12-06: "do 1-4 after this")
- [x] LANDED ceb50dc5 (board 6f43b14a unmoved today; engine flip 90cb579e). Mid-season value =
      (1-w) x frozen start-of-season value + w x the engine's value of the complete season at current pace,
      w = 1-(1-fE)^2 (the faster dial, owner word 2026-12-07), smoothed over +/-1 game, fading to none at season end.
- [x] 1. Smoothing / the mid-season dip: replaced by the projected-season model above.
- [x] 2. In-progress-season blend fixes: superseded; mid-season the engine no longer runs the partial-season
      weights (season_read.value() reads a complete season), so the double-counted reference, the KPF `_partial`
      step and UNCOMP C over-weighting no longer apply.
- [x] 3. The O41 `_O41_PRED8` ordering bug: written on the ns==0 arm (in 90cb579e); board identical.
- [x] 4. The -1 yr lens: the freeze recorded the shipped values (Daicos 11,166), so the lens is read, not re-formed.
- [x] #6. Club pop-up positions take the 2027 positions.
- [x] #10. A round-only pick search lists every club's current-year pick.

## Before 2027 round 1
- [x] Seeding LANDED 48bbafd6 (store a272e1df, board 6f43b14a unmoved, 798 rows). Its gate found the Draft Day data
      reading 2026 as the current season and a rounding split in its maturity threshold: fixed e2f4bdfe.
      Was: every active player gets a 0-game 2027 row (owner: "A measured first looks good", 2026-12-07; his
      ruling 2026-11-18 (c)). MEASURED: board byte-identical at round 0 (6f43b14a, 798 rows seeded) AND at a
      synthetic mid-season (round 12, half the players with 11 games: e123628b both ways). Lands as a
      store-only act, board unmoved. Mid-season adds (MSD/signings) need their row added with them.
- [x] FREEZE PAST SEASONS, LANDED 8cd58e45 (owner word 2026-12-07: "Revalued this time, but going forward frozen is fine").
      The card lands with today's re-valued figures; from then on a closed season's values are recorded once and
      never re-valued (they drift otherwise: synthetic mid-season moved 461 players' <=2024 values, Daicos 2024
      10,428 -> 10,270). Covers the card's year table and the -1/-2 lenses. Build it in the 1-4 act with P5-3 and
      item 4; also removes the year-by-year pass from every build (read the record instead of recomputing).
- [x] The weekly round path for 2027 (brief P2-1, or prove `land round` still works). Not run since 2026 R24; DONE 2026-12-09: tools/ingest lands home-and-away rounds (4dca5716..b4933ef3); a synthetic 2027 R1 landed end to end on a copy (branch p2-1-rounds-on-ingest, not merged), 30 gates green.
      tools/ingest.py stops on R files and expects exactly one 2027 row per player. A full practice round before R1.

- [x] Self-test round rehearsal on a 2027 tree: fixed (round 0 read as missing / out of range, no movers report
      before round 1, the synthetic score fixture shaped on retired players). 401af6dd, d16e8bf2. The rehearsal is
      a no-op round: a REAL 2027 round (scores applied, store rows edited) is still unproven until the practice round.
- [x] Engine guard: o38_mono takes log(v0 x factor) and crashes the whole build when a row with entry price 0 PARTLY: tools/ingest refuses scores for SPEC/Unlisted rows by name (4dca5716); the engine itself is unguarded.
      has live-season games (the five SPEC picks: Wigmore, Leary, Neocleous, Webb, Armstrong). Cannot happen
      while they are unlisted; guard it so a bad input is named, not a crash.

- [x] Ownership courier gap (found 2026-12-08): `ui/tools/ownership_store_apply.py apply` moves the store but does not FIXED d43a0483.
      re-anchor ui/data/movers.js when the season has no reports yet, so movers_ui goes red until
      round_movers.rederive_unreported is run by hand (done in the list-corrections commit). Make the courier do it.
- [ ] 2027 fixtures file before the first bye round: scores/fixtures.json is still 2026's (keyed by bare round), and
      tools/ingest refuses a bye-round entry from another season. Roll it to 2027 with the AFL fixture's byes.
- [ ] Files the round lane writes and tools/ingest does not: applied_rounds_ledger.json, finalization state/journal, the
      day-0 reference, and per-row round movement in board_view_working. Harmless for ingest rounds; matters only while
      `land round` is kept (P4-4).
- [ ] The sitter sheet describes 2026; a pinned 2027 sheet makes tools/ingest stop on any injured=Y player who played
      and send the round to `land round` (P2-1 point 7; the pins need a second writer, P4-4).
- [x] AFFL list limits (owner 2026-12-08): Brisbane (Jeremy Sharp kept unlodged), Geelong and West Coast (drafted one RESOLVED 2026-12-09: Corey Wagner (BRI) and George Stevens (GEE) to free agents, Brandon Leary (WCE) retired (bd51a01d, 78e231fb); every club now at its expected count.
      too many) each hold one player over the limit; the owner is resolving with the league. Then one ownership courier.
- [x] Lander gap: a store-edit act whose board does not move may carry `lineage: null`, and then no release-history FIXED d43a0483.
      entry is written, breaking the chain for the next act (found 2026-12-08: the seeding act; recorded after the
      fact in e45c21d6). Make spec validation require a lineage block whenever `store` moves.
- [x] Rollover runbook steps added by this stretch: before the flip, `tools/record_season_values.py --close <year>`; WRITTEN: docs/runbooks/SEASON_ROLLOVER.md (c2ce1688).
      after the round-0 board lands, `--start`; seed every active player's 0-game row for the new season (with a
      lineage block); check CI after pushing.

## Tidy-ups (owner-agreed order)
- [ ] P4-3 engine changes inside the lander (ends the hand re-pin/restamp; ~12 hand flips this month).
- [ ] P2-2 one movers.js writer.
- [ ] P4-1a the two retro guards fail loudly instead of skipping.
- [ ] P4-2 retired tooling.
- [ ] Before 2027 round 21: score inputs are named by round only (scores/R21.csv ... R24.csv, FW1-4, GF hold
      2026's files), so 2027's R21+ would land on 2026's. Season-qualify or archive them (with the finals bank below).
- [ ] Before the 2027 finals: season-qualify the finals bank (bank_from_landed_board.py writes values_r<feed>.json
      with no season, so a 2027 finals week would overwrite 2026's) and fixtures.json (narrow P2-4).
- [ ] P3-1 remainder: the separate season literals still hand-flipped (tools/ingest.py SEASON, round_entry /
      score_ingestor DEFAULT_SEASON_YEAR, round_catchup DEFAULT_SEASON, season_state.derive) and three 2026
      literals of unknown class (rl_export.py judgeable, conditional_prior.py cap=2026 x2).
- [ ] P5-1 / P5-2 / P5-4 engine consolidation (board unmoved).

## Value-model acts (each needs owner word and a movers list)
- [ ] Season-end severity, measured 2026-12-07 (engine's complete-season view, not the in-season blend):
      peak-age stars who drop 15 a game lose 22-60% (Xerri -57%, Rowell -60%); in a world where everyone repeats
      2026 the median player ends -26% and the board total -17% (762k -> 635k); late picks/rookies who play every
      game at 40 a game GAIN (Van Rooyen +32%, Dowling +83%) while a top pick doing the same equals not playing.
      PRACTICE ROUND 2026-12-09 (synthetic 2027 R1, realistic scores): after one round non-players fell a median 2.5%
      and players a median 1.5% (Daicos 78 -> -5.6%, Sheezel 106 -> -2.3%). The blend weight grows (8% R1, 44% R6,
      75% R12), so on that arithmetic the board drifts ~11% by R6 and ~20% by R12 (estimate). Recommended BEFORE R1.
- [ ] Dropped veterans rise at the rollover (owner query 2026-12-10). A closed season of under ~10 games counts almost
      nothing toward form (soft 10-game qualifying bar, built so an injured year doesn't wreck a proven player), and the
      rules for stalled players (D8 staleness cap, sit-out) only cover players with at most one qualifying season. So a
      listed, fit veteran who simply wasn't selected is penalised during the season, then regains it when the season
      closes. Measured: Reilly O'Brien 1060 -> 1314 at the 2027 rollover (2 games in 2026), Brayden Fiorini 438 -> 664,
      Jack Viney 326 -> 504. Fix options for the owner: treat a short season as negative evidence when the player was
      listed and not injured (the owner's injury sheet tells the two apart), or carry the in-season availability
      penalty across the rollover. Value-moving: owner word and movers list first.
- [ ] Age and surplus for merely-above-replacement veterans (owner query 2026-12-10): Andrew McGrath (SD, 29, 83 avg
      twice, SD replacement 78.3) at 1163, about pick 13-14, against Bailey Williams (30, 84) 661 and Brayden Maynard
      (31, 84) 579: the value falls steeply between 29 and 31. Review the small-defender age curve and the surplus
      credit for players a few points above replacement, with the season-end severity work.
- [ ] Engine game-count cliffs (complete-season value jagged in games played): Daicos 10,056 / 9,764 / 10,900 at
      22 / 23 / 24 games; Butters falls at 24; Sheezel lower at 3 games than 2 (the 3-game qualifier). The in-season
      blend smooths over +/-1 game, but the cliffs remain at season end and in history; fixing them at source moves
      today's board.
- [ ] P5-3 as-at -1/-2 boards; retirees off the board (banks are stale: seasons 2025/2024, pre-intake).
- [ ] P5-5 veteran damper.
- [ ] P5-6 grid-surface smoothing.
- [ ] +1/+2 lens rebuild (hidden by owner ruling): must pin the forward lens; it drops ~20% at the rollover.

## Later
- [ ] Thin late-pick ladder cells (ND>64 MID 320 > pick 64 = 100).
- [ ] The 71 players who moved -1/-2 at the draft intake (cause unidentified).
- [ ] P2-3 tools/player (before the next draft).
- [ ] P4-4 retire the old round lane (after a real 2027 round).
- [ ] P4-1b evidence archive / history rewrite (owner decision; docs/evidence is 231 MB).
- [ ] P4-5 stale-docs sweep (last). README of docs/plan restated (draft and rollover are done).

## Done this stretch
- Player card value by year landed fd594d07; lander round-0 fixes 401af6dd, d16e8bf2; 2027 checks 42d133c5.
- 2027 season rows seeded 48bbafd6; Draft Day season/threshold fix e2f4bdfe.
- 2027 rollover landed d1774541 (board f3226fb5); five rollover gates restated 115a7ea1.
