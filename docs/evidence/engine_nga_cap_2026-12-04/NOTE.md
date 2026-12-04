# NGA cap — lever act, 2026-12-04

Owner words (verbatim, 2026-11-25): "NGA pathways should have a v0 no higher than the lowest draft pick. Given to get them
through that mechanism they have to be passed in at the draft. Ireland/Unregistered players are different as that's a
mechanism outside of the draft." 2026-12-04: "Implement the NGA cap."

Change (_merged_recover.py entry_anchor): a pool entrant who is NGA (type PDN, or `_cat` Next Gen) takes
min(signed level x board factor x age factor, star(future position, draft age, ND_CURVE_LAST)). The build-time pool
asserts (#326 own-level basis, ITEM B level-preserving) and one_source_selftest state the capped expectation.
Measured on the engine before the flight: 45 NGA pool rows; capped: toby-bedford (ND 75, 312.6 -> 153.0, active) and
atu-bosenavulagi (ND 77, retired). Post-draft NGA (PDN, 101.0) sits below the lowest cap (133.9). No dry run (owner).

Measured before the flight (a build of this tree, 494 s): board 32660fb4cef76b1d543ab45d54d75bf1, 0 player values move —
Bedford's record carries his rating; only his entry anchor (v0) changes.

Flight 1 aborted at pins (byte-exact): the board did not move at all (32660fb4 before and after), so the act now declares the
board unmoved.
