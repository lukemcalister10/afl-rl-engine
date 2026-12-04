# v0 retired for the ladder entry value; one factor between engine and pick currency — lever act, 2026-12-04

Owner words (verbatim, 2026-12-04): "any reference to v0 could instead use the pick value ladder entry value"; "All I want
is a system where everything is valued with pick 1 as the reference. So it should always be 3000. And a player who's 6000
should be considered 2x the value of that pick"; "Yes, we should re measure the exchange rate and now is probably a good
time"; "The picks sheet should use the board values? Yes, please prepare".

Change 1 — v0 retired (_merged_recover.py). entry_anchor(p) returns the pick-value-ladder entry value (day0_v0 x _PL_F)
wherever a ladder cell exists, and the v0-surface levels only where none does. Every v0 reader follows: the stalled and
mediocre staleness caps, the delisted remnant (2%), the ruck ceiling, the pool-ruck cap basis and the published v0 (card,
sidecar). The v0-surface levels survive only inside the #326 / ITEM B build asserts (_entry_anchor_levels).
one_source_selftest states entry_anchor == day0_v0 x _PL_F.

Change 2 — one factor. The display divisor 1.0524 (pick_redenomination.json, 2026-07-12) is retired to 1.0, and the
numeraire s is re-measured by the ORDER-28 method unchanged (Layer 1 + Layer 2 grace-A career delivered values, ND
2004-2021, local-linear kernel head, weighted PAVA). The adapted generators first reproduced the August LAYER2.json
byte-for-byte on the August engine. Today: head 2925.03 at s 0.9400914291048137, so H_raw = 3111.4339548372473 and
s = 3000 / H_raw = 0.9641856595850269. Players were x0.9401 / 1.0524 = x0.8933; now x0.9642 (+7.9% before any other move).
Picks do not move (curve_md5 1c3b22d1): pick 1 is 3000 by construction and today's fit re-anchored sits within about 1% of
the published curve at every pick. Evidence: docs/evidence/numeraire_remeasure_2026-12-04/.

Measured before the flight (a build of this tree, 498 s): board 32660fb4cef76b1d543ab45d54d75bf1 ->
1f9ea0360a6109f5e0e4ef1ad74df7ac. 711 rows on the movers list (MOVERS.csv): 608 up, 6 down, 97 unmoved; median +7.0%.
Players with no games (draftee prices are ladder cells) do not move; thin-record players move part of the way.
The v0 retirement alone moves 10 active players (MOVERS_v0_retirement_only.csv; Van Wyk 315 -> 402, Riley 341 -> 393).
No dry run (owner).
