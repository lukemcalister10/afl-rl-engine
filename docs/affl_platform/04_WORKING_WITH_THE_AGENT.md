# Working with the build agent

Status: DRAFT, 2026-12-08. Advice for the owner, from what has gone well and badly on the value engine in this
repository. The last section is a block to paste at the start of every agent session, or save as the new
project's `CLAUDE.md`.

## What to give the agent
1. The three documents, in order: 01_RULEBOOK.md, 02_PRODUCT_BRIEF.md, 03_TECHNICAL_BRIEF.md.
2. Pictures of the target: the Tapatalk Discussions tab, the forum index, a busy thread, a trade thread, a team list
   thread, a live draft thread, and phone views. The review of AFFL Live (with its screenshots and measurements) as
   the example of what to avoid.
3. Real data from day one: the export described in the technical brief, section 6. An agent building against made-up
   players builds the wrong thing.

## How to run it
1. **Plan the whole system first.** M0 produces the data model, the rules-to-code map, the hosting decision with
   its worst-case cost, and the milestone plan, and you sign them off before any feature is built. Building one
   piece at a time and wiring them together later is how AFFL Live ended up inconsistent.
2. **One milestone at a time, each with its proof.** The milestone table in the product brief says what "done"
   means and when to stop. Hold the agent to the proof, not to its description of the work.
3. **Ask for a short plan before each change, and approve it.** Especially anything that changes stored data or
   the database's shape.
4. **Make it look at its own work.** It opens the preview, uses the feature, and takes screenshots at phone and
   desktop widths of pages with real content. A model that only reads code is designing blind.
5. **Measure, don't estimate.** If it says something takes ten minutes or is "nearly fixed", ask what it measured.
   Repeated "nearly fixed" claims are the signal to stop and ask why the fixes keep missing.
6. **Same checks everywhere.** The checks the agent runs before saying "done" must be the checks the deployment
   runs. On this repository, landings passed their own checks and then failed the CI's different list.
7. **Keep checks fast and proportionate.** This repository's own safety machinery grew to an hour-long self-test
   on every change. Tests should run in minutes; slow ones run when the thing they protect changes.
8. **A worklist in the repository.** Every found problem, deferred item and open question goes in one file, so
   nothing is forgotten between sessions.
9. **Commit between steps** so any one can be undone.
10. **Spend the stronger model where judgement matters**: the data model, the rules engine (emergencies),
    the draft room and the visual design. Mechanical work can use a cheaper one.

## Signs it is going wrong
- Two places in the code that decide the same fact (who won, what a list holds).
- A number on screen that disagrees with another.
- Features added before the milestone's proof passed.
- A paid service appearing in the plan without your sign-off.
- Tests that only pass on the agent's machine, or a check skipped "for now".

## Paste at the start of every session (or save as CLAUDE.md)

```text
PROJECT: the AFFL platform, a website for a 16-coach AFL fantasy keeper league running since 2007 on a Tapatalk
forum. Read docs/01_RULEBOOK.md, docs/02_PRODUCT_BRIEF.md and docs/03_TECHNICAL_BRIEF.md before anything else.
The rulebook is the law: every rule you implement cites its number, and has tests. Rule changes start in the
rulebook, never in code.

GROUND RULES
- Plan before you build. Give me a short plan and wait for my go-ahead before editing.
- One source of truth. Lists, pick ownership and ladders are derived from the ledger of events. Never store a
  second copy of a fact; never write the same fact from two places.
- The server decides permissions, lockouts, eligibility and limits, using the server clock.
- Work on the preview with a copy of real data; never on production data.
- Look at your own work: open the preview and screenshot populated pages at 390px and 1440px, before and after.
- If data is missing, say so and show a sensible fallback. Never invent it or show a guess as fact.
- No paid service, plan upgrade or card on file without my written sign-off.
- Run the one test command before saying anything is done; report its result. Measure times; don't estimate.
- Keep docs/WORKLIST.md current: problems found, items deferred, questions for me.
- Finish each task with: files changed, what you verified by looking, test results, and anything you chose not to do.
```
