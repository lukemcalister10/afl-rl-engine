# AFFL rulebook: consolidated draft for the platform

Status: DRAFT, 2026-12-09. Built from the 2021 edition, the amendments listed under it, and the owner's
clarifications of 2026-12-08 and 2026-12-09. Items marked **[GAP]** need the text of a linked forum thread. Items marked
**[DECIDE]** need an admin ruling. When the admins approve this document, it becomes the single source the
platform is built and tested against: every rule here becomes either something the system enforces, something
it shows, or something an admin does by hand. The column "Platform" says which.

- **Enforce**: the system prevents breaking the rule, or computes the outcome.
- **Warn**: the system shows the coach the breach and its deadline; it does not block. If it is still unresolved at
  the deadline (a checkpoint), it is flagged to the admins for an enforcement decision.
- **Admin**: an admin enters the decision; the system records and displays it.
- **Record**: honour system; the system keeps the record and the history.

## 1. Lists

| # | Rule | Platform |
|---|---|---|
| 1.1 | A club's list is a senior list and a rookie list. A senior player may be moved to the long-term injury (LTI) list. | Enforce |
| 1.2 | Limits: at most 42 senior and 4 rookie players. At least 32 senior players at every lodgement (from 2027). At the pre-draft list lodgement (the ND/PSD/rookie draft period), at most 37 senior players. After the main drafts (ND, PSD, rookie) every club holds exactly 42 senior and 4 rookie players. | Warn, checked at the checkpoints in 1.3 |
| 1.3 | **Checkpoints.** Limits are checked only at set moments. In the off-season (end of season to the drafts, and the drafts to round 1) and between rounds a club may go over. It must be within limits: at the pre-draft list lodgement; at the end of the main drafts (exactly 42 + 4); to take part in the SSP draft or the mid-season draft (it needs list space to pick); at round 1 lockout; and at every later lockout, including partial lockouts. | Warn the coach before; at the checkpoint, flag to the admins for a decision |
| 1.4 | Exception: a club already eliminated for the season is exempt from 1.3 for the rest of that season. | Enforce |
| 1.5 | Senior players may be named in the scoring side or as emergencies, unless on the LTI list, and stay on the senior list indefinitely. | Enforce |

### Long-term injury list
| # | Rule | Platform |
|---|---|---|
| 1.6 | A senior player may be moved to the LTI list on a date if expected to miss at least eight weeks from that date (physical or mental health; not suspension, AFL or club imposed). The coach decides and self-reports. | Record (coach's decision), visible to all |
| 1.7 | A player on the LTI list cannot be named in the scoring side or as an emergency. | Enforce |
| 1.8 | A player stays on the LTI list for at least eight rounds from the move, even if he returns sooner: a coach who guessed wrong lives with it. | Enforce |
| 1.9 | After eight rounds, a player who plays a game must return to the senior list immediately. | Warn when the site's own data shows him playing an AFL game (state-league data is not needed); flag to admins if not actioned by the next lockout |

### Rookie list
| # | Rule | Platform |
|---|---|---|
| 1.10 | A rookie may be named in the scoring side or as an emergency only if he is the club's nominated rookie, or has been elevated in place of a senior player on the LTI list. | Enforce |
| 1.11 | Each club nominates one rookie in the pre-season; he may be selected freely while on that club's list that season. The choice is final at round 1 lockout. If he is traded after round 1 lockout, neither club may treat any player as a nominated rookie in his place. | Enforce |
| 1.12 | A rookie may be elevated in place of a senior player moved to the LTI list, and may then be selected freely until that senior player leaves the LTI list. The elevation cannot be undone unless the LTI player is traded or delisted, the rookie is traded or delisted, or the LTI player returns to the senior list. | Enforce |

## 2. Team selection (normal rounds)

| # | Rule | Platform |
|---|---|---|
| 2.1 | Each club submits its side before lockout: the scheduled start of the round's first game. A team submitted at the minute of the start time is in time; one minute after is late. | Enforce (server clock, recorded to the minute) |
| 2.2 | A side is 23 players (from 2026): a starting 18 of up to 6 defenders, up to 5 midfielders, up to 6 forwards and up to 1 ruck, plus a bench of 5 of any position. | Enforce |
| 2.3 | A position that cannot be filled with a playing, eligible player scores zero. Clubs must field as many players as possible, including making any rookie elevation that would fill a zero. | Enforce (scoring), Warn (missed elevation) |
| 2.4 | Each side names a captain and a vice-captain. The captain scores double. The vice-captain scores double only if the captain doesn't play, or is injured and replaced under the injury rule (2.12). | Enforce |

### Positional eligibility
| # | Rule | Platform |
|---|---|---|
| 2.5 | Defender, midfielder, forward and ruck eligibility follows the real SuperCoach competition, including its in-season updates, which apply from rounds 6, 12 and 18. | Enforce; eligibility is data imported per update, with history kept |
| 2.6 | Key-position eligibility (KPD, KPF) is set each pre-season from a source the admins choose (currently Stats Pro on afl.com.au). Once the admins publish the list, every classification is final for that year. | Admin publishes; Enforce after |
| 2.7 | Non-key forwards and defenders cannot be named at full back, centre half back, full forward or centre half forward. Key-position players cannot be named on the flanks, but can play in the pockets. | Enforce |
| 2.8 | The Westhoff/Maric rule. A dual-position player (for example MID/FWD in SuperCoach) may be listed on AFFL in one line only, so his key-position status for the other line is unknown. Practice so far: if he last held a key-position designation he keeps it; possibly also if he is over 190cm. **[GAP: topic t=10424 for the exact wording]** | Admin override: the system uses the last known designation and the admins can set it per player |

### Emergencies
| # | Rule | Platform |
|---|---|---|
| 2.9 | A club may name any number of emergencies, in priority order. | Enforce |
| 2.10 | Emergencies replace non-playing players in the order named. A non-playing player is one who does not take the field, or enters only as the injury substitute; a player subbed off during the game is not non-playing. | Enforce (needs per-player "took the field" and injury-sub data from the score feed) |
| 2.11 | An emergency may replace a non-playing player directly or indirectly, as long as nobody ends up in a position they are not eligible for. Indirect replacement uses a dual-position player or a bench player moving into the gap, and the emergency filling the spot that player vacated. | Enforce. This is a search over legal re-arrangements; it must be specified with worked examples and tested exhaustively |
| 2.12 | Injury rule: a player who is injured and plays under 25% time on ground is treated as non-playing, so an emergency can replace him. This may change in 2027 to "doesn't take the field after half-time"; the threshold must be a setting, not code. | Enforce with review: the system flags players who may qualify (from TOG data); the coach confirms the claim; the admins can overrule. **[GAP: topic t=10238 for the exact wording]** |

### Late submission
| # | Rule | Platform |
|---|---|---|
| 2.13 | Players not named before lockout are penalised: 10% before the end of the first quarter (fixed at 30 minutes after the first game's scheduled start); 25% from then until the first Saturday game; 50% after the start of the Saturday night games; 100% after the start of Sunday games. | Enforce, from the fixture's game times |
| 2.14 | Applies per player named late, or to the whole side? The text says "any players not named before lockout". **[DECIDE]** | |

### Submission by another coach
| # | Rule | Platform |
|---|---|---|
| 2.15 | A coach may ask another coach to submit their side; the same rules and penalties apply, and it cannot be edited after lockout. | Enforce: a coach can grant another coach permission to submit for a round; every submission records who made it |

## 3. Partial lockout rounds

| # | Rule | Platform |
|---|---|---|
| 3.1 | The admins declare a round to be a partial lockout round. The admin sets the round's lockout time and names the 2 to 4 games (teams) with earlier lockouts; otherwise each game's scheduled start applies. | Admin sets; Enforce |
| 3.2 | Until full lockout, each player locks at the scheduled start of his own game: from then he cannot be added, moved or removed from the side or the emergencies. | Enforce |
| 3.3 | Emergency order is frozen around a locked emergency: nobody ahead of him may move behind him, and nobody behind him may move ahead of him. | Enforce |
| 3.4 | A locked player already in the side may still be moved to another position when that is needed for an indirect emergency replacement under 2.11. | Enforce |
| 3.5 | If the vice-captain is locked, the captain cannot be changed that round. | Enforce |
| 3.6 | A trade involving a locked player takes effect after that round's full lockout. | Enforce |

## 4. Scoring

| # | Rule | Platform |
|---|---|---|
| 4.1 | Scores are SuperCoach (Champion Data) points, official once confirmed on the SuperCoach site. | Enforce: live scores from the feed, marked provisional until confirmed; an admin can correct with a logged reason |
| 4.2 | A club's AFFL score is its total SuperCoach points divided by 20, rounded down (2000 → 100, 2019 → 100, 2020 → 101). The higher AFFL score wins. | Enforce |
| 4.3 | Level AFFL scores: the higher SuperCoach total wins. Level SuperCoach totals: a draw (in finals, see 6.3). | Enforce |
| 4.4 | Donut points: 50 SuperCoach / 2.5 AFFL points from 2026, after a 2025 trial at 20 / 1. **[GAP: topic t=10417]**: what earns a donut, which club receives the points, whether they count in points for (and so in the ladder tiebreak), and whether 2.5 AFFL points survive the divide-by-20 rounding in 4.2 | |
| 4.5 | With automatic scoring, a coach checks their own side's score and raises any dispute by 8pm the day after the round (replaces 9.7's duty to calculate it). | Record; disputes go to the admins |

## 5. Ladder and fixture

| # | Rule | Platform |
|---|---|---|
| 5.1 | 4 premiership points for a win, 2 for a draw. Points against and percentage don't count: clubs level on premiership points are ordered by total points for. | Enforce |
| 5.2 | The fixture is 30 rounds: every club plays every other twice, with triple rounds as required. **[DECIDE]**: is the fixture set by the admins each year (imported), or generated? Which AFL rounds map to which AFFL rounds? | Admin imports or generates; Enforce |

## 6. Finals

| # | Rule | Platform |
|---|---|---|
| 6.1 | AFL-style top-8 finals, except week 1 is chosen: 1st picks to play 3rd or 4th, and 5th picks to play 7th or 8th; 2nd and 6th play the others. | Admin sets the week-1 fixture by hand after the choices are made |
| 6.2 | Later weeks proceed as the AFL's. (The 2021 text gave the highest-ranked qualifying final loser a choice too; the current ruling says the following weeks proceed naturally.) | Enforce, using the AFL bracket |
| 6.3 | An exact draw on SuperCoach points in a final goes to the club higher on the home-and-away ladder. | Enforce |

## 7. Drafts

| # | Rule | Platform |
|---|---|---|
| 7.1 | Before the drafts the admins set a list lodgement time; at it every list must be within 37 senior players (and at least 32 from 2027). | Enforce at the checkpoint |
| 7.2 | Coaches pick for themselves or leave a preference list for someone to pick from. The draft admin sets the time limits (recently 2 hours for national draft round 1, 1 hour otherwise, with the clock running 8am to 10pm AEST). | Enforce: per-draft settings (limits, clock hours). Preference lists are held in the system, with notes, and a person picks from them (see 7.2a) |
| 7.2a | **Preference lists.** A coach keeps a ranked list with notes ("not two key forwards with my back-to-back picks") and can say "pick for me now" before their time is up. When they are on the clock and have either said so or run out of time, the list is offered to another coach to pick from, ideally one without a pick in the next 10 to 15 selections (the system shows who qualifies). Players already drafted are struck out live; the notes are shown first; who picked is recorded. If nobody picks from the list within a set time, the timeout rule (7.5) applies. Nothing is picked automatically from a list unless the coach has opted in to that. | Enforce |
| 7.2b | **Recovering from a mistake.** A draft cannot be redone, so the draft admin can pause the draft, and can undo the most recent pick (with a logged reason) only until the next pick is made. | Admin |
| 7.3 | After the main drafts (ND, PSD, rookie) every club holds exactly 42 senior and 4 rookie players, no more and no fewer. The SSP and mid-season drafts are optional: a club may not go above the limits, but may stay below. At least 32 senior players at every lodgement. | Enforce at draft end and at each draft's entry |
| 7.4 | Coaches are responsible for drafting eligible players. | Enforce: the system only offers eligible players (see each draft's pool) |
| 7.5 | **Timeouts:** in the national draft an expired pick takes the highest-ranked available real draftee; if none, the alphabetically next available player. In the PSD, rookie, SSP and mid-season drafts an expired pick is skipped. | Enforce |
| 7.6 | Picks are allocated two years ahead, in line with the AFL; picks two years away are allocated after the season. | Enforce |

### National draft
| # | Rule | Platform |
|---|---|---|
| 7.7 | Each club takes at least three selections. Rookie elevations linked to a draft pick count; elevations not linked to a pick do not. | Enforce |
| 7.8 | A club carrying fewer than three picks into the national draft has its senior maximum reduced by one per missing pick, from the national draft until the next pre-draft lodgement. | Enforce (automatic) |
| 7.9 | Eligible: nominated for at least one real AFL draft, and never on an AFFL list before. | Enforce, from player history |
| 7.10 | Picks may be traded during the draft, as long as list limits hold and the draft is not delayed. The "next five picks" lock is replaced by the system checking, at the time of the trade, that the receiving club can use the pick (list space and minimums). | Enforce |

### Pre-season (PSD), rookie, SSP and mid-season drafts
| # | Rule | Platform |
|---|---|---|
| 7.11 | PSD: optional. Pool: players who have been on an AFFL list before (including those delisted from an AFFL list that season); a player only ever on AFL lists is not eligible. | Enforce |
| 7.12 | Rookie draft: optional. Pool: anyone who has nominated for an AFL draft and is not on an AFL list. | Enforce |
| 7.13 | PSD and rookie picks may be traded after the list lodgement (when it is known how many picks each club holds) and before the pick is used. | Enforce |
| 7.14 | SSP draft: yearly, after the practice games and before round 1. To take part a club must have list space. Pool: every free agent when the draft starts: players who went undrafted (tracked by the system) plus players newly signed to AFL lists since the last drafting window, added by the admins. Order: **[GAP]** | Enforce; admins add new signings |
| 7.15 | Mid-season draft: optional, timed with the AFL's. Each club gets as many picks as it has empty senior spots at midnight AEST the night before; a club with no space cannot take part. Order: reverse points for (not ladder). Pool: free agents on an AFL list at the time of the draft: undrafted players tracked by the system plus new AFL signings added by the admins. | Enforce; admins add new signings |
| 7.16 | **Draft order** for the national, pre-season, rookie and SSP drafts is not in the 2021 text. **[GAP]**: is it reverse ladder (and where do finalists and the premier sit), and how are picks numbered across rounds? | |

## 8. Trades

| # | Rule | Platform |
|---|---|---|
| 8.1 | A trade names every club, player and pick involved and where each goes. The club that lodges it confirms it by lodging, and cannot cancel for 48 hours. | Enforce: a trade is a structured record, not a post |
| 8.2 | Every other club must confirm. If they haven't within 48 hours, a club that has confirmed may cancel. Trades should be confirmed as soon as possible. | Enforce, with notifications |
| 8.3 | Disputes about what was agreed must be raised before all clubs confirm. Once all have confirmed, only admins can reverse a trade, on sufficient grounds. | Enforce; admin reversal logged with a reason |
| 8.4 | Changing your mind after a trade is posted is unethical (honour rule). | Record |
| 8.5 | Pick trades update pick ownership automatically (replaces "paste it into the draft pick thread"). | Enforce |
| 8.6 | Trades and list limits: a trade may take a club over its limits outside the checkpoints (1.3); the system warns and shows the deadline. | Warn |
| 8.7 | A club may delist a player at any time except during a drafting window. A delisted player becomes a free agent, available in the next PSD, rookie, SSP or mid-season draft he is eligible for. | Enforce |

## 9. Coaches and club duties

| # | Rule | Platform |
|---|---|---|
| 9.1 | Each coach has a club logo of some sort as their display picture. | Enforce (default avatar is the club logo) |
| 9.2 | Submit a legal side on time every week; keep lists within limits at each checkpoint; take draft picks within the time limits. | Enforce or Warn as above |
| 9.3 | Announce extended absences in advance (the "Notification of Absence" thread). | Record (an absence notice feature, linked to the delegate who submits the side) |
| 9.4 | Team list and best-22 threads must be kept up to date (rule 10). | Replaced: the system's list and best-23 are always current by construction |
| 9.5 | Breaches earn a warning from the admins; repeated breaches can mean dismissal. Penalties such as stripping draft picks are at the admins' discretion. | Admin, logged |
| 9.6 | Admins are elected each year after the November drafts; the election stays a manual process. | Admin roles can be assigned and removed in the system |
| 9.7 | Team naming loops ("closing the loop"). **[GAP: topic t=11229]**: what the rule is; the Tapatalk report will bring the thread's text | |

## Still open
1. Donut points (4.4): what earns one, who gets the points, and how they meet the points-for tiebreak and the divide-by-20 rounding.
2. Draft order for the national, pre-season, rookie and SSP drafts (7.14, 7.16).
3. Late penalties (2.14): per player named late, or the whole side?
4. The fixture (5.2): set by the admins each year, or generated; and how AFFL rounds map to AFL rounds.
5. The exact wording of the Westhoff/Maric rule (2.8), the injury TOG rule (2.12) and team naming loops (9.7): from
   the Tapatalk report.
