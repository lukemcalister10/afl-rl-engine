# AFFL platform: technical brief

Status: DRAFT, 2026-12-08. Read with 01_RULEBOOK.md (what the system must do) and 02_PRODUCT_BRIEF.md (why, for
whom, in what order). Decisions marked **[SIGN-OFF]** need the owner's written approval before work that depends on
them starts.

## 1. Principles (from what went wrong before, here and on AFFL Live)

1. **One source of truth, everything else derived.** Lists, pick ownership and ladders are computed from a ledger
   of recorded events (trades, delistings, draft selections, elevations, LTI moves, results), never edited as
   separate copies. Two writers for one fact is how numbers end up contradicting each other on screen.
2. **Every number can be explained.** For any list, pick, score or ladder position the system can show the events
   that produced it, and the state at any past date can be reproduced.
3. **Rules are code with tests, numbered like the rulebook.** Each rule in 01_RULEBOOK.md maps to code that cites its
   number and to tests that prove it. A rule change starts in the rulebook.
4. **The server decides.** Every permission, lockout, eligibility and limit is checked on the server, with the
   server's clock. The interface may check early for convenience but is never trusted.
5. **The checks you run before saying "done" are the checks the deployment runs.** One test command, used locally
   and in CI; nothing reaches production that didn't pass it.
6. **Boring, well-documented technology** that a future admin or another agent can pick up from the documentation.

## 2. Hosting and cost **[SIGN-OFF]**

Requirement: free to run, or a known, capped, signed-off cost. A free plan must **stop at its limits rather than
bill**, and must **not pause in a quiet off-season**. Load is tiny (16 coaches, about 900 players, thousands of
records over years), with spikes during live drafts and live scoring.

Checked on 2026-12-08; the agent must re-check each vendor's current terms at M0:

| Option | Fit | Risks |
|---|---|---|
| **Cloudflare (recommended)**: Pages or Workers for the site and server logic; D1 (SQLite) for the database; Durable Objects for the live draft room and live score fan-out; Cron Triggers for polling scores | Free plan operations fail with an error at a limit instead of billing; nothing pauses; Durable Objects (SQLite-backed) are available on the free plan; Workers free plan about 100,000 requests a day | D1 free-plan queries fail once the daily read or write limit is passed (enforced from September 2026); 10 ms CPU per request on free; design for it |
| Supabase (what AFFL Live used) | Postgres, auth and realtime in one | Free projects are **paused after 7 days of low activity**, a real risk in the off-season; no backups on free; Pro is about $25 a month |
| Firebase | Free auth and hosting; Firestore daily quotas | Server-side functions need the pay-as-you-go Blaze plan with a card on file (verify), which can bill |

**Sign-in.** Passwordless by email, so there's nothing to forget or leak. Two ways on Cloudflare:
- Cloudflare Access with one-time PINs (free plan covers up to 50 users): no sign-in code to write. It protects
  paths, so the coach area sits under one path while public pages stay open. Each PIN expires after 10 minutes, and
  email scanners that open links can "use up" a PIN.
- App-level email codes or links, sent through a transactional email service's free tier (limits to verify).
The agent recommends one at M0 with its trade-offs.

**Other costs.** A domain name is optional (roughly $15–25 a year; a free `*.pages.dev` or `*.workers.dev`
address works without one). Everything else should be $0. The M0 sign-off states the worst case in writing.

**Ownership.** The hosting account, code repository and domain belong to the league, not a person: a league email
address owns them, at least two people hold access, and the admin handover document (section 9) says how to pass
them on. No personal card on any account unless the owner signs off a paid plan.

## 3. Shape of the system

- One repository, TypeScript end to end, one web app that works well on phones and can be installed (PWA).
- Server logic in Workers; database D1; one Durable Object per live draft and per live round for real-time updates
  to everyone watching (WebSockets, falling back to polling).
- A rules module with **no database or network access**: pure functions from (state, action, time) to (allowed or
  refused with the rule number, new events). Everything else calls it. This is where the tests concentrate.
- A scheduled score poller during game windows, writing raw snapshots and derived scores.
- Nightly export of the whole database to a private GitHub repository (free, versioned, restorable), and an export
  before every schema change.

## 4. Data model (first cut; the agent refines it at M0)

Reference data:
- **Season**, **Round** (number, type: home and away or finals; lockout time; partial-lockout flag and early
  lockouts), **AFLGame** (teams, scheduled start, venue), **AFFLMatch** (round, home and away club).
- **Club** (16; name, colours, logo), **Coach** (user; email, display name, avatar, club), **AdminTerm** (coach,
  season, from, to).
- **Player** (stable id, names, date of birth), **PlayerSeason** (AFL club, AFL list status), **Eligibility** (per
  player per SuperCoach update window: DEF, MID, FWD, RUC, any combination), **KPPStatus** (per player per year),
  **DraftNomination** (per player per year), **AFFLHistory** (ever on an AFFL list: derived from the ledger).

The ledger (append-only; current state is derived from it):
- **ListEvent**: player added to or removed from a club's senior, rookie or LTI list, with date, cause (draft,
  trade, delisting, elevation, LTI move or return) and the event that caused it.
- **Pick** (draft type, year, round, original club) and **PickEvent** (issued, traded, used, forfeited).
- **Trade** (parties, items: players and picks each with from and to, lodged by and when, each club's
  confirmation time, status, cancellation or admin reversal with reason).
- **Draft** (type, year, settings: time limits, clock hours, order), **DraftSelection** (pick, player, by whom,
  when, auto or skipped), **PreferenceList**.
- **TeamSheet** (club, round, 23 positioned slots, ordered emergencies, captain, vice-captain, submitted at, by,
  and every earlier version).
- **PlayerGameScore** (player, AFL game, SuperCoach points, took the field, injury substitute, time on ground,
  provisional or confirmed, source snapshot).
- **Result** (derived per AFFL match: SuperCoach totals, AFFL scores, emergencies applied, penalties, admin
  corrections with reasons).
- **AdminAction** (who, what, why, when; visible to every coach).

Derived views (computed, never stored as independent truth): current lists, pick ownership, ladder, finals
bracket, draft pools, compliance status per club.

## 5. Hard parts, specified before they are built

1. **Emergencies and indirect replacement (rule 2.11)**: a search over legal re-arrangements of the 23 given
   eligibility, the key-position slot rules (2.7) and partial-lockout freezes (3.3, 3.4). Write it as a pure
   function; test it with every worked example the admins can supply plus generated cases, and against real past
   rounds where the outcome is known.
2. **Live scoring.** First job at M0: identify where reliable live SuperCoach scores come from, the terms of use,
   rate limits and how it fails. AFFL Live had a working source in 2026; we don't have its code, so this is found
   independently. Scores are provisional until confirmed (rule 4.1). Store every raw snapshot so any score can be
   traced. If the feed is down, an admin uploads the round's CSV and the same code scores it.
3. **The live draft room.** Server-authoritative clock in a Durable Object; on-the-clock, time limits that only run
   within clock hours, auto-pick and skip rules (7.5), preference lists, pick trades during the draft with the
   "can use it" check (7.10), reconnects and duplicate submissions handled, every pick logged. Load-tested with 16
   simulated coaches plus spectators. Two full mock drafts with real coaches before any real draft (M4).
4. **Time.** Store UTC, show Melbourne time, test across daylight-saving changes. Lockout is decided by the server
   clock to the minute (rule 2.1). Late penalties need the game timings defined (rule 2.13).
5. **Checkpoints, not blocks (rule 1.3).** List limits warn with a deadline and are enforced at checkpoints;
   trades are not blocked outside them.

## 6. Data to start with
- Players, AFL clubs, positions, AFFL clubs and lists, and picks: exported from this repository's store
  (`engine/rl_after/rl_model_data.json`, `docs/inputs/AFFL_Player_Locations.csv`,
  `docs/inputs/AFFL_Pick_Locations.xlsx`) as of the start of 2027, then checked club by club with the owner.
- Fixture and the KPP list: from the admins each pre-season.
- History (premierships, past ladders, honour board): typed in or imported later; never invented.

## 7. Testing and acceptance
- **Rules tests**: at least one test per rule number, including the edge cases written in the rulebook.
- **Replay tests**: real 2026 trades, drafts and rounds replayed, with results compared to the official record.
- **End-to-end browser tests** at 390px and 1440px: two coaches lodging and confirming a trade; a full side
  submitted and locked; a partial lockout; a draft with picks from several sessions at once; an admin correction.
- **Screens checked by eye**: the agent opens its own preview and takes screenshots of populated pages before and
  after every visual change.
- **One command** runs all of it, locally and in CI; deployment to production only from the main branch after it
  passes.

## 8. Environments and safety
- Local, preview (a copy of real data, never live) and production. Coaches never see work in progress.
- Database changes are written as migrations, reviewed, run on the preview first, with an export taken before.
- A restore from the nightly export is rehearsed before launch, and the time it takes is measured.
- Permissions are checked server-side for every action; personal data is limited to coaches' email addresses and
  display details.

## 9. Handover (admins change every year)
- `ADMIN_HANDOVER.md` in the repository: how to give and remove the admin role, who holds the hosting and domain
  accounts, how to restore from backup, how to run a draft, what to do when the score feed fails.
- The admin role is data in the system, handed over in the system after each election.
