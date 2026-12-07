# Worklist — the running list (owner order agreed 2026-12-07)

Updated at every step. An item leaves this list only by landing (commit cited) or by the owner dropping it.
Briefs referred to are in docs/plan/ (status audited at d1774541, 2026-12-06).

## Now
- [x] Player card: value by year from the draft (year 0). Landed fd594d07 (board 6f43b14a, no value moves), with the
      AFL-club courier test fix (Ben Camporeale, 32a4b314).
- [ ] CI has been red on main since the rollover push (d1774541): final-integration failed on round-0 checks (fixed
      in 42d133c5, with invariant_proof's lens years, which the rollover spec's own gate list had left out);
      fv-provenance hit its 30-minute limit (it ran 28-29 min before; the year-by-year pass adds ~7 min per fresh
      CI build). Raise fv-provenance timeout-minutes 30 -> 60 after the card lands; confirm CI green on the push.
- [x] Lander round-0 fixes so any landing can pass its self-test on a 2027 tree: 401af6dd, d16e8bf2.

## Next: the in-season act (owner word 2026-12-06: "do 1-4 after this")
One act, one movers list for owner approval:
- [ ] 1. In-season smoothing: threshold steps; the mid-season dip when the M3 weight snaps at 11 games.
- [ ] 2. In-progress-season blend fixes: the reference counted twice (fE·w); the KPF `_partial` gate step at fE=1;
      UNCOMP C over-weighting.
- [ ] 3. The O41 `_O41_PRED8` ordering bug.
- [ ] 4. The -1 yr (2026) lens formed without a clock re-pin: 59 players about 0.1% off (Daicos 11,166 shipped,
      11,155 re-pinned). Decide together with brief P5-3 (as-at -1/-2 boards), which replaces these lenses.
- [ ] #6. The club pop-up's positions (ui/app/positions_data.js, from AFFL_Player_Locations.csv "Position/s")
      take the 2027 positions: 162 players differ today (owner word 2026-12-07: "fold into the 1-4 act").
- [ ] #10. A round-only pick search ("2027 1st") lists every club's current-year pick (owner agreed 2026-12-06).
- [ ] Check briefs P5-3 and P5-6 against items 1 and 4 before building, so the same code is not done twice.

## Before 2027 round 1
- [x] Seeding LANDED 48bbafd6 (store a272e1df, board 6f43b14a unmoved, 798 rows). Its gate found the Draft Day data
      reading 2026 as the current season and a rounding split in its maturity threshold: fixed e2f4bdfe.
      Was: every active player gets a 0-game 2027 row (owner: "A measured first looks good", 2026-12-07; his
      ruling 2026-11-18 (c)). MEASURED: board byte-identical at round 0 (6f43b14a, 798 rows seeded) AND at a
      synthetic mid-season (round 12, half the players with 11 games: e123628b both ways). Lands as a
      store-only act, board unmoved. Mid-season adds (MSD/signings) need their row added with them.
- [ ] FREEZE PAST SEASONS (owner word 2026-12-07: "Revalued this time, but going forward frozen is fine").
      The card lands with today's re-valued figures; from then on a closed season's values are recorded once and
      never re-valued (they drift otherwise: synthetic mid-season moved 461 players' <=2024 values, Daicos 2024
      10,428 -> 10,270). Covers the card's year table and the -1/-2 lenses. Build it in the 1-4 act with P5-3 and
      item 4; also removes the year-by-year pass from every build (read the record instead of recomputing).
- [ ] The weekly round path for 2027 (brief P2-1, or prove `land round` still works). Not run since 2026 R24;
      tools/ingest.py stops on R files and expects exactly one 2027 row per player. A full practice round before R1.

- [x] Self-test round rehearsal on a 2027 tree: fixed (round 0 read as missing / out of range, no movers report
      before round 1, the synthetic score fixture shaped on retired players). 401af6dd, d16e8bf2. The rehearsal is
      a no-op round: a REAL 2027 round (scores applied, store rows edited) is still unproven until the practice round.
- [ ] Engine guard: o38_mono takes log(v0 x factor) and crashes the whole build when a row with entry price 0
      has live-season games (the five SPEC picks: Wigmore, Leary, Neocleous, Webb, Armstrong). Cannot happen
      while they are unlisted; guard it so a bad input is named, not a crash.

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
