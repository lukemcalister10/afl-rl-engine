# AFFL platform: product brief

Status: DRAFT, 2026-12-08, for the owner (Luke). To be finished once the Tapatalk report is in.

## 1. The league

AFFL is an AFL fantasy keeper league: 16 coaches, running since 2007, on a Tapatalk forum with more than 160,000
posts. It is run by its coaches; admins are elected every year after the November drafts and act as custodians of
the game. Coaches are adults who have known each other for years. They use phones mostly, desktops at work, and in
trade and draft periods they visit several times a day, first to see what has been said since they were last there.

## 2. What hurts today

Everything administrative is manual:
- **Scoring**: coaches add up their own sides by 8pm the next day; ladders are calculated in Excel and posted.
- **Compliance**: list limits, eligibility, lockouts and late penalties are checked by people reading threads.
- **Lists**: after every trade, each coach updates their own list thread and best-22 thread by hand.
- **Draft picks**: traded picks are lodged by pasting the trade into pick-tracking threads; someone keeps the
  master record up to date.
- **Live drafts**: someone tracks the remaining eligible players by hand while picks are posted in a thread.

The cost of this shows in the record itself: on 2026-12-08 three clubs were found to hold one player more than the
limit after the drafts, because a list was lodged wrong and a draft took one too many. A system that holds the lists
would have shown that at the moment it happened.

## 3. What was tried: AFFL Live

A coach built AFFL Live (affl-live.com, a single-page web app on Supabase) in 2026 with AI help. Findings (the
interface review of 2026-11-12, and the owner's experience):
- **What worked**: live scores and results updated automatically and reliably during the 2026 season. Lists, trades
  and eligibility were automated.
- **What failed**: the live draft. A trial run was full of bugs; the real draft ran on Tapatalk.
- **What it lost**: the soul. Conversation never moved across: on the same trade, Tapatalk had three posts and AFFL
  Live "No comments yet"; four of five boards were empty; the 2026 Grand Final thread on Tapatalk had 92 posts.
  People were shown as club names or "Coached by Unknown". Small text, dark navy cards, conversations behind icons,
  pages 3,000 to 24,000 pixels long, no addresses to link to.
- **What eroded trust**: visible contradictions (two different 2026 premiers on one page; a completed match shown
  as 0 to 0; "19 new" above an empty inbox).

The owner has decided not to build on AFFL Live. This project starts fresh, and its builder will not have AFFL
Live's code. Lesson to carry: **features existing is not the goal; the experience of using them is, and every
number on screen has to be right.**

## 4. What must be protected (the soul)

From the review and the forum (to be completed from the Tapatalk report):
- **People first.** Every post shows the coach's face (club logo by default), name, club and time, the same
  everywhere.
- **Conversation is the main content**, never an attachment under data. A trade is a thread. A match is a thread.
- **The Discussions view**: one row per conversation, newest reply first, unread marked, who replied last, and a
  link straight to the newest unread post. Coaches rely on it.
- **Reading comfort**: post text at least 16px on desktop and 15px on phones, lines under about 80 characters, rows
  rather than dashboard cards, light theme by default.
- **AFFL identity**: the existing banner, logo and "Est. 2007"; club colours and logos supply the colour.
- **The league's history**: premierships, honour board, past seasons.
- **Plain, accurate wording.** No hype, no jokes in the interface, no emoji as icons. The coaches supply the
  personality.

## 5. The options

| | A. Replace Tapatalk | B. Companion beside Tapatalk |
|---|---|---|
| Scope | Everything: league data, admin, scoring, drafts and the community | League data, admin, scoring and drafts; conversation stays on Tapatalk |
| Fixes the pain points | Yes | Yes |
| Risk | The community has to move. AFFL Live shows this is where it fails | Low social risk; two places to visit |
| Logins | One | Two (Tapatalk offers no way, as far as is known, for an outside site to sign people in with their forum account; to be verified) |

**Recommendation: one system, designed as A, released as B first.** The data model, rules engine and design
system are planned for the whole thing from the start, so nothing is rebuilt later. Releases go in this order:
1. The league's records and admin (the companion): lists, players, picks, trades, drafts, team submission, live
   scoring, ladder, finals. Public pages need no login (ladder, lists, picks, results, draft board), so they can be
   linked from forum posts. Coaches log in only to act.
2. **Feed the forum, don't compete with it.** Every trade, draft pick, round result and ladder produces a
   ready-to-paste forum post. The forum gets better content, not emptier.
3. **Decision point**: once coaches use the companion for official actions, decide with the admins whether to add
   the community (Discussions, threads on trades and matches, chat) and move it across. If they do, they move one
   whole activity on a set date (trade confirmations and discussion first) and lock the matching Tapatalk forum
   with a pointer. Conversation follows the official action; a busy area beats five quiet boards.

## 6. Who uses it

| Role | Can |
|---|---|
| Visitor (no login) | See ladder, fixture, results, lists, picks, draft board, trade history |
| Coach | Everything a visitor can, plus: submit their side, lodge and confirm trades, delist, nominate their rookie, LTI moves (subject to rule 1.6), pick in drafts, hold a preference list, grant another coach permission to submit for them, post (once the community exists) |
| Admin (elected yearly) | Set lockouts and partial lockouts, fixture and week-1 finals, KPP list, draft settings; correct scores with a reason; reverse trades with a reason; apply penalties; hand the role over. Every admin action is logged and visible to all coaches |

## 7. Scope, by area

1. **Players**: every AFL player, with AFL club, SuperCoach positions (history kept per update), KPP status per
   year, draft nominations, AFL list status, and whether they have ever been on an AFFL list (drives draft pools).
2. **Clubs and lists**: senior, rookie and LTI lists; nominated rookie; elevations; limits shown against the next
   checkpoint, with warnings and deadlines.
3. **Picks**: every pick for the next two years, original club and current owner, with full trade history.
4. **Trades**: lodged as structured records, confirmed by each club, 48-hour rules, admin reversal, automatic list
   and pick updates, a page per trade.
5. **Drafts**: national, pre-season, rookie, SSP and mid-season; the live draft room (on the clock, time limits,
   clock hours, preference lists, auto-pick and skip rules, pick trading inside the draft with the "can use it"
   check); the eligible pool kept automatically. **This is the hardest feature to get right and the one AFFL Live
   failed: it needs full mock drafts with real coaches before any real draft, and a planned fallback to Tapatalk.**
6. **Team submission**: the 23 on a field, emergencies in order, captain and vice-captain, lockout and partial
   lockout, eligibility checked as you go, late penalties, submission by a delegate.
7. **Scoring**: live SuperCoach scores during games, emergencies applied by rule 2.11, provisional until confirmed,
   AFFL scores and results, admin corrections with reasons. A CSV upload as the fallback when the feed fails.
8. **Fixture, ladder and finals**: 30-round fixture, ladder ordered by points then points for, the AFL finals
   bracket with week 1 set by the admins.
9. **Compliance view**: one page showing every club's position against every rule that applies now.
10. **History**: honour board, past seasons, past trades and drafts. Importing old Tapatalk history is a separate,
    later job.
11. **Forum posts**: a copy button on every trade, pick, round result and ladder that produces the forum's own
    format (BBCode).
12. **Notifications**: by email at first (trade waiting for you, on the clock, side not submitted).
13. **Community (later, at the decision point)**: Discussions, threads on trades and matches, chat, reactions,
    quotes, avatars, unread state that works.

## 8. Not in scope
- Any change to the league's rules. The platform implements the approved rulebook (01_RULEBOOK.md); rule changes
  go through the admins and then into the rulebook first.
- Importing Tapatalk's 160,000 posts.
- Paid services of any kind without the owner's written sign-off of the cost.
- The value engine in this repository (it may later feed a trade calculator; not in the first releases).

## 9. Milestones, each with its proof and a kill point

| # | Milestone | Done when | Kill or rethink if |
|---|---|---|---|
| M0 | Rulebook approved by the admins; scope and technical brief signed off; hosting chosen with worst-case cost | The owner signs off all three | The live score source cannot be found or is clearly unreliable |
| M1 | Clickable design prototype: two visual directions on four real screens (a list of conversations or trades, a team list, a match page, the draft room), at phone and desktop widths | The owner picks a direction | Neither direction feels like AFFL after one revision |
| M2 | Real data, read-only: players, lists, picks, fixture, history imported; public pages live on a preview address | Every list and pick matches the league's records, checked club by club | Data can't be reconciled |
| M3 | Trades, delistings, picks, list checkpoints | A season's worth of real trades replayed with identical results | |
| M4 | Draft room | Two full mock drafts with real coaches, no blocking bugs | The second mock draft still has blocking bugs: run the real draft on Tapatalk and fix after |
| M5 | Team submission and live scoring | A full round scored live and matching the official SuperCoach totals for every club; emergencies and partial lockouts covered by tests | Scores don't match |
| M6 | Pre-season trial with all 16 coaches | Every club lodges its side through the platform for the practice round | Fewer than about 12 coaches use it without being chased |
| M7 | Decision point on the community | The admins decide | |

## 10. How success is measured
- No number on screen disagrees with another or with the official record.
- Every official action (trade, pick, side, delisting) happens in the platform, and nobody has to update a list by
  hand again.
- Zero failed logins, zero lost records.
- Coaches choose to use it: the trial measure in M6.
- It costs nothing to run, or exactly what the owner signed off, and it survives a change of admins.
