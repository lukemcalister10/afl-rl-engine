# The 2026 draft intake — store-edit act, 2026-12-04

Source: the owner's completed draft sheet (affl_draft_2026_1.csv) and the 2027 locations sheet
(AFFL_Player_Locations_2027_Final.xlsx), uploaded 2026-12-04. The locations sheet is the authority for AFL clubs (the
draft sheet's rookie clubs had shifted when rookies were reordered; owner: "Locations sheet is correct").

## Rows (87, via add_row)
- National picks 1-62: type ND at the pick; `_cat` Next Gen / Academy / Father-Son from the sheet's category.
- Rookie draft R1-R10: type RD at the rookie pick (rookie values are positional; the pick carries no value).
- Indigenous rookies (5): type SSP, `_cat` Indigenous Rookie (owner: "SSP for indigenous rookies. NGA cap yes.").
- Ireland (2) IRE, Unregistered (2) UNR.
- Picks 63-67 (Wigmore, Neocleous, Armstrong, Leary, Webb): type SPEC — the speculative AFFL pick, signed level 0, AFL
  club "Unlisted" (owner: "assign them 0 rating ... they count as a list number now"; "Add unlisted to the system").
- Marcus Lee on the draft sheet is Cody Lee (owner). anthony-long-1 (a retired 2009 Anthony Long holds anthony-long).
- Positions: drafted = present = future = position 1; a split adds alternate_position / p_dual_stream (development) and
  `_v0_blend` (the fixed drafted blend the v0 reads; engine flip commit before this act). Eligibilities from the 2027
  column of the locations sheet. No scoring rows (the start-of-2027 update seeds 2027). Pickless rows `_force_active`.
- AFFL team from the locations sheet ("Free Agents" for blanks).
The sheet and the positioning register carry all 87.
