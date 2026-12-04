"""SEASON ARCHIVE — close a season's movers/history record as a read-only archive and open the next.

Owner word, 2026-12-04, on the 2027 rollover's question "what happens to the 2026 movers and player
histories?": "Archive." The 2026 weekly movers and histories are frozen verbatim as a read-only
2026 archive; the 2027 movers page and player histories start fresh at round 0, and the rollover's
own out-of-round column is their first point.

WHY THIS EXISTS. The movers/history record was single-season by construction: one value/rank/pos-rank
history keyed by round number, one bundle whose `rounds` are round numbers, one movers_R<N>.json per
round. A second season reuses every round number, so carrying the record across the rollover would
make 2027 round 15 collide with 2026 round 15 (round_movers.movers_conflict refuses it), and every law
that reads "the newest report round" would read 2026's Grand Final at 2027 round 0.

WHAT `roll` DOES, in this order, and nothing else:
  1. ARCHIVE (verbatim bytes, never rewritten):
       ui/data/movers.js                          -> ui/data/archive/movers_<S>.js
       engine/rl_after/ingestion/<h>_history.json -> engine/rl_after/ingestion/archive/<h>_history_<S>.json
       engine/rl_after/ingestion/movers/movers_R* -> engine/rl_after/ingestion/archive/movers_<S>/
     and writes engine/rl_after/ingestion/archive/ARCHIVE_<S>.json, the md5 of every archived file.
     The md5 manifest is what makes "nothing rewrites them" a checked fact: test_movers_transition
     re-measures every archived file against it on every landing.
  2. OPEN the next season, in exactly the shape the writers produce for a season with nothing yet:
       the three histories = round_history.empty_history(kind, S+1)  (no rounds, no players, no columns
                             — out_of_round_column.add_column creates `columns` on its first point);
       the bundle          = round_movers.empty_bundle(as_of_round=0) with the derived blocks
                             (points/values/model_changes) rebuilt by round_movers.refresh_derived —
                             i.e. empty — and `season` S+1.

It refuses unless the live record IS season S, the season clock is ALREADY S+1 at round 0 (the flip
commit moves the clock; this only follows it), and no archive for S exists. NO VALUATION: it reads
and writes JSON and moves files; it computes no value and never touches the store or the engine.

  python3 engine/rl_after/ingestion/season_archive.py roll --season 2026     # archive 2026, open 2027
  python3 engine/rl_after/ingestion/season_archive.py check --season 2026    # archived bytes == manifest
"""
import argparse
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import round_history as RH      # noqa: E402
import round_movers as MV       # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
HISTORIES = (('value_history.json', RH.KIND_VALUE),
             ('rank_history.json', RH.KIND_RANK),
             ('pos_rank_history.json', RH.KIND_POS_RANK))


def _md5(path):
    with open(path, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def paths(repo_root, season):
    ing = os.path.join(repo_root, 'engine', 'rl_after', 'ingestion')
    arch = os.path.join(ing, 'archive')
    return {
        'bundle': (os.path.join(repo_root, 'ui', 'data', 'movers.js'),
                   os.path.join(repo_root, 'ui', 'data', 'archive', 'movers_%d.js' % season)),
        'histories': [(os.path.join(ing, f), os.path.join(arch, f.replace('.json', '_%d.json' % season)))
                      for f, _ in HISTORIES],
        'reports': (os.path.join(ing, 'movers'), os.path.join(arch, 'movers_%d' % season)),
        'manifest': os.path.join(arch, 'ARCHIVE_%d.json' % season),
    }


def manifest_path(repo_root, season):
    return paths(repo_root, season)['manifest']


def load_manifest(repo_root, season):
    with open(manifest_path(repo_root, season), encoding='utf-8') as f:
        return json.load(f)


def check(repo_root, season):
    """-> list of problems (empty == every archived file is byte-identical to its recorded md5)."""
    mp = manifest_path(repo_root, season)
    if not os.path.exists(mp):
        return ['no archive manifest for season %d at %s' % (season, os.path.relpath(mp, repo_root))]
    man = load_manifest(repo_root, season)
    probs = []
    for rel, want in sorted(man['files'].items()):
        p = os.path.join(repo_root, rel)
        if not os.path.exists(p):
            probs.append('%s is missing' % rel)
        elif _md5(p) != want:
            probs.append('%s md5 %s != recorded %s (an archive is never rewritten)' % (rel, _md5(p), want))
    return probs


def roll(repo_root, season):
    nxt = season + 1
    P = paths(repo_root, season)
    ss = json.load(open(os.path.join(repo_root, 'data', 'season_state.json'), encoding='utf-8'))
    if int(ss['season_year']) != nxt or int(ss['as_of_round']) != 0:
        raise SystemExit('REFUSED: the season clock is %s round %s, not %d round 0. The flip commit moves '
                         'the clock; the archive follows it.' % (ss['season_year'], ss['as_of_round'], nxt))
    for src, _dst in P['histories']:
        got = json.load(open(src, encoding='utf-8')).get('season')
        if int(got) != season:
            raise SystemExit('REFUSED: %s is season %s, not %d' % (os.path.relpath(src, repo_root), got, season))
    if os.path.exists(P['manifest']):
        raise SystemExit('REFUSED: season %d is already archived (%s)'
                         % (season, os.path.relpath(P['manifest'], repo_root)))

    files = {}

    def keep(src, dst, move):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.exists(dst):
            raise SystemExit('REFUSED: %s already exists' % os.path.relpath(dst, repo_root))
        (shutil.move if move else shutil.copyfile)(src, dst)
        files[os.path.relpath(dst, repo_root)] = _md5(dst)

    # 1. ARCHIVE — the bundle and the histories are copied (their live paths are re-opened below);
    #    the per-round reports are MOVED, because their live directory is keyed by round number alone
    #    and must be empty for the next season's round 1..N.
    src_md5 = {}
    keep(*P['bundle'], move=False)
    src_md5[os.path.relpath(P['bundle'][0], repo_root)] = _md5(P['bundle'][0])
    for src, dst in P['histories']:
        src_md5[os.path.relpath(src, repo_root)] = _md5(src)
        keep(src, dst, move=False)
    rdir, adir = P['reports']
    for f in sorted(os.listdir(rdir)) if os.path.isdir(rdir) else []:
        if f.startswith('movers_R'):
            src_md5[os.path.relpath(os.path.join(rdir, f), repo_root)] = _md5(os.path.join(rdir, f))
            keep(os.path.join(rdir, f), os.path.join(adir, f), move=True)

    man = {
        'kind': 'movers_history_season_archive', 'season': season,
        'owner_word': 'Owner, 2026-12-04, on the 2027 rollover: "Archive." — the %d weekly movers and '
                      'histories are frozen as a read-only %d archive; the %d movers page and player '
                      'histories start fresh at round 0 with the rollover as their first point.'
                      % (season, season, nxt),
        'read_only': True,
        'archived_from': src_md5,
        'files': files,
        '_doc': 'Every file under `files` is a verbatim copy (bundle, histories) or a move (per-round '
                'reports) of the live record as it stood when season %d closed. Nothing rewrites them: '
                'test_movers_transition re-measures each md5 on every landing, and tools/restamp.py fences '
                'them as history.' % season,
    }
    os.makedirs(os.path.dirname(P['manifest']), exist_ok=True)
    with open(P['manifest'], 'w', encoding='utf-8') as f:
        json.dump(man, f, indent=2, sort_keys=True)
        f.write('\n')

    # 2. OPEN the next season — the writers' own empty shapes.
    for (src, _dst), (_f, kind) in zip(P['histories'], HISTORIES):
        RH.save_history(src, RH.empty_history(kind, nxt))
    bundle = MV.empty_bundle(repo_root, as_of_round=0)
    if int(bundle['season']) != nxt:
        raise SystemExit('the opened bundle names season %s, not %d' % (bundle['season'], nxt))
    MV.refresh_derived(bundle, repo_root)
    MV.write_bundle(P['bundle'][0], bundle)
    return man


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('verb', choices=('roll', 'check'))
    ap.add_argument('--season', type=int, required=True, help='the season being CLOSED')
    ap.add_argument('--root', default=REPO)
    a = ap.parse_args(argv)
    if a.verb == 'check':
        probs = check(a.root, a.season)
        for p in probs:
            print('  FAIL  ' + p)
        print('SEASON %d ARCHIVE: %s' % (a.season, 'FAIL' if probs else 'PASS — every archived file '
                                         'matches its recorded md5'))
        return 1 if probs else 0
    man = roll(a.root, a.season)
    print('archived season %d: %d file(s) -> %s' % (a.season, len(man['files']),
                                                    os.path.relpath(manifest_path(a.root, a.season), a.root)))
    print('opened season %d: histories and ui/data/movers.js at round 0, no rounds, no points'
          % (a.season + 1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
