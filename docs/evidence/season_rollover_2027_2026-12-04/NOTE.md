# The start-of-2027 rollover — store-edit act, 2026-12-04

Owner words (2026-12-04): "now that we're through the drafts, this is probably the time for it"; "2027 positions are
eligibility only"; and on the four rollover questions: "2027 round 0 now", positions "At the rollover", the 2026 injury
sheet "Retire it", picks "No, two years only", club rating "51 assets: 41 + 5 + 5".

Flip commit (before this act): rl_model.LIVE_SEASON 2026 -> 2027 (every live-season read follows it, made one source the
same day); RL_M3_INPROG_Y / RL_EXPO_INPROG_Y 2027 (config); season clock 2027 round 0 by season_state.derive (calendar 0,
exposure 0, no 2027 rows created: a row appears on a player's first score); expected_boot.as_of_round 24 -> 0; the pick
ingest's base year read from the clock, two issued years, 2026 ledger rows are used picks (left in the workbook as
history); Ladder multipliers 2027 1.0, 2028 0.9; the UI reads the pick years from the club bundle.

This act: the eligibility column takes the 2027 positions from the owner's 2027 locations sheet (161 players change, 627
unchanged; four draftees without a 2027 position and the six players not on the sheet keep theirs).

List status at the rollover (owner word 2026-12-06, "Yes please proceed"): twelve players brought back or signed during 2026
carried `_last_listed: 2026`, which the 2027 clock reads as a delisting. All twelve are on the owner's 2027 sheet with an AFL
club, so the field is cleared (null = still listed, as for every other listed row): Coe, Mirkov, Stevens, Banfield, Bedendo,
Dawson, Sellers, Kreuger, Jones, Bell, Knevitt, Steely Green. Eleven unplayed 2024 national/rookie draftees on 2027 lists (Smillie, Bowman, Barrat, Nicholls, Molier, Andrew, Carr,
Hoffman, River Stevens, Riddle, Pike) fell out of the engine's unplayed window (draft year within two seasons of the live
one). The engine now reads list status instead: an unplayed draftee is current while his row is listed (not retired, no
last-listed season before the live one). On the 2026 store that is the same set the window gave, so the 2026 board is
unchanged; at 2027 it keeps these eleven, and the rule does not lapse at the next rollover.
