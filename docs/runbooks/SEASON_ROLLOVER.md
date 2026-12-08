# SEASON ROLLOVER — the end-of-season checklist

Written 2026-12-08 from the 2026 → 2027 rollover, which was done by hand as a series of acts between
2026-11-06 and 2026-12-08. Brief P3-2 (`docs/plan/P3-2_rollover-tool.md`) describes a single `tools/rollover`
command; until that exists, this is the procedure. `Y` is the season that has just finished, `Y+1` the new one.

Every step that changes the store or the board lands through the lander (`tools/landing/cli.py`) or the
ownership courier (`ui/tools/ownership_store_apply.py`), never by hand. Push after each landed step and check CI
(`gh api repos/lukemcalister10/afl-rl-engine/commits/<sha>/check-runs`): the 2027 rollover went red in CI for a
day because nobody looked.

## 1. After the Grand Final: real-life list changes
1. Transcribe the AFL's "ins and outs ahead of Y+1" page to `docs/inputs/afl_list_changes/Y.csv`
   (club, direction, name, detail; see that folder's README). Exits are OUT rows marked `retired` or `delisted…`.
2. Cross-reference with the owner's locations sheet: a blank AFL club on the sheet means delisted or retired.
3. One store-edit act retires every exit: `_retired: true` and `_last_listed: Y`. An AFFL-owned exit keeps
   their AFFL team (Stone, Perez, Lorenz and Stevens are the 2027 examples). Precedent:
   `docs/evidence/store_edit_delistings_2026_2026-11-06/`.
4. Players who come back or sign (PSD, SSP, category B) get un-retired or added in a store-edit act, with a
   0-game row for the live season if they have none (the `scoring[Y]` season add). Precedent:
   `docs/evidence/store_edit_roster_returns_2026-11-06/`.

## 2. After the AFL drafts: the draft intake
1. The owner's draft file (record, slot, player, AFL club, AFFL club, category) goes in a store-edit act adding
   every draftee row. Precedent: `docs/evidence/store_edit_draftees_2026-12-04/`. Show the owner the movers first
   (the 2026 intake moved 71 existing players by 1-2 points; the cause is still on the worklist).
2. Speculative AFFL picks (no AFL club) enter at 0 as type `SPEC`, AFL club `Unlisted`. They must be signed to an
   AFL club by a store edit before they can be given games (the engine crashes on games against a 0 entry price,
   and the weekly ingest refuses them).

## 3. After the AFFL draft and trades: ownership and picks
1. The owner's locations sheet goes to `docs/inputs/AFFL_Player_Locations.csv`, then
   `python3 ui/tools/ownership_store_apply.py check`, read the plan, then `apply`, then commit. The board doesn't
   move. Players missing from the sheet keep their side, so check every side's count against the league's limits
   (2027: 42 seniors + 4 rookies after the draft, then trades). A blank AFL club means delisted, not "unchanged":
   delist those players with a store edit.
2. The owner's pick workbook (`docs/inputs/AFFL_Pick_Locations.xlsx`) is re-ingested; picks of season Y are used.

## 4. The flip: the live season moves to Y+1
1. **Close season Y first**, while the live season is still Y and the board is the end-of-season board:
   `python tools/record_season_values.py --close Y`. It records each player's season-Y value in
   `data/season_values.json` once; past seasons are never re-valued.
2. Flip commit: `rl_model.LIVE_SEASON` Y → Y+1; `RL_M3_INPROG_Y` and `RL_EXPO_INPROG_Y` in `data/model_config.json`;
   the season clock to Y+1 round 0 (`season_state.derive`); `data/expected_boot.json` `as_of_round` 0. Then re-pin
   the engine identities and `python tools/restamp.py apply`.
3. The separate season literals still flipped by hand (worklist, P3-1 remainder): `tools/ingest.py` `SEASON`,
   round_entry / score_ingestor `DEFAULT_SEASON_YEAR`, round_catchup `DEFAULT_SEASON`, and the as-at seasons in
   `docs/evidence/walkforward_retro_2026-08-29/emit_asat_seasons.py`. Grep for the old year before landing.
4. Archive the season's movers record: `ui/data/movers.js` → `ui/data/archive/movers_Y.js`, and open a new
   bundle at round 0.
5. Land the rollover as a lever act whose `coherent_base` is the commit before the flip, so the lander's
   self-test rehearses on a self-consistent tree. Precedent: `docs/evidence/season_rollover_2027_2026-12-04/`
   (it also took the owner's new positions as eligibilities). Put every standing gate in its list; a spec's gate
   list now adds to the standard set rather than replacing it.
6. Check the listing facts: anyone brought back or signed during Y may still carry `_last_listed: Y`, which the new
   clock reads as a delisting. Clear it for every player on a Y+1 list (twelve players in 2027).

## 5. Round 0 of Y+1
1. **Record the start-of-season values** once the round-0 board has landed:
   `python tools/record_season_values.py --start`. The in-season model blends every player's projected
   season with this figure; it refuses unless the clock is at round 0.
2. Seed a 0-game Y+1 season row on every active player (owner ruling 2026-11-18), in a store-edit act with a
   lineage block (the lander now refuses a store move without one; the 2027 seeding act's missing entry broke the
   next landing). The board should not move. Precedent: `docs/evidence/season_seed_2027_2026-12-07/`.
3. Push and confirm CI is green on every workflow (final-integration, host-insensitive-gates, fv-provenance).

## 6. Before round 21 and before the finals of Y+1
Score files and the finals bank are named by round only (`scores/R21.csv`, `values_r<feed>.json`), so season Y's
files would be overwritten. Season-qualify or archive them before round 21 (worklist item).
