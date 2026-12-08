# WEEKLY SCORES — one command

This is the whole procedure for a home-and-away round (R1–R24) and a finals week (FW1–FW4, GF). It
replaces the finals-week runbook (`docs/evidence/finals_fw1_2026-08-30/RUNBOOK_finals_week.md`, kept
as history) and the prereg / arming / predicted-movers / lander-self-test steps it required. Owner
ruling 2026-09-24; rounds added on the owner's go-ahead of 2026-12-08 (P2-1).

    tools/ingest scores/R1.csv
    tools/ingest scores/FW3.csv

That's it. The week comes from the file name (`--week FW3` overrides). The owner sending the file is
the go-ahead; nothing else needs arming.

## A home-and-away round (R<n>.csv)

Everything below applies, plus what makes it a round:

- **In order.** Round n lands only when the season stands at round n-1 (season_state.json and
  expected_boot.json agree), and only once.
- **The calendar advances.** Inside the landing, before the build, the season clock and
  `expected_boot.as_of_round` move n-1 → n (derived at n from the edited store by
  `season_state.derive`); the contract follows at the contract step. The board is priced at round n.
- **Its own point, no column, no lineage entry.** Round n is recorded in the value / rank /
  positional-rank histories, and its weekly movers report is written
  (`engine/rl_after/ingestion/movers/movers_R<n>.json/.csv` and the `ui/data/movers.js` entry). The
  next out-of-round act's lineage entry is bridged by that report.
- **Byes.** A round with no `scores/fixtures.json` entry is one where all 18 clubs played; if the
  scores field fewer sides, the run stops and asks for the round's entry (`weeks["<n>"] =
  {"label": "R<n>", "clubs": [...]}`). The tool never writes a round's fixture.
- **The sitter sheet.** The round runs on an UNCHANGED sheet (the round lane is the only writer of
  `data/sheet_pins.json`). While the sheet describes an earlier season (SITTER_2026 today) no round
  can contradict it; if it describes the live season and a listed player is injured=Y there, the run
  stops and says to land that round with `tools/land round`.
- **Speculative picks.** A score row that resolves to a SPEC / "Unlisted" row is refused by name
  (finals weeks too): sign him to his AFL club with a store edit first.
- **Bounds.** `tools/ingest_bounds.py` uses round limits measured on 2026 R21-R24 (non-player median
  ≤ 5%, re-set on the in-season R1 measurement; any one ≤ max(500 pts, 50%)); finals weeks keep theirs.

## What it does, in order

1. **Environment.** Pinned numpy, full clone history, playwright for the browser gates, clean tree.
   Fixes what it can, and names anything it can't, before any engine work starts.
2. **Names.** Every CSV name resolves by, in this order: an `--as "Name=key"` ruling given on this
   run, then a standing alias in `engine/rl_after/ingestion/catchup_identity_overrides.json`, then
   an exact name. If any name is ambiguous (two active Bailey Williams) or unknown, it stops before
   touching anything and lists every problem in one pass.
3. **Edits.** Each player who played gets games +1, and their average is re-averaged with the
   ingestor's own `_mean`. Career games is kept equal to the sum of the season rows for EVERY
   player (owner ruling 2026-09-24): a row that is short is corrected; a row ABOVE its season sum
   has no known cause and stops the week, named.
4. **Inputs commit.** `scores/<WEEK>.csv`, `scores/resolved/2026_<WEEK>.json` and
   `docs/evidence/ingest/2026_<WEEK>/` are committed first, so a failed run leaves nothing half-done
   and running the same command again is safe.
5. **Landing.** The edit is applied through the lander's store-edit transaction: byte-checked edit,
   build, pins, lineage, contract, UI, state, and every landing gate. It also runs one extra gate,
   `tools/ingest_bounds.py`, which refuses the week if players who did NOT play move by more than a
   median 1.5%, or any one of them by more than max(60 pts, 10%). Real weeks move them about 0.16%,
   so tripping it means something other than football moved the board. On any failure the lander
   restores every file byte-for-byte.
6. **After.** The /home/claude workspace is re-seeded, the movers are summarised, `valueboard.html`
   is rebuilt and smoke-tested, and it is pushed.

## When it stops

It says why, in words. Fix the cause and run the same command again.

- **A name.** Re-run with `--as "Name On Sheet=store-key"`. Once a name recurs, add it to the
  overrides file so it never needs asking again.
- **A gate.** Every file is already back as it was, and the log is in `/tmp/ingest_failed_<WEEK>/`
  (outside the tree, so the re-run starts clean). If the tool itself is wrong, fix the tool; do not
  work around it by hand. On success the log is committed to `docs/evidence/ingest/2026_<WEEK>/`.

`--check` resolves names and computes the edits without building anything (seconds).
`--no-push` commits but does not push. `git revert` undoes a week.

## Proof

Replaying FW2 through this command on a copy of the pre-FW2 tree (2026-09-24) reproduced the FW2
landing: store `a367386a` and board `d3fb6b48` byte-identical, 366 edits, and every player's value,
rank and movers entry identical. It differed only in dates, the engine version stamp and label text.
Measured: preflight 58s, landing 1,042s (the build 274s, the balanced sibling 548s, the UI 148s,
the gates 44s). No retries.

**The landing no longer builds a sibling (2026-10-14).** Every landing used to rebuild a second full
board — the "balanced sibling" — after the contract step and reconcile its fixtures (the sidecar,
`forward_vector_*`/`reference_vector_*`, a `test_forward_lens_*` oracle, the `balanced_board_md5`
field). Measured on 2026-10-13 it cost 548 s, 575 s and 1,839 s per landing, and nothing read the
result but its own parity checks. On the owner's word it is retired: the `sibling` step is gone from
the lever, edit and round sequences, `balanced_board_md5` is a frozen historical field in
`expected_boot` / `release_contract` / the sidecar (the `06d8af60` present-lens anchor in
`release_lineage` was always frozen and is untouched), and no gate reds on it. The week's landing is
now the build, the UI writers and the gates; the 548 s line above is history.

**The LTI register is retired (2026-10-14).** `LTI_REGISTER.md` — the owner-authored availability
sidecar pinned as the `register` identity — stopped being read at ORDER 42, when the owner's annotation
sheet (`docs/owner_annotations/SITTER_2026_v1.csv`) became the only injury truth; the Part-2 return
arm it fed shipped zero on every row from then on. On the owner's word ("retire the LTI register")
the file, its parser `lti_register.py`, the return arm (`derive_lti_return.py`, `lti_return_table.json`)
and the owner's `lti_repin.py` are deleted; bootstrap no longer seeds it, Guard 5 no longer asserts
it, and the board no longer carries an `lti_register_md5` stamp. `register` is a frozen historical
field in `expected_boot` / `release_contract` / the UI stamp at its last value `652d83e8`, carried by
the lineage step and the manifest check as an anchor, and no gate reds on it. Nothing about the
weekly landing changes: the sheet is the only availability input, pinned by `data/sheet_pins.json`.
