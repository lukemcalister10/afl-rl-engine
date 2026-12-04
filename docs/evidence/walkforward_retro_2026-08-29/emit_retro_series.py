#!/usr/bin/env python3
"""EMIT THE RETROSPECTIVE SERIES into ui/data/movers.js.

Reads the banked values_rN.json (one per round, priced by retro_walkforward.py through the real
rl_export path under the LIVE engine) and appends, for each round R in 14..26 (25, 26 = FINALS WEEKS 1 and 2, named not numbered):

  * a POINT  {id: 'retro-rN', label: 'R<N> · current model', kind: 'retro', after_round: N}
  * a byPoint entry {v, rank, pos_rank} on every player the round priced

rank / pos_rank are computed HERE the same way the bundle's own points carry them (value desc over
the priced population; pos_rank within posCode), so the from/to comparator, the sorts and the views
all work on a retro point exactly as they do on a stored one — no new code path in the app.

WHAT THIS IS NOT: the stored as-they-were points are untouched. A retro point is the CURRENT model's
answer for that round's football; a stored point is what the board actually said that week. Mixing
one of each in a comparison is a cross-world read, and the app labels it (movers.js RETRO_BANNER).

Idempotent: re-running replaces any existing retro points/entries rather than duplicating them.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BUNDLE = os.path.join(REPO, 'ui', 'data', 'movers.js')
ROUNDS = list(range(14, 30))   # 25..29 = FINALS WEEKS 1-4 and the GRAND FINAL; unbanked weeks are skipped
# THE SEASON THIS SERIES RE-PRICES (2026-12-04, the 2027 rollover; owner word "Archive."). Every bank
# truncates the 2026 season row, so the series belongs to the 2026 record. Once 2026 closed, that record
# is frozen at ui/data/archive/movers_2026.js (series included) and the live bundle holds 2027; emitting
# 2026 re-pricings into it would put another season's rounds on the 2027 movers page. Refused below;
# tools/landing/steps.py reads this constant and does not run the writer for another season's bundle.
SEASON = 2026
FINALS_NAMES = {25: 'Finals Week 1', 26: 'Finals Week 2', 27: 'Finals Week 3',
                28: 'Finals Week 4', 29: 'Grand Final'}   # round_movers.FINALS_WEEK_NAMES


def load_bundle():
    src = open(BUNDLE).read()
    i = src.index('{', src.index('__MATCHDAY_MOVERS__'))
    depth = 0
    for j, ch in enumerate(src[i:], i):
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                end = j + 1
                break
    return src[:i], json.loads(src[i:end]), src[end:]


def main():
    # A GAP IS A HALT; A SHORT TAIL IS NOT. The rule was "emit only on the complete set", which is
    # right about the middle of the series and wrong about its end: the window is extended to name a
    # finals week BEFORE that week can be banked, because the week's values come from the board the
    # landing produces. A missing round 20 would render as if football went unplayed and still halts.
    # A missing newest round just means the retrospective is one week short, which control_check
    # says out loud.
    have = [R for R in ROUNDS if os.path.exists(os.path.join(HERE, 'values_r%d.json' % R))]
    if not have:
        raise SystemExit('HALT: no round is banked — there is no series to emit.')
    gaps = [R for R in ROUNDS if R < have[-1] and R not in have]
    if gaps:
        raise SystemExit('HALT: values_r%s not banked inside the series — a gap would render as if '
                         'those rounds were never played.' % gaps)
    if have[-1] != ROUNDS[-1]:
        print('NOTE: emitting r%d..r%d; r%s not yet banked (the window names a week the board has '
              'not been re-priced for).' % (have[0], have[-1],
                                            ','.join(str(R) for R in ROUNDS if R > have[-1])))
    ROUNDS_EMIT = have
    banked = {R: json.load(open(os.path.join(HERE, 'values_r%d.json' % R))) for R in ROUNDS_EMIT}

    head, mv, tail = load_bundle()
    if mv.get('season') is not None and int(mv['season']) != SEASON:
        raise SystemExit('HALT: ui/data/movers.js is the %s season; this series re-prices %d rounds and '
                         'is archived with that season (ui/data/archive/movers_%d.js). Nothing written.'
                         % (mv['season'], SEASON, SEASON))
    vals = mv['values']

    # idempotence: strip any prior retro emission first
    mv['points'] = [p for p in mv['points'] if p.get('kind') != 'retro']
    for rec in vals.values():
        for k in [k for k in rec['byPoint'] if str(k).startswith('retro-r')]:
            del rec['byPoint'][k]

    covered = 0
    for R in ROUNDS_EMIT:
        pid = 'retro-r%d' % R
        vmap = banked[R]['values']
        # rank over the priced population, value desc; ties break on key for determinism
        order = sorted(vmap.items(), key=lambda kv: (-kv[1], kv[0]))
        rank = {k: i + 1 for i, (k, _) in enumerate(order)}
        # positional rank within posCode, read off the bundle's own player records
        bypos = {}
        for k, v in order:
            rec = vals.get(k)
            if not rec:
                continue
            bypos.setdefault(rec.get('posCode') or '—', []).append(k)
        pos_rank = {}
        for _pc, keys in bypos.items():
            for i, k in enumerate(keys):
                pos_rank[k] = i + 1
        n = 0
        for k, v in vmap.items():
            rec = vals.get(k)
            if not rec:
                continue                      # priced but not on the current board view
            rec['byPoint'][pid] = {'v': int(v), 'rank': rank[k], 'pos_rank': pos_rank.get(k)}
            n += 1
        covered = max(covered, n)
        mv['points'].append({
            # A FINALS WEEK IS NAMED, NOT NUMBERED. ui/app/movers.js prefers a retro point's own
            # label, and "R25 · current model" would be a round that does not exist on any fixture.
            'id': pid, 'label': (('%s · current model' % FINALS_NAMES[R]) if R in FINALS_NAMES
                                 else 'R%d · current model' % R), 'kind': 'retro',
            'after_round': R, 'board': banked[R]['board_md5'],
        })
        print('%-10s %4d players  board %s' % (pid, n, banked[R]['board_md5'][:8]))

    mv['_retro_doc'] = ('Walk-forward retrospective (owner ask 2026-08-29, extended to the finals 2026-09-02): '
                        'each round R14-R24 and FINALS WEEKS 1-2 re-priced under the LIVE engine from the current corrected store with the '
                        '2026 season truncated to as-at-R (scores from the weekly reports of '
                        'record) and the season clock set as-of R. The kind:"round" points remain '
                        'the boards as they actually stood. A comparison mixing a retro point with '
                        'a stored point is a cross-world read and the app says so.')
    open(BUNDLE, 'w').write(head + json.dumps(mv, separators=(',', ':')) + tail)
    print('emitted %d retro points covering up to %d players -> %s'
          % (len(ROUNDS_EMIT), covered, os.path.relpath(BUNDLE, REPO)))


if __name__ == '__main__':
    main()
