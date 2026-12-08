#!/usr/bin/env python3
"""tools/ingest — THE WEEKLY SCORE INGEST. One command, one file, no paperwork.

    tools/ingest scores/FW3.csv            # resolve, apply, build, check, commit, push, rebuild the app
    tools/ingest scores/FW3.csv --check    # resolve and show the edit only; writes nothing
    tools/ingest scores/FW3.csv --as "Bailey Williams=bailey-williams-wb"   # a one-off name ruling

WHY THIS EXISTS (owner, 2026-09-24, after a review of why FW2 took 27 hours and 13 attempts). A week
of scores had been going through the transaction built for MODEL changes, whose whole job is to prove
that nothing moved except what was predicted. A week of scores is the opposite — the store, the board
and everything built from them are supposed to move — so every safety check in that machinery fired
as a matter of course and each had to be satisfied by hand: a prereg, an owner-word field, a board
predicted in advance, a mover list that could only be measured by building the board first, and a
25-30 minute self-test on the first flight of every week. The owner ruled that weekly data takes its
own path without any of that.

WHAT IT STILL DOES, BECAUSE IT CHANGES WHAT THE OWNER RECEIVES:
  * every name is resolved to exactly one active player, or the run stops and lists the problems —
    including names that COLLIDE once a middle initial is dropped ("Bailey Williams" and "Bailey J.
    Williams" are two active players; FootyWire can print either as the first);
  * the averages are the ingestor's own arithmetic at the ingestor's own precision, called not copied;
  * the board is built by the same writers the lander uses — this tool orchestrates them, it does not
    own a second copy of any of them;
  * automatic limits on the result (tools/ingest_bounds.py, run as a gate): a week of football moves
    the players who played; if the players who did NOT play move by more than a whisker, something
    other than football moved the board and the week is refused;
  * every existing gate still runs, and the transaction still puts every file back exactly as it was
    if anything fails.

FINALS WEEKS AND ROUNDS. A finals week (FW1..GF) is football that does not advance the ladder (the
calendar holds at round 24, owner law 2026-09-02): it lands with an out-of-round column and a lineage
entry. A HOME-AND-AWAY ROUND (scores/R<n>.csv, P2-1, owner go-ahead 2026-12-08) DOES advance it: the
spec carries the `round_act` marker, the store-edit transaction advances the season clock and
expected_boot.as_of_round n-1 -> n (derived at n before the build), records numbered point n in the
histories instead of a column, writes the round's weekly movers report (movers_R<n>.json/.csv and the
bundle entry), and earns no lineage entry (the next out-of-round act is bridged by that report). A
round lands only on the round before it, and only on an UNCHANGED sitter sheet: a round that needs a
sheet re-cut goes through `tools/land round` (the pin file's sole writer, RULEBOOK P13), and this tool
says so when it applies. A bye round declares the clubs that played in scores/fixtures.json; a round
with no entry is one where every club played, and the tool stops if the scores say otherwise.

NO SPECULATIVE PICK PLAYS. A score row that resolves to a speculative AFFL pick (store type SPEC,
afl_club "Unlisted") is refused by name: he is signed to an AFL club by a store edit first. (His entry
price is 0, and a game on that row takes the engine's log of it.)

THE UNDO IS GIT. The scores and the resolved list are committed first (so a failed run leaves nothing
half-done and a re-run is safe), then the landing commits its own result. `git revert` undoes a week.
"""
import argparse
import collections
import csv
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, 'engine', 'rl_after', 'ingestion'))

STORE_REL = 'engine/rl_after/rl_model_data.json'
BOOT_REL = 'data/expected_boot.json'
MOVERS_REL = 'ui/data/movers.js'
OVERRIDES_REL = 'engine/rl_after/ingestion/catchup_identity_overrides.json'
PINNED_NUMPY = '2.4.4'
SEASON = 2027
#: What the lander files after its own commit. PREFLIGHT.json now rides the landing commit
#: (cli._arm_late_filers) and is listed here as belt-and-braces; the log and the report cannot be
#: in the commit they describe.
RECORD_FILES = ('FLIGHT.log', 'REPORT.json', 'PREFLIGHT.json')

#: THE OWNER'S NAMES FOR THE FINALS WEEKS -> the feed round each one is. The display names and column
#: prefixes come from round_movers (the one table the UI's copies are tested against).
WEEK_ALIASES = {'FW1': 25, 'FW2': 26, 'FW3': 27, 'FW4': 28, 'FW5': 29, 'GF': 29}

#: THE FINALS FIXTURE, WRITTEN BY THE WEEK THAT PLAYS IT (2026-10-13). round_movers.fixture_clubs
#: HALTS a finals report whose week has an empty club list — and FW3, FW4 and the GF landed with
#: exactly that, because the fixture was a hand step nobody owned (FW1/FW2 were typed in by hand).
#: The side count below was already being printed by this tool every week; now it is also written.
FIXTURES_REL = 'scores/fixtures.json'
#: the league's own finals shape (owner-declared 2026-09-09; scores/fixtures.json `_shape`): the
#: number of clubs each feed round fields. A derived count that disagrees stops the week.
FINALS_SIDES = {25: 4, 26: 8, 27: 4, 28: 4, 29: 2}
#: a club is a SIDE when MORE THAN THIS MANY of the listed players carry it as their store
#: afl_club; fewer is a player the store still has at a former club (a mover), not a club that
#: played. The threshold is the one this tool has printed under since 2026-09-24.
SIDE_MIN_LISTED = 3
#: the AFL's clubs. A home-and-away round with no fixtures.json entry is one where all of them played.
AFL_CLUBS = 18
#: the store's mark for a speculative AFFL pick not yet on an AFL list (type SPEC, entry price 0).
UNLISTED_CLUB = 'Unlisted'
SEASON_STATE_REL = 'data/season_state.json'
SHEET_PINS_REL = 'data/sheet_pins.json'
RL_MODEL_REL = 'engine/rl_after/rl_model.py'
HOME_AND_AWAY_ROUNDS = 24


def say(msg=''):
    print(msg, flush=True)


def die(msg):
    say('')
    say('STOPPED: ' + msg)
    sys.exit(1)


def md5(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


def sha256(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def git(*argv, check=True):
    p = subprocess.run(['git'] + list(argv), cwd=REPO, capture_output=True, text=True)
    if check and p.returncode != 0:
        die('git %s failed:\n%s' % (' '.join(argv), (p.stdout + p.stderr)[-1500:]))
    return p.stdout


def load_movers():
    src = io.open(os.path.join(REPO, MOVERS_REL), encoding='utf-8').read()
    i = src.index('{', src.index('__MATCHDAY_MOVERS__'))
    depth = 0
    for j, ch in enumerate(src[i:], i):
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return json.loads(src[i:j + 1])
    raise SystemExit('unterminated movers bundle')


# ------------------------------------------------------------------------------ the environment
def check_environment(need_build, src=None):
    """Everything that used to fail 45 seconds, or 70 minutes, into a flight — checked in seconds."""
    import importlib
    try:
        np = importlib.import_module('numpy')
        importlib.import_module('scipy')
        importlib.import_module('sklearn')
    except ImportError as e:
        die('this Python (%s) cannot import the pinned stack (%s). Run:\n'
            '  export PATH="$HOME/rl_venv312/bin:$PATH"   (or use the tools/ingest wrapper)'
            % (sys.executable, e))
    if np.__version__ != PINNED_NUMPY:
        die('numpy %s is not the pinned %s — the board does not reproduce off the pin '
            '(SHAKEDOWN.md: Maric 1426 vs 1409).' % (np.__version__, PINNED_NUMPY))
    if not need_build:
        return
    if os.path.exists(os.path.join(REPO, '.git', 'shallow')):
        say('  the clone is shallow; fetching full history (two gates need it) ...')
        p = subprocess.run(['git', 'fetch', '--unshallow', 'origin'], cwd=REPO,
                           capture_output=True, text=True)
        if p.returncode != 0:
            die('could not unshallow the clone:\n%s' % (p.stdout + p.stderr)[-800:])
    node_mod = os.path.join(os.path.dirname(REPO), 'node_modules', 'playwright-core')
    if not os.path.exists(node_mod):
        glob_pw = next((d for d in ('/opt/node22/lib/node_modules/playwright/node_modules/playwright-core',
                                    '/opt/node-tools/node_modules/playwright-core') if os.path.isdir(d)), '')
        if glob_pw:
            os.makedirs(os.path.dirname(node_mod), exist_ok=True)
            os.symlink(glob_pw, node_mod)
            say('  linked playwright-core for the browser gates')
    # The score file itself, dropped into scores/ and not yet committed, is the input — not dirt.
    mine = os.path.relpath(src, REPO) if src and src.startswith(REPO + os.sep) else None
    dirty = [l for l in git('status', '--porcelain', '--untracked-files=all').splitlines()
             if l.strip() and l[3:] != mine]
    if dirty:
        die('the tree has uncommitted changes. Commit or discard them first:\n  '
            + '\n  '.join(dirty[:12]))


def reseed_workspace():
    """The engine's harnesses run from a COPY of the repo in /home/claude. After every landing that
    copy is stale and the next engine run refuses (STALE BOOT). Re-seed it so it never is."""
    p = subprocess.run(['bash', os.path.join(REPO, 'bootstrap.sh')], cwd=REPO,
                       capture_output=True, text=True)
    if p.returncode != 0:
        die('bootstrap.sh failed:\n%s' % (p.stdout + p.stderr)[-1500:])


# ------------------------------------------------------------------------------ the week
def resolve_week(path, week_arg):
    import round_movers as RM
    label = (week_arg or os.path.splitext(os.path.basename(path))[0]).upper()
    if re.fullmatch(r'R\d+', label):
        return resolve_round(int(label[1:]))
    if label not in WEEK_ALIASES:
        die('cannot tell which week %r is. Name the file FW3.csv / FW4.csv / GF.csv, or pass '
            '--week FW3.' % os.path.basename(path))
    feed = WEEK_ALIASES[label]
    name = RM.FINALS_WEEK_NAMES.get(feed)
    prefix = [k for k, v in RM.FINALS_COLUMN_PREFIXES.items() if v == name]
    if not name or len(prefix) != 1:
        die('round_movers has no finals name/prefix for feed round %d' % feed)
    reports = load_movers().get('reports') or {}
    if str(feed) in reports:
        die('%s (feed round %d) is already on the board — its weekly report exists. Nothing to do.'
            % (name.title(), feed))
    missing = [r for r in range(25, feed) if str(r) not in reports]
    if missing:
        die('%s cannot land before feed round(s) %s — the finals weeks go in order.'
            % (name.title(), missing))
    return {'label': 'GF' if feed == 29 else label, 'feed': feed, 'name': name,
            'prefix': prefix[0]}


def round_order_problem(n, as_of_round, boot_round, season_year, reports):
    """-> None if home-and-away round `n` may land now, else the reason it may not. Pure.
    THE ONE OUT-OF-ORDER GUARD (P2-1): a round lands on the round before it — as_of_round + 1 in the
    season clock AND in the manifest — in the live season, and only once."""
    if not 1 <= n <= HOME_AND_AWAY_ROUNDS:
        return ('R%d is not a home-and-away round (1-%d). The finals weeks are FW1.csv .. GF.csv.'
                % (n, HOME_AND_AWAY_ROUNDS))
    if int(season_year) != SEASON:
        return ('the season clock is the %s season and this tool lands %d rounds'
                % (season_year, SEASON))
    if int(as_of_round) != int(boot_round):
        return ('the season clock (round %s) and expected_boot (round %s) disagree; nothing lands on '
                'a tree that does not know its own round' % (as_of_round, boot_round))
    if str(n) in reports or n <= int(as_of_round):
        return 'round %d is already on the board (the season stands at round %s). Nothing to do.' % (
            n, as_of_round)
    if n != int(as_of_round) + 1:
        return ('round %d cannot land before round %d — the season stands at round %s, and rounds go '
                'in order (a round lands only on as_of_round + 1).' % (n, int(as_of_round) + 1, as_of_round))
    return None


def resolve_round(n):
    ss = json.load(io.open(os.path.join(REPO, SEASON_STATE_REL), encoding='utf-8'))
    boot = json.load(io.open(os.path.join(REPO, BOOT_REL), encoding='utf-8'))
    why = round_order_problem(n, ss['as_of_round'], boot['as_of_round'], ss['season_year'],
                              load_movers().get('reports') or {})
    if why:
        die(why)
    return {'label': 'R%d' % n, 'feed': n, 'name': 'ROUND %d' % n, 'prefix': None, 'round': True}


# ------------------------------------------------------------------------------ the names
def _norm(s):
    s = unicodedata.normalize('NFKD', str(s))
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z]', '', s.lower())


def _first_last(s):
    """'Bailey J. Williams' -> 'baileywilliams'. Drops middle names and initials."""
    toks = [t for t in re.split(r'\s+', str(s).strip()) if t]
    return _norm(toks[0] + toks[-1]) if len(toks) >= 2 else _norm(s)


def resolve_names(rows, store, rulings):
    """name -> store key, or a list of problems. Order: a one-off --as ruling; the standing alias file's
    map_all rules; an exact display-name match to exactly ONE active player whose first+last name is
    not shared with another active player. Anything else is a problem, listed, never guessed."""
    active = [p for p in store if p.get('key') and not p.get('_retired')]
    by_name = collections.defaultdict(list)
    by_fl = collections.defaultdict(list)
    for p in active:
        by_name[_norm(p.get('player'))].append(p)
        by_fl[_first_last(p.get('player'))].append(p)
    keys = {p['key'] for p in active}
    ov = json.load(io.open(os.path.join(REPO, OVERRIDES_REL), encoding='utf-8'))
    standing, needs_ruling = {}, {}
    for o in ov.get('overrides') or []:
        if o.get('rule') == 'map_all' and o.get('stable_key'):
            standing[o['name'].strip().lower()] = o['stable_key']
        else:
            needs_ruling[o['name'].strip().lower()] = o.get('rule')

    out, problems, via = {}, [], collections.Counter()
    for name, score in rows:
        low = name.strip().lower()
        if low in rulings:
            key, how = rulings[low], 'your --as ruling'
        elif low in standing:
            key, how = standing[low], 'the standing alias file'
        else:
            exact = by_name.get(_norm(name), [])
            clash = by_fl.get(_first_last(name), [])
            if low in needs_ruling or len(clash) > 1:
                who = ', '.join('%s (%s, %s)' % (p['key'], p.get('player'), p.get('afl_club'))
                                for p in (clash or exact))
                problems.append('%-22s more than one active player could be meant: %s. Say which with '
                                '--as "%s=<key>"' % (name, who, name))
                continue
            if len(exact) != 1:
                problems.append('%-22s matches no active player. If it is a short form, say which '
                                'with --as "%s=<key>" (and add it to %s so it sticks)'
                                % (name, name, OVERRIDES_REL))
                continue
            key, how = exact[0]['key'], 'exact name'
        if key not in keys:
            problems.append('%-22s maps to %r, which is not an active player' % (name, key))
            continue
        if key in out:
            problems.append('%-22s maps to %s, which another listed name already took' % (name, key))
            continue
        out[key] = (name, score)
        via[how] += 1
    return out, problems, via


# ------------------------------------------------------------------------------ the edit
def compute_edits(resolved, store):
    import score_ingestor as SI
    decimals = SI.ROUND_DECIMALS
    mean = types.SimpleNamespace(round_decimals=decimals)
    by_key = {p['key']: p for p in store if p.get('key')}
    edits, problems = [], []
    for key in sorted(resolved):
        name, score = resolved[key]
        rows = [s for s in (by_key[key].get('scoring') or []) if s.get('year') == SEASON]
        if len(rows) != 1:
            problems.append('%s has %d %d season rows; a week adds to exactly one'
                            % (key, len(rows), SEASON))
            continue
        g0, a0 = int(rows[0]['games']), float(rows[0]['avg'])
        a1 = SI.ScoreIngestor._mean(mean, a0 * g0 + float(score), g0 + 1)
        edits.append({'key': key, 'field': 'scoring[%d].games' % SEASON, 'old': g0, 'new': g0 + 1})
        if rows[0]['avg'] != a1:             # a no-op field is dropped, not declared (validator rule)
            edits.append({'key': key, 'field': 'scoring[%d].avg' % SEASON,
                          'old': rows[0]['avg'], 'new': a1})
    # CAREER GAMES IS THE SUM OF THE SEASON ROWS (owner ruling 2026-09-24). Every weekly write since
    # R19 updated the season rows and not the career field, so 509 players fell 1-7 games short and
    # the young-player floor on the +1/+2 year views read them as less proven than they are. Every
    # week re-asserts it for EVERY row, so it cannot drift again. Short is the known cause (a write
    # that missed the career field) and is corrected; career ABOVE the season sum has no known
    # cause, so it halts the week and is named.
    for p in store:
        key = p.get('key')
        if not key or not isinstance(p.get('games'), int):
            continue
        seasons = sum(int(s.get('games') or 0) for s in p.get('scoring') or [])
        if key in resolved:
            seasons += 1                     # this week's game, added to the season row above
        if p['games'] > seasons:
            problems.append('%s: career games %d is ABOVE the sum of its season rows (%d) — no known '
                            'cause; the week stops until it is explained' % (key, p['games'], seasons))
        elif p['games'] != seasons:
            edits.append({'key': key, 'field': 'games', 'old': p['games'], 'new': seasons})
    return edits, problems


# ------------------------------------------------------------------------------ the fixture
def fixture_clubs(resolved_keys, store, feed):
    """-> (sides, movers). `sides` is the sorted list of clubs that fielded a side this week: the
    store afl_club of MORE THAN SIDE_MIN_LISTED listed players. `movers` is [(key, store_club)] for
    every listed player whose store club is not one of them — a player the store still has at a
    former club. He PLAYED (his score applies either way; afl_club prices nothing), and his store
    club is NOT evidence that club played, which is the whole reason the fixture exists.

    The side count is asserted against FINALS_SIDES: a week that derives three sides, or five, is a
    week whose scores file or store is wrong, and it stops here rather than writing a fixture that
    would mark hundreds of players DNP. Pure: reads nothing, writes nothing."""
    by_key = {p['key']: p for p in store if p.get('key')}
    clubs = collections.Counter(by_key[k].get('afl_club') for k in resolved_keys)
    sides = sorted(c for c, n in clubs.items() if c and n > SIDE_MIN_LISTED)
    movers = sorted((k, by_key[k].get('afl_club')) for k in resolved_keys
                    if by_key[k].get('afl_club') not in sides)
    expect = FINALS_SIDES.get(int(feed))
    if expect is not None and len(sides) != expect:
        raise ValueError('feed round %d fields %d clubs by the league\'s own shape, but %d side(s) '
                         'are listed with more than %d players: %s (counts %s). The scores file or '
                         'the store is wrong; nothing is written.'
                         % (int(feed), expect, len(sides), SIDE_MIN_LISTED, sides,
                            dict(clubs.most_common())))
    return sides, movers


def write_fixture_clubs(path, feed, sides, movers, resolved_rel):
    """Write this week's clubs into scores/fixtures.json. -> True if the file moved, False if the
    week already carried exactly these clubs (a re-run is safe). The week's entry must already be
    declared (its label and the series shape are the owner's, typed once); a declared week with a
    DIFFERENT non-empty club list is a conflict and raises — this tool fills a blank, it never
    overrules a hand-declared fixture. Serialisation is the file's own (indent=1, ASCII-escaped, no
    trailing newline), asserted by round-tripping the existing bytes first."""
    raw = io.open(path, encoding='utf-8').read()
    doc = json.loads(raw)
    if json.dumps(doc, indent=1) != raw:
        raise ValueError('%s does not round-trip at indent=1; refusing to reformat it' % path)
    weeks = doc.get('weeks') or {}
    wk = weeks.get(str(int(feed)))
    if wk is None:
        raise ValueError('feed round %d is not declared in %s — the week\'s label and the series '
                         'shape are the owner\'s; declare the week, then the ingest fills its clubs.'
                         % (int(feed), path))
    have = list(wk.get('clubs') or [])
    if have:
        if sorted(have) == sorted(sides):
            return False
        raise ValueError('feed round %d already declares clubs %s and this week derives %s. A '
                         'hand-declared fixture is never overruled by the ingest; reconcile it first.'
                         % (int(feed), have, sides))
    wk['clubs'] = list(sides)
    note = ('%d clubs, derived by tools/ingest from %s: every club carried as afl_club by more than '
            '%d listed players.' % (len(sides), resolved_rel, SIDE_MIN_LISTED))
    if movers:
        note += (' %d listed player(s) sit at another club in the store and are NOT evidence that '
                 'club played — %s. The store\'s afl_club is an identity field, stale for them until '
                 'the AFL Club courier (ui/tools/ownership_store_apply.py) moves it; nothing reads it '
                 'to price them.'
                 % (len(movers), ', '.join('%s (store: %s)' % (k, c) for k, c in movers)))
    wk['_note'] = note
    tmp = path + '.ingest_tmp'
    io.open(tmp, 'w', encoding='utf-8').write(json.dumps(doc, indent=1))
    os.replace(tmp, path)
    return True


def unlisted_problems(resolved, store):
    """-> one problem per score row that resolves to a SPECULATIVE AFFL pick (store type SPEC, or
    afl_club "Unlisted"). Such a row is on no AFL list, so he cannot have played; his entry price is
    0, and a game on his row takes the engine's log of it and stops the whole build. He is signed to
    an AFL club by a store edit first. Pure."""
    by_key = {p['key']: p for p in store if p.get('key')}
    out = []
    for key in sorted(resolved):
        row = by_key.get(key) or {}
        if row.get('type') == 'SPEC' or row.get('afl_club') == UNLISTED_CLUB:
            out.append('%-22s resolves to %s, a speculative AFFL pick (type %s, afl_club %s) who is on '
                       'no AFL list. Sign him to his AFL club with a store edit first, or take him out '
                       'of the file.' % (resolved[key][0], key, row.get('type'), row.get('afl_club')))
    return out


def round_fixture(sides, fixtures_doc, n):
    """-> (clubs_played or None, problem or None) for home-and-away round `n`. Pure.

    THE BYE-ROUND RULE (P2-1 point 4): a round with no scores/fixtures.json entry is one where every
    club played, which is what round_movers.fixture_clubs reads it as — so a round whose scores field
    fewer than all 18 sides and carries no entry would mark every player at a resting club as a DNP,
    and stops here. A bye round DECLARES the clubs that played (weeks["<n>"] = {"label": "R<n>",
    "clubs": [...]}, in a fixtures file of this season), and every derived side must be one of them."""
    weeks = (fixtures_doc or {}).get('weeks') or {}
    wk = weeks.get(str(int(n)))
    if wk is None:
        if len(sides) != AFL_CLUBS:
            return None, ('round %d fields %d sides (%s), not all %d clubs, and %s declares no entry for '
                          'it. A BYE ROUND declares the clubs that played — add weeks["%d"] = '
                          '{"label": "R%d", "clubs": [...]} — or the players at the resting clubs '
                          'would be recorded as DNPs. If every club did play, the scores file is short.'
                          % (n, len(sides), ', '.join(sides), AFL_CLUBS, FIXTURES_REL, n, n))
        return None, None
    if str((fixtures_doc or {}).get('season')) != str(SEASON):
        return None, ('%s declares round %d but describes the %s season. Roll the fixtures file to %d '
                      'before declaring a %d bye round.' % (FIXTURES_REL, n, fixtures_doc.get('season'),
                                                            SEASON, SEASON))
    clubs = list(wk.get('clubs') or [])
    if not clubs:
        return None, 'round %d is declared in %s with an empty club list' % (n, FIXTURES_REL)
    outside = [s for s in sides if s not in clubs]
    if outside:
        return None, ('round %d declares clubs %s, but the scores field sides for %s too'
                      % (n, clubs, outside))
    return sorted(clubs), None


def sitter_sheet_problem(resolved_keys, store, repo=REPO):
    """-> (note, problem or None). THE SITTER SHEET ON A ROUND (P2-1 point 7). The round lane re-cuts
    the owner's injury sheet and is the only writer of data/sheet_pins.json (RULEBOOK P13), so this
    path runs a round on an UNCHANGED sheet only. The sheet describes rl_model.SITTER_SEASON; while
    that is not the live season, no round can contradict it. When it is, a player who plays while the
    sheet carries him injured=Y needs a re-cut (ORDER 41/42 refuse the build otherwise), and the
    round goes through `tools/land round` instead."""
    pins = json.load(io.open(os.path.join(repo, SHEET_PINS_REL), encoding='utf-8'))
    sheet = os.path.join(repo, pins['sheet_path'])
    if md5(sheet) != pins['sheet_md5']:
        return '', ('%s does not match its pin in %s; the sheet is changed outside the round lane. '
                    'A round that needs a sheet re-cut goes through `tools/land round`.'
                    % (pins['sheet_path'], SHEET_PINS_REL))
    m = re.search(r'^SITTER_SEASON\s*=\s*(\d+)', io.open(os.path.join(repo, RL_MODEL_REL),
                                                          encoding='utf-8').read(), re.M)
    sitter = int(m.group(1)) if m else None
    note = ('%s unchanged (pinned); it describes the %s season' % (pins['sheet_path'], sitter))
    if sitter != SEASON:
        return note + ', so this %d round cannot contradict it and owes no re-cut' % SEASON, None
    by_key = {p['key']: p for p in store if p.get('key')}
    with io.open(sheet, encoding='utf-8') as fh:
        injured = {_norm(r.get('player')) for r in csv.DictReader(fh)
                   if str(r.get('injured') or '').strip().upper() == 'Y'}
    hit = sorted(k for k in resolved_keys if _norm(by_key[k].get('player')) in injured)
    if hit:
        return note, ('%d player(s) in this round are injured=Y on the sitter sheet: %s. The sheet '
                      'needs a re-cut, and tools/ingest runs rounds on an UNCHANGED sheet only (the '
                      'round lane is the sole writer of %s). Land this round with `tools/land round`.'
                      % (len(hit), ', '.join(hit), SHEET_PINS_REL))
    return note + '; no listed player is injured=Y on it', None


# ------------------------------------------------------------------------------ the act
def first_inputs_date(rel, repo=REPO):
    """The date of the FIRST commit that touched `rel`, or None if it has never been committed.
    The inputs commit is what a re-run must not repeat: the spec's `date` and column label are
    pinned to the day the inputs first entered the tree, so a re-run on a later day regenerates a
    byte-identical ACT_SPEC and makes no second commit."""
    p = subprocess.run(['git', 'log', '--reverse', '--format=%as', '--', rel], cwd=repo,
                       capture_output=True, text=True)
    first = (p.stdout.strip().splitlines() or [''])[0].strip()
    if p.returncode != 0 or not first:
        return None
    return datetime.date.fromisoformat(first)


def build_spec(week, csv_rel, csv_sha, resolved, edits, resolved_rel, ev_rel, date=None):
    if week.get('round'):
        return build_round_spec(week, csv_rel, csv_sha, resolved, edits, resolved_rel, ev_rel, date)
    from tools.landing import steps as ST
    boot = json.load(io.open(os.path.join(REPO, BOOT_REL), encoding='utf-8'))
    # THE DATE IS THE INPUTS' DATE, NOT TODAY'S (Phase 0.5, 2026-10-13): the column id and label
    # once embedded the day of the run, so a re-run on a later day generated a different column id
    # and a second inputs commit. The id is now the week's alone — `fw3-finals-week-3-2026` — which
    # still carries the `fw3-` prefix round_movers.FINALS_COLUMN_PREFIXES and finals_report.
    # feed_round_of key on; the date is the first inputs commit's when there is one.
    today = date or datetime.date.today()
    col = '%s%s-%d' % (week['prefix'], week['name'].lower().replace(' ', '-'), SEASON)
    n = len(resolved)
    what = '%s — %d players gain one game and a re-averaged %d season row' % (
        week['name'].title(), n, SEASON)
    gates = [dict(g) for g in ST.DEFAULT_GATES] + [
        {'name': 'ingest_bounds', 'argv': ['python3', 'tools/ingest_bounds.py', resolved_rel]}]
    return {
        'schema_version': 1,
        'act_kind': 'store-edit',
        'act': what.upper(),
        'date': today.isoformat(),
        'owner_word': ('Weekly scores supplied by the owner: %s (sha256 %s), ingested with '
                       'tools/ingest under the owner ruling of 2026-09-24 that weekly data takes its '
                       'own path.' % (csv_rel, csv_sha[:16])),
        'authority': 'owner ruling 2026-09-24 (the weekly ingest path)',
        'prereg': {'path': ev_rel + '/NOTE.md', 'board_before': boot['board'],
                   'board_after': None, 'reference_board': None, 'kill_switch': None},
        'edit': {'store': edits, 'expected_movers': None,
                 '_doc_expected_movers': ('not declared: a week of scores is checked by '
                                          'tools/ingest_bounds.py (a gate) instead of a mover list '
                                          'that could only be measured by building twice.')},
        'identities': {'moves': ['store', 'board'],
                       'unmoved': ['engine_head', 'rl_model', 'fv', 'config', 'register',
                                   'as_of_round']},
        'column': {'id': col, 'label': '%d/%d %s — %d players, one game each on the %d season row'
                                        % (today.day, today.month, week['name'], n, SEASON),
                   'after_round': int(boot['as_of_round'])},
        'lineage': {'doc': ev_rel + '/NOTE.md',
                    'owner_ruling_id': ['WEEKLY_INGEST_2026-09-24',
                                        'FINALS_LANE_2026-08-30_averages_and_game_counts_not_a_round',
                                        'CALENDAR_CEILING_2026-09-02_never_above_one'],
                    'owner_ruling': ('Finals scores are applied to the season row and the calendar '
                                     'holds at round 24; weekly data goes through tools/ingest.'),
                    'authority': 'owner ruling 2026-09-24', 'invariants': {}},
        'day0_rebase': {'state': 'off'},
        'evidence_dir': ev_rel,
        'gates': gates,
        'commit_message': '%s applied (tools/ingest) — %d players, %d store edits'
                          % (week['name'].title(), n, len(edits)),
    }


def build_round_spec(week, csv_rel, csv_sha, resolved, edits, resolved_rel, ev_rel, date=None):
    """The store-edit spec for a HOME-AND-AWAY ROUND: the `round_act` marker (spec.py), the calendar
    and the season clock declared moving, no column and no lineage entry (a round is IN round). The
    date is the first inputs commit's, as for a finals week, so a re-run regenerates it byte-identical."""
    from tools.landing import steps as ST
    boot = json.load(io.open(os.path.join(REPO, BOOT_REL), encoding='utf-8'))
    today = date or datetime.date.today()
    n, rnd = len(resolved), int(week['feed'])
    what = '%s — %d players gain one game and a re-averaged %d season row; the calendar advances %d -> %d' % (
        week['name'].title(), n, SEASON, rnd - 1, rnd)
    gates = [dict(g) for g in ST.DEFAULT_GATES] + [
        {'name': 'ingest_bounds', 'argv': ['python3', 'tools/ingest_bounds.py', resolved_rel]}]
    return {
        'schema_version': 1,
        'act_kind': 'store-edit',
        'act': what.upper(),
        'date': today.isoformat(),
        'owner_word': ('Weekly scores supplied by the owner: %s (sha256 %s), ingested with tools/ingest '
                       'under the owner ruling of 2026-09-24 that weekly data takes its own path, and the '
                       'owner go-ahead of 2026-12-08 for home-and-away rounds on it (P2-1).'
                       % (csv_rel, csv_sha[:16])),
        'authority': 'owner ruling 2026-09-24 (the weekly ingest path); P2-1 go-ahead 2026-12-08',
        'prereg': {'path': ev_rel + '/NOTE.md', 'board_before': boot['board'],
                   'board_after': None, 'reference_board': None, 'kill_switch': None},
        'edit': {'store': edits, 'expected_movers': None,
                 '_doc_expected_movers': ('not declared: a round of scores is checked by '
                                          'tools/ingest_bounds.py (a gate) instead of a mover list '
                                          'that could only be measured by building twice.')},
        'identities': {'moves': ['store', 'board', 'as_of_round', 'season_state'],
                       'unmoved': ['engine_head', 'rl_model', 'fv', 'config', 'register']},
        'round_act': {'number': rnd, 'scores': csv_rel, 'resolved': resolved_rel,
                      'scores_sha256': csv_sha},
        'column': None,
        'lineage': None,
        'day0_rebase': {'state': 'off'},
        'evidence_dir': ev_rel,
        'gates': gates,
        'commit_message': '%s applied (tools/ingest) — %d players, %d store edits, as_of_round %d -> %d'
                          % (week['name'].title(), n, len(edits), rnd - 1, rnd),
    }


def WEEK_CARRIERS(CA):
    """The two files a week's movers point writes that `land edit` never declared. FW2 got past this
    only because its bank (values_r26.json) had been committed by hand during a failed flight; FW3's
    third run passed all 21 gates and was refused at the commit step for these two. A file the landing
    writes must be one it commits (and, on abort, puts back)."""
    retro = 'docs/evidence/walkforward_retro_2026-08-29/'
    return (CA.G(retro + 'values_r*.json', 'finals_report / bank_from_landed_board (writer 4c)',
                 "the week's point on the movers list, banked from the landed board"),
            CA.F(retro + 'CONTROL_FAIL.json', 'emit_retro_series control (writer 4b)',
                 'the retro control report: which rows the newest bank and the live board disagree on'))


def ROUND_CARRIERS(CA):
    """The files a ROUND writes beyond a finals week's: its weekly movers report (writer 4r) —
    movers_R<n>.json/.csv, CREATED, so a glob, exactly as the round lane carries them."""
    return (CA.G('engine/rl_after/ingestion/movers/*', 'steps._round_report (writer 4r) / round_movers',
                 "the round's weekly movers report, movers_R<n>.json and .csv"),)


def run_landing(spec_path, ev_dir, week=None):
    """The lander's own step functions, driven without the self-test and the claims echo. Every file
    is put back exactly as it was if any step fails."""
    from tools.landing import cli as CLI, spec as SP, steps as ST, txn as TX, carriers as CA
    doc = SP.load(spec_path)
    doc['_spec_rel'] = os.path.relpath(spec_path, REPO)
    a = types.SimpleNamespace(root=REPO, spec=spec_path, selftest=False, dry_run=False,
                              report=os.path.join(ev_dir, 'REPORT.json'),
                              log=os.path.join(ev_dir, 'FLIGHT.log'), keep_work=False)
    pf = CLI._run_cheap_preflight(a, doc)
    carriers = CA.EDIT_CARRIERS + WEEK_CARRIERS(CA)
    if (week or {}).get('round'):
        carriers = carriers + ROUND_CARRIERS(CA)
    ctx = TX.Ctx(REPO, doc, TX.Options(), builder=TX.RealBuilder(), carriers=carriers)
    seq = tuple(s for s in ST.EDIT_SEQUENCE if s[0] != 'claims')
    # PREFLIGHT.json rides the landing's own commit (cli._arm_late_filers); the call after the
    # close is the fallback for an abort and a no-op on a landed run.
    CLI._arm_late_filers(ctx, None, pf)
    res = TX.run(ctx, seq)
    CLI._file_cheap_preflight(pf, ctx.evidence_dir)
    CLI._write_reports(a, ctx, res)
    return res


def put_tree_back(keep):
    """After a failed landing, return the tree to the inputs commit. The lander restores its carriers
    byte-exact, but some writers leave files beside them (a control report, a week's value bank, an
    abort note) — FW3's first run left four, and a dirty tree makes the re-run refuse. The run began
    on a clean tree, so every change here is the landing's own: copy it to `keep`, then undo it."""
    n = 0
    for line in git('status', '--porcelain', '--untracked-files=all').splitlines():
        if not line.strip():
            continue
        rel = line[3:]
        dst = os.path.join(keep, 'tree', rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.exists(os.path.join(REPO, rel)):
            shutil.copyfile(os.path.join(REPO, rel), dst)
        if line.startswith('??'):
            os.remove(os.path.join(REPO, rel))
        else:
            git('checkout', 'HEAD', '--', rel)
        n += 1
    return n


# ------------------------------------------------------------------------------ the summary
def summarise(week):
    mv = load_movers()
    rep = (mv.get('reports') or {}).get(str(week['feed'])) or {}
    ps = rep.get('players') or []
    played = [p for p in ps if p.get('played')]
    moved = sorted((p for p in ps if p.get('value_change')), key=lambda p: -p['value_change'])
    say('')
    say('%s — %d played, %d did not' % (week['name'].title(), len(played), len(ps) - len(played)))
    say('  biggest rises : ' + ', '.join('%s %+d (%s)' % (p['name'], p['value_change'], p['score'])
                                         for p in moved[:6] if p['value_change'] > 0))
    say('  biggest falls : ' + ', '.join('%s %+d (%s)' % (p['name'], p['value_change'], p['score'])
                                         for p in moved[::-1][:6] if p['value_change'] < 0))


REBUILD_CMD = 'python3 ui/tools/bundle_standalone.py && node ui/tools/standalone_smoke.mjs valueboard.html'
PUSH_CMD = 'git push origin HEAD'
LANDED_NOTE = 'the week is landed and committed; '


def rebuild_app():
    """Rebuild valueboard.html and smoke it. A failure STOPS the command with a non-zero exit
    (Phase 0.5, 2026-10-13 — it used to print and exit 0): the landing is already committed at this
    point, and the last line says exactly what to re-run."""
    p = subprocess.run([sys.executable, 'ui/tools/bundle_standalone.py'], cwd=REPO,
                       capture_output=True, text=True)
    if p.returncode != 0:
        say('  valueboard.html NOT rebuilt:\n' + (p.stdout + p.stderr)[-800:])
        die(LANDED_NOTE + 'the app rebuild failed. Re-run `%s`, then `%s`.' % (REBUILD_CMD, PUSH_CMD))
    s = subprocess.run(['node', 'ui/tools/standalone_smoke.mjs', 'valueboard.html'], cwd=REPO,
                       capture_output=True, text=True)
    last = (s.stdout.strip().splitlines() or [''])[-1]
    if s.returncode != 0:
        say('  valueboard.html rebuilt but the smoke test FAILED:\n' + (s.stdout + s.stderr)[-800:])
        die(LANDED_NOTE + 'the app smoke test failed. Re-run `%s`, then `%s`.'
            % (REBUILD_CMD, PUSH_CMD))
    say('  valueboard.html rebuilt — %s' % last)
    return True


def push_head():
    """Push HEAD. A failure STOPS the command with a non-zero exit (Phase 0.5, 2026-10-13 — it
    used to print and exit 0); the week is committed either way and the last line says so."""
    p = subprocess.run(['git', 'push', 'origin', 'HEAD'], cwd=REPO, capture_output=True, text=True)
    if p.returncode != 0:
        say('  NOT pushed:\n' + (p.stdout + p.stderr)[-600:])
        die(LANDED_NOTE + 'the push failed. Re-run `%s`.' % PUSH_CMD)
    say('  pushed')
    return True


# ------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('scores', help='the week\'s name,score file, e.g. scores/FW3.csv')
    ap.add_argument('--week', help='FW3 / FW4 / GF (default: read from the file name)')
    ap.add_argument('--as', dest='rulings', action='append', default=[],
                    help='a one-off name ruling, "Listed Name=store-key" (repeatable)')
    ap.add_argument('--check', action='store_true',
                    help='resolve and show the edit, write nothing')
    ap.add_argument('--no-push', action='store_true', help='commit but do not push')
    a = ap.parse_args()
    os.chdir(REPO)

    src = os.path.abspath(a.scores)
    if not os.path.isfile(src):
        die('no such file: %s' % a.scores)
    say('WEEKLY INGEST — %s' % (os.path.relpath(src, REPO) if src.startswith(REPO + os.sep) else src))
    check_environment(need_build=not a.check, src=src)
    week = resolve_week(src, a.week)
    is_round = bool(week.get('round'))
    if is_round:
        say('  round         %s of %d (the calendar advances %d -> %d)'
            % (week['name'].title(), SEASON, week['feed'] - 1, week['feed']))
    else:
        say('  week          %s (feed round %d; the calendar holds at 24)' % (week['name'].title(),
                                                                              week['feed']))
    import footywire_parser as FP
    parsed = FP.parse_round_file(src)
    store = json.load(io.open(os.path.join(REPO, STORE_REL), encoding='utf-8'))
    rulings = {}
    for r in a.rulings:
        if '=' not in r:
            die('--as takes "Listed Name=store-key", got %r' % r)
        n, k = r.split('=', 1)
        rulings[n.strip().lower()] = k.strip()
    resolved, problems, via = resolve_names(parsed['rows'], store, rulings)
    say('  names         %d listed, %d resolved (%s)'
        % (parsed['listed'], len(resolved), ', '.join('%d by %s' % (v, k) for k, v in via.items())))
    if problems:
        die('%d name(s) need a decision:\n  %s' % (len(problems), '\n  '.join(problems)))
    unlisted = unlisted_problems(resolved, store)
    if unlisted:
        die('%d score row(s) name a speculative AFFL pick, who cannot have played:\n  %s'
            % (len(unlisted), '\n  '.join(unlisted)))
    edits, eproblems = compute_edits(resolved, store)
    if eproblems:
        die('\n  '.join(eproblems))
    try:
        sides, movers = fixture_clubs(set(resolved), store, week['feed'])
    except ValueError as e:
        die(str(e))
    by_key = {p['key']: p for p in store if p.get('key')}
    counts = collections.Counter(by_key[k].get('afl_club') for k in resolved)
    if is_round:
        fixtures_doc = json.load(io.open(os.path.join(REPO, FIXTURES_REL), encoding='utf-8'))
        declared, fproblem = round_fixture(sides, fixtures_doc, week['feed'])
        if fproblem:
            die(fproblem)
        say('  clubs         ' + ', '.join('%s %d' % (c, counts[c]) for c in sides)
            + '  (%d sides; %s)' % (len(sides), 'every club played — no fixture entry needed'
                                    if declared is None else 'a bye round, declared in ' + FIXTURES_REL))
        note, sproblem = sitter_sheet_problem(set(resolved), store)
        if sproblem:
            die(sproblem)
        say('  sitter sheet  ' + note)
    else:
        say('  clubs         ' + ', '.join('%s %d' % (c, counts[c]) for c in sides)
            + '  (%d sides; written to %s)' % (len(sides), FIXTURES_REL))
    if movers:
        say('  also          %s — store club differs from the side they played for; harmless'
            % ', '.join('%s (%s)' % kc for kc in movers))
    n_career = sum(1 for e in edits if e['field'] == 'games')
    say('  edits         %d on %d players (games +1, average re-worked at 2 decimals)'
        % (len(edits) - n_career, len(resolved)))
    say('  career games  %d row(s) set to the sum of their seasons' % n_career)
    if a.check:
        say('\n--check: nothing written.')
        return 0

    # ---- inputs, committed first so a failed run leaves nothing half-done and a re-run is safe
    label = week['label']
    csv_rel = 'scores/%s.csv' % label
    if os.path.abspath(csv_rel) != src:
        shutil.copyfile(src, os.path.join(REPO, csv_rel))
    resolved_rel = 'scores/resolved/%d_%s.json' % (SEASON, label)
    os.makedirs(os.path.join(REPO, 'scores', 'resolved'), exist_ok=True)
    json.dump({'season': SEASON, 'week': week['name'], 'feed_round': week['feed'],
               'source': csv_rel, 'source_sha256': sha256(os.path.join(REPO, csv_rel)),
               'rulings': rulings,
               'players': [{'key': k, 'listed_as': resolved[k][0], 'score': resolved[k][1]}
                           for k in sorted(resolved)]},
              io.open(os.path.join(REPO, resolved_rel), 'w', encoding='utf-8'), indent=1)
    ev_rel = 'docs/evidence/ingest/%d_%s' % (SEASON, label)
    ev_dir = os.path.join(REPO, ev_rel)
    os.makedirs(ev_dir, exist_ok=True)
    io.open(os.path.join(ev_dir, 'NOTE.md'), 'w', encoding='utf-8').write(
        '# %s — weekly ingest\n\nScores: `%s`. Resolved list: `%s`. Applied by `tools/ingest` under '
        'the owner ruling of 2026-09-24. Checked by `tools/ingest_bounds.py` and the standing gates; '
        'no predicted board and no predicted movers — a week of football is supposed to move them.\n'
        % (week['name'].title(), csv_rel, resolved_rel)
        + ('' if not is_round else
           '\nA home-and-away round (P2-1): the season clock and expected_boot.as_of_round advance '
           '%d -> %d, round %d is recorded in the histories with its weekly movers report, and no '
           'column or lineage entry is written (a round is in round).\n'
           % (week['feed'] - 1, week['feed'], week['feed'])))
    spec = build_spec(week, csv_rel, sha256(os.path.join(REPO, csv_rel)), resolved, edits,
                      resolved_rel, ev_rel, date=first_inputs_date(resolved_rel))
    from tools.landing import spec as SP
    bad = SP.validate(spec)
    if bad:
        die('the generated spec does not validate:\n  ' + '\n  '.join(bad))
    spec_path = os.path.join(ev_dir, 'ACT_SPEC.json')
    json.dump(spec, io.open(spec_path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    # THE FIXTURE IS AN INPUT OF THE WEEK and is committed with the other inputs, BEFORE the landing:
    # round_movers reads it from the repo when the finals report is built, and a week that landed
    # without it (FW3, FW4, GF) left the report builder facing an empty club list.
    # A ROUND WRITES NO FIXTURE: no entry means every club played, and a bye round's entry is the
    # owner's declaration, checked above (round_fixture), never written by this tool.
    if not is_round:
        try:
            moved = write_fixture_clubs(os.path.join(REPO, FIXTURES_REL), week['feed'], sides,
                                        movers, resolved_rel)
        except ValueError as e:
            die(str(e))
        say('  fixture       %s %s' % (FIXTURES_REL, 'written' if moved else
                                       'already carries this week'))
    git('add', csv_rel, resolved_rel, ev_rel, FIXTURES_REL)
    if git('diff', '--cached', '--name-only').strip():
        git('commit', '-q', '-m', '%s scores: the inputs (tools/ingest)' % week['name'].title())
        say('  inputs        committed')
    else:
        say('  inputs        already committed by an earlier run (unchanged)')

    say('\nBUILDING — the store edit, one board build, the UI writers, the gates ...')
    reseed_workspace()
    res = run_landing(spec_path, ev_dir, week)
    # The lander files its record (log, report, preflight) AFTER its own commit. Left untracked, it
    # would make the NEXT week refuse a dirty tree — so it is committed on success, and moved out of
    # the tree on failure (the re-run then starts clean).
    record = [os.path.join(ev_rel, f) for f in RECORD_FILES
              if os.path.exists(os.path.join(REPO, ev_rel, f))]
    if not res.ok:
        keep = os.path.join(tempfile.gettempdir(), 'ingest_failed_%s' % label)
        os.makedirs(keep, exist_ok=True)
        for r in record:
            shutil.move(os.path.join(REPO, r), os.path.join(keep, os.path.basename(r)))
        unproved = (res.abort or {}).get('byte_exact') is False
        if unproved:
            say('  THE ABORT DID NOT RESTORE THE TREE BYTE-EXACT: %d carrier(s) differed from the '
                'restore point (REPORT.json abort.mismatch). The lander kept its work dir (the '
                'restore point is inside): %s'
                % (len((res.abort or {}).get('mismatch') or ()), res.ctx.work_dir))
        leftovers = put_tree_back(keep)
        if leftovers:
            say('  put back %d file(s) the landing wrote outside its carriers (kept in %s)'
                % (leftovers, keep))
        if unproved:
            die('the landing stopped at step %r and its abort COULD NOT PROVE the tree restored. '
                'The tree has been checked out back to the inputs commit here; the lander\'s copy '
                'of every changed file is kept in %s. Compare before running anything else.\n%s'
                % (res.failed_step, keep, str(res.error)[:3000]))
        die('the landing stopped at step %r and put every file back as it was.\n%s\n'
            'Full log: %s/FLIGHT.log. The inputs commit stays; fix the cause and run the same '
            'command again.' % (res.failed_step, str(res.error)[:3000], keep))
    if record:
        git('add', *record)
        if git('diff', '--cached', '--name-only').strip():
            git('commit', '-q', '-m', '%s: the landing record (tools/ingest)' % week['name'].title())
    reseed_workspace()
    summarise(week)
    rebuild_app()
    if not a.no_push:
        push_head()
    say('\nDONE.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
