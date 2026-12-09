#!/usr/bin/env python3
"""tools/landing/test_round_act.py — THE ROUND MARKER (P2-1): a home-and-away round through the
store-edit transaction, its three steps measured on a scratch copy of the live tree, no build.

Run:  python3 tools/landing/test_round_act.py      (exit 0 = all pass; ~50 s)

  * spec.validate: a round spec (`round_act`) passes with no column and no lineage entry; a round that
    declares either is refused; the marker on a lever landing is refused; an out-of-round store edit
    with no lineage block is STILL refused (the 2026-12-08 rule, d43a0483, is intact).
  * steps.season_state_rederive on a round: the season clock and expected_boot.as_of_round advance
    N-1 -> N, derived at N from the edited store, and nothing else in expected_boot moves; a round out
    of order is refused; an out-of-round edit that moves the clock is still refused.
  * steps._round_point records numbered point N in the three histories, and it is the newest point.
  * steps._round_report writes movers_R<N>.json/.csv and the bundle entry, compared from the point
    before N, with every listed player played and his score; a second write of a DIFFERENT report is
    refused.
"""
import copy
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'engine', 'rl_after', 'ingestion'))

from tools.landing import spec as SP, steps as ST     # noqa: E402
import ingest as ING                                   # noqa: E402

fails = 0
n = 0


def ok(cond, label):
    global fails, n
    n += 1
    print(('  [PASS] ' if cond else '  [FAIL] ') + label)
    if not cond:
        fails += 1


def md5(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


COPY = ('season_state.py', 'data/season_state.json', 'data/expected_boot.json',
        'data/release_lineage.json', 'data/rl_build/rl_app_data.json',
        'engine/rl_after/rl_model_data.json', 'engine/rl_after/ingestion/value_history.json',
        'engine/rl_after/ingestion/rank_history.json', 'engine/rl_after/ingestion/pos_rank_history.json',
        'engine/rl_after/ingestion/round_history.py', 'engine/rl_after/ingestion/round_movers.py',
        'engine/rl_after/ingestion/out_of_round_column.py', 'engine/rl_after/ingestion/finals_report.py',
        'ui/data/movers.js',
        'ui/data/board_view_working.js', 'ui/data/movers_transition.js', 'scores/fixtures.json')


def scratch():
    d = tempfile.mkdtemp(prefix='round_act_test_')
    for rel in COPY:
        os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True)
        shutil.copyfile(os.path.join(ROOT, rel), os.path.join(d, rel))
    return d


def ctx_for(root, spec, store_before=None, board_before=None):
    logs = []
    return types.SimpleNamespace(
        root=root, spec=spec, log=logs.append, logs=logs, opts=types.SimpleNamespace(dry_run=False),
        facts={'base': {'expected_boot': {'board': board_before}}},
        snapshot=types.SimpleNamespace(identities=lambda: {ST.STORE_REL: store_before}))


def round_spec(edits, resolved_rel, rnd=1):
    week = {'label': 'R%d' % rnd, 'feed': rnd, 'name': 'ROUND %d' % rnd, 'prefix': None, 'round': True}
    s = ING.build_round_spec(week, 'scores/R%d.csv' % rnd, 'ab' * 32, {'k': ('K', 1)}, edits,
                             resolved_rel, 'docs/evidence/ingest/%d_R%d' % (ING.SEASON, rnd),
                             date=None)
    s['round_act']['number'] = rnd
    return s


def synthetic_round(store, k=40):
    """The first k active, listed players get a score: {key: (name, score)}."""
    act = [p for p in store if p.get('key') and not p.get('_retired') and p.get('type') != 'SPEC'
           and any(s.get('year') == ING.SEASON for s in p.get('scoring') or [])]
    # the most-capped first, so the durable population's median moves and so does exposure_pace
    act.sort(key=lambda p: (-sum(int(s.get('games') or 0) for s in p.get('scoring') or []
                                 if s.get('year') == ING.SEASON - 1), p['key']))
    return {p['key']: (p['player'], 60 + i % 50) for i, p in enumerate(act[:k])}


def main():
    print('ROUND ACT TESTS\n  ' + '-' * 70)
    # ---- 1. the validator -------------------------------------------------------------------------
    edits = [{'key': 'a', 'field': 'scoring[%d].games' % ING.SEASON, 'old': 0, 'new': 1}]
    s = round_spec(edits, 'scores/resolved/%d_R1.json' % ING.SEASON)
    s['prereg']['board_before'] = '0' * 32
    ok(SP.validate(s) == [], 'a round spec validates with column null and lineage null: %s'
       % SP.validate(s))
    bad = copy.deepcopy(s)
    bad['column'] = {'id': 'r1', 'label': 'x', 'after_round': 0}
    ok(any('ROUND declares a column' in b for b in SP.validate(bad)), 'a round with a column is refused')
    bad = copy.deepcopy(s)
    bad['lineage'] = {'doc': 'x', 'owner_ruling_id': ['x'], 'owner_ruling': 'x', 'authority': 'x'}
    ok(any('ROUND declares a lineage entry' in b for b in SP.validate(bad)),
       'a round with a lineage entry is refused')
    bad = copy.deepcopy(s)
    bad['identities']['moves'] = ['store', 'board']
    ok(any("'as_of_round'" in b for b in SP.validate(bad)), 'a round that does not move as_of_round is refused')
    bad = copy.deepcopy(s)
    bad['round_act']['number'] = 25
    ok(any('home-and-away round' in b for b in SP.validate(bad)), 'round_act 25 (a finals week) is refused')
    bad = copy.deepcopy(s)
    bad['act_kind'] = 'lever-landing'
    bad.pop('edit')
    ok(any('carries `round_act`' in b for b in SP.validate(bad)), 'the marker on a lever landing is refused')
    bad = copy.deepcopy(s)
    bad.pop('round_act')
    ok(any('declares no lineage entry' in b for b in SP.validate(bad)) and
       any('declares no column' in b for b in SP.validate(bad)),
       'WITHOUT the marker the same spec is refused for no lineage and no column (d43a0483 intact)')
    ok(ST.round_act_number(s) == 1 and ST.round_act_number(bad) is None,
       'steps.round_act_number reads the marker, and None without it')

    # ---- 1b. the contract stamps the progress the engine PRICES at (the in-season model) -----------
    import release_contract as RCT
    import importlib.util
    _sr_spec = importlib.util.spec_from_file_location(
        '_season_read_t', os.path.join(ROOT, 'engine', 'rl_after', 'season_read.py'))
    SR = importlib.util.module_from_spec(_sr_spec)
    _sr_spec.loader.exec_module(SR)
    t = tempfile.mkdtemp(prefix='round_act_sr_')
    old_repo = os.environ.get('RL_REPO')
    try:
        os.makedirs(os.path.join(t, 'data'))
        agree = []
        for cal in (0.0, 0.04, 0.5, 0.96, 1.0):
            json.dump({'calendar_progress': cal, 'exposure_pace': 0.0},
                      open(os.path.join(t, 'data', 'season_state.json'), 'w'))
            os.environ['RL_REPO'] = t
            agree.append(RCT.priced_season_prog(cal) == SR.value('calendar_progress'))
        ok(all(agree), 'release_contract.priced_season_prog == season_read.value at 0, 0.04, 0.5, 0.96, 1.0')
        ok(RCT.priced_season_prog(0.04) == 1.0 and RCT.priced_season_prog(0.0) == 0.0,
           'mid-season the contract stamps 1.0 (the board\'s SEASON_PROG), at round 0 the calendar')
    finally:
        if old_repo is None:
            os.environ.pop('RL_REPO', None)
        else:
            os.environ['RL_REPO'] = old_repo
        shutil.rmtree(t, ignore_errors=True)

    # ---- 2. the season clock advance -------------------------------------------------------------
    root = scratch()
    try:
        store_p = os.path.join(root, ST.STORE_REL)
        store = json.load(io.open(store_p, encoding='utf-8'))
        resolved = synthetic_round(store, k=200)
        edits, probs = ING.compute_edits(resolved, store)
        ok(not probs, 'synthetic round edits computed (%d edits on %d players)' % (len(edits), len(resolved)))
        # THE ROUND IS THE TREE'S NEXT ONE, whatever round the live tree stands at (0 before the
        # season, 1 after the practice R1, ...), so this suite holds on any in-season tree.
        N = int(json.load(open(os.path.join(root, 'data/season_state.json')))['as_of_round']) + 1
        res_rel = 'scores/resolved/%d_R%d.json' % (ING.SEASON, N)
        os.makedirs(os.path.join(root, 'scores', 'resolved'), exist_ok=True)
        json.dump({'season': ING.SEASON, 'week': 'ROUND %d' % N, 'feed_round': N,
                   'players': [{'key': k, 'listed_as': v[0], 'score': v[1]} for k, v in sorted(resolved.items())]},
                  io.open(os.path.join(root, res_rel), 'w', encoding='utf-8'), indent=1)
        spec = round_spec(edits, res_rel, rnd=N)
        store_before, boot_raw = md5(store_p), open(os.path.join(root, 'data/expected_boot.json')).read()
        ss_before = json.load(open(os.path.join(root, 'data/season_state.json')))
        text = open(store_p, encoding='utf-8').read()
        new_text, _applied = ST.apply_store_edits(text, edits)
        open(store_p, 'w', encoding='utf-8').write(new_text)
        store_after = md5(store_p)

        # out of order first: round N+1 on a round N-1 tree
        c2 = ctx_for(root, round_spec(edits, res_rel, rnd=N + 1))
        try:
            ST.season_state_rederive(c2, store_after)
            ok(False, 'round N+1 on a round N-1 tree is refused')
        except ST.StepError as e:
            ok('OUT OF ORDER' in str(e), 'round %d on a round-%d tree is refused: %s' % (N + 1, N - 1, str(e)[:60]))
        # an out-of-round act whose edit moves the clock is still refused
        c0 = ctx_for(root, dict(spec, round_act=None))
        try:
            ST.season_state_rederive(c0, store_after)
            ok(False, 'an out-of-round edit that moves the clock is still refused')
        except ST.StepError as e:
            ok('DERIVED VALUES MOVE' in str(e), 'an out-of-round edit that moves the clock is still refused: %s' % str(e)[:60])
        ok(open(os.path.join(root, 'data/expected_boot.json')).read() == boot_raw,
           '...and neither refusal wrote expected_boot')

        c = ctx_for(root, spec, store_before, json.loads(boot_raw)['board'])
        out = ST.season_state_rederive(c, store_after)
        ss = json.load(open(os.path.join(root, 'data/season_state.json')))
        boot = json.load(open(os.path.join(root, 'data/expected_boot.json')))
        ok(ss['as_of_round'] == N and boot['as_of_round'] == N,
           'season clock and expected_boot advance %d -> %d' % (N - 1, N))
        ok(ss['calendar_progress'] == round(N / 24.0 + 1e-9, 2),
           'calendar_progress is derived at round %d: %s' % (N, ss['calendar_progress']))
        ok(ss['source_store_md5'] == store_after, 'the clock names the edited store')
        ok({k for k in ss if ss[k] != ss_before.get(k)} <= set(ST.ROUND_CLOCK_FIELDS),
           'only the round-clock fields moved in season_state (exposure_pace with them): %s'
           % sorted(k for k in ss if ss[k] != ss_before.get(k)))
        bb = json.loads(boot_raw)
        ok(sorted(k for k in set(bb) | set(boot) if bb.get(k) != boot.get(k)) == ['as_of_round'],
           'expected_boot: as_of_round and nothing else moved')
        ok(open(os.path.join(root, 'data/expected_boot.json')).read() ==
           boot_raw.replace('"as_of_round": %d,' % (N - 1), '"as_of_round": %d,' % N),
           '...edited textually, every other byte unchanged')
        ok(out.get('as_of_round') == [N - 1, N], 'the step reports the advance')
        try:
            ST.season_state_rederive(ctx_for(root, spec), store_after)
            ok(False, 'the same round twice is refused')
        except ST.StepError as e:
            ok('OUT OF ORDER' in str(e), 'the same round a second time is refused (the clock is at %d)' % N)

        # ---- 3. the round point and the report ---------------------------------------------------
        # the board stands in for the built one; pins would have re-pinned expected_boot to it
        boot['store'] = store_after
        json.dump(boot, open(os.path.join(root, 'data/expected_boot.json'), 'w'), indent=1)
        rp = ST._round_point(c, N)
        ooc = ST._load(c, 'out_of_round_column', 'engine/rl_after/ingestion/out_of_round_column.py')
        vh = json.load(open(os.path.join(root, 'engine/rl_after/ingestion/value_history.json')))
        pts = ooc.selectable_points(vh)
        ok(pts[-1]['id'] == str(N) and rp['previous_point'] == pts[-2]['id'],
           'round %d is recorded and is the newest point, after %s' % (N, rp['previous_point']))
        ok(all(json.load(open(os.path.join(root, 'engine/rl_after/ingestion/%s_history.json' % h)))['rounds'][-1] == N
               for h in ('value', 'rank', 'pos_rank')), 'all three histories record round %d' % N)
        try:
            ST._round_point(c, N)
            ok(False, 'recording the round twice is refused')
        except ST.StepError:
            ok(True, 'recording the round twice is refused')

        rr = ST._round_report(c)
        rep = json.load(open(os.path.join(root, 'engine/rl_after/ingestion/movers/movers_R%d.json' % N)))
        ok(os.path.exists(os.path.join(root, 'engine/rl_after/ingestion/movers/movers_R%d.csv' % N)),
           'movers_R%d.json and movers_R%d.csv written' % (N, N))
        ok(rr['played'] == len(resolved) and rep['views']['played_count'] == len(resolved),
           'every listed player is played (%d)' % rr['played'])
        sc = {p['key']: p['score'] for p in rep['players'] if p['played']}
        ok(sc == {k: v[1] for k, v in resolved.items()}, 'each played player carries his score')
        ok(rep['previous_round'] == rp['previous_point'] and rep['submitted_round'] == N,
           'compared from the point before round %d (%s)' % (N, rep['previous_round']))
        ok(rep['source_store_md5_before'] == store_before and rep['source_store_md5_after'] == store_after,
           'the report names both store legs (the bridge a later lineage entry reads)')
        ok(rep['release_identity']['as_of_round'] == N, 'its release identity is round %d' % N)
        t = open(os.path.join(root, 'ui/data/movers.js')).read()
        b = json.loads(t[t.index('{'):t.rindex('}') + 1])
        ok(b['rounds'][-1] == N and str(N) in b['reports'] and
           (N > 1 or b['baseline']['board'] == rep['board_md5_before']),
           'the bundle carries round %d (a first report anchors the baseline to its pre-round board)' % N)
        ok(b['points'][-1]['id'] == str(N), 'the bundle\'s newest point is round %d' % N)
        # the same act again is an idempotent replace; a DIFFERENT recorded report is a conflict
        ST._round_report(c)
        ok(True, 'the same round report again is an idempotent replace')
        jp = os.path.join(root, 'engine/rl_after/ingestion/movers/movers_R%d.json' % N)
        other = json.load(open(jp))
        other['txn_id'] = 'txn_some_other_landing'
        json.dump(other, open(jp, 'w'))
        try:
            ST._round_report(c)
            ok(False, 'a different report for the same round is refused')
        except ST.StepError as e:
            ok('conflicts' in str(e) or 'refused' in str(e), 'a different report for the same round is refused')
    finally:
        shutil.rmtree(root, ignore_errors=True)

    print('  ' + '-' * 70)
    print('ROUND ACT TESTS: %s' % ('ALL %d PASS' % n if not fails else '%d FAIL / %d' % (fails, n)))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
