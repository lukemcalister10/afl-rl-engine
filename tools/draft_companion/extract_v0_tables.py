#!/usr/bin/env python3
"""tools/draft_companion/extract_v0_tables.py — the v0 tables the draft companion app reads. READ-ONLY.

Loads the engine once (the same day-0 load ui/tools/gen_v0_sidecar.py uses) and writes
tools/draft_companion/v0_tables.json — THE PICK-VALUE LADDER, in board units (pick 1 = 3000), by position, no age axis
(owner word 2026-12-04: v0 retired for the ladder entry value):

  national[POS]      = [ladder value at pick 1 .. 64]   nd_v0.posv, the object that prices every national draftee
  pool_nd65[POS]     = a national pick past the curve (65+), the ND>64 cell
  rookie[POS]        = the rookie draft, the RD cell
  pathways[CODE][POS] = UNR / IRE / PDN (Next Gen) / PDA (Academy) / SSP (Indigenous rookies) cells
  free_agents        = active board players with AFFL team "Free Agents" (name, club, positions, value)

The page applies the NGA cap (PDN, NGA rookies and Indigenous rookies take no more than pick 64 at their position).

PROOF before writing: every active board entrant with a ladder cell must reproduce his published v0 in
ui/data_aux/v0.js from these tables (blend and cap included), and the engine's day0_v0 must agree; the draft-age rule
shown on the page must equal the engine's _ageR on synthetic draftees. Any mismatch halts and nothing is written.

Run:  PATH=$HOME/rl_venv312/bin:$PATH python3 tools/draft_companion/extract_v0_tables.py
"""
import json, os, sys, hashlib, datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'tools', 'draft_companion', 'v0_tables.json')
DRAFT_YEAR = 2026
POS = ['MID', 'SF', 'KPF', 'SD', 'KPD', 'RUCK']


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def main():
    sys.path.insert(0, os.path.join(ROOT, 'ui', 'tools'))
    import gen_v0_sidecar as G
    MA, ns = G.load_engine()
    last = int(MA.ND_CURVE_LAST)

    # ---- the tables: THE PICK-VALUE LADDER (2026-12-04, owner word: v0 retired for the ladder entry value).
    # Board units, by position, no age axis: national = nd_v0.posv; every pool route = its pool_v0 cell.
    POSV, CELL = ns['_POSV'], MA._PV0_CELLS
    national = {p: [round(float(POSV[p][k]), 1) for k in range(1, last + 1)] for p in POS}
    cell = lambda path: {p: round(float(CELL[path + '|' + p]), 1) for p in POS}
    rookie = cell('RD')
    pathways = {c: cell(c) for c in ('UNR', 'IRE', 'PDN', 'PDA', 'SSP')}
    pool_nd65 = cell('ND>64')

    # ---- proofs against the published v0 sidecar: every active entrant with a ladder cell reproduces his
    # published v0 from these tables (the NGA cap and a drafted blend included)
    sraw = open(os.path.join(ROOT, 'ui', 'data_aux', 'v0.js'), encoding='utf-8').read()
    side = json.loads(sraw[sraw.index('{', sraw.index('__V0__')):sraw.rindex('}') + 1])['byKey']
    board = json.load(open(os.path.join(ROOT, 'data', 'rl_build', 'rl_app_data.json')))
    active = {p['key'] for p in board['active']}
    bad, n_nat, n_pool = [], 0, 0
    for p in MA.data:
        k = p.get('key')
        if k not in active or k not in side or side[k].get('v0') is None:
            continue
        d0 = ns['day0_v0'](p)
        if d0 is None:
            continue                                            # no ladder cell (pickless etc.): not a companion slot
        pub = side[k]['v0']
        bl = ns['_blend_of'](p) or [(MA.gfut(p), 1.0)]
        if p.get('_pool') or MA.is_pool(p):
            path = MA._pool_v0_cell(p).split('|')[0]
            got = sum(w * CELL[path + '|' + g] for g, w in bl)
            if ns['_is_nga'](p):
                got = min(got, POSV[MA.gfut(p)][last])
            n_pool += 1
        else:
            got = sum(w * POSV[g][int(p['pick'])] for g, w in bl); n_nat += 1
        if int(round(got)) != pub or int(round(float(d0))) != pub:
            bad.append((k, pub, round(got, 1), round(float(d0), 1)))
    # the age rule on synthetic draftees of the draft year
    age_bad = []
    for by in range(1990, 2011):
        q = {'player': 'synthetic %d' % by, 'key': 'synthetic-%d' % by, 'year': DRAFT_YEAR, 'type': 'ND',
             'pick': 10, '_by': by, 'future_position': 'MID', 'scoring': [], 'games': 0}
        want = max(DRAFT_YEAR - by, 18)
        try:
            got = int(ns['_ageR'](q))
        except Exception as e:                                  # noqa: BLE001
            got = 'error %s' % e
        if got != want:
            age_bad.append((by, want, got))
    if bad or age_bad:
        print('PROOF FAILED — nothing written.')
        print('  v0 mismatches (key, published, table, day0_v0):', bad[:20], '... total', len(bad))
        print('  age-rule mismatches (birth year, rule, engine):', age_bad)
        sys.exit(1)

    # ---- free agents on the live board (for the live AFFL draft tab)
    bv = open(os.path.join(ROOT, 'ui', 'data', 'board_view_working.js'), encoding='utf-8').read()
    bvo = json.loads(bv[bv.index('{', bv.index('=')):bv.rindex('}') + 1])
    fas = []
    for p in bvo['players']:
        if (p.get('affl_team') or '') == 'Free Agents':
            fas.append({'key': p.get('key'), 'name': p.get('name'), 'afl_club': p.get('afl_club'),
                        'pos': p.get('pos'), 'elig': p.get('elig'), 'v': p.get('v'), 'age': p.get('age')})
    fas.sort(key=lambda r: -(r['v'] or 0))
    store = json.load(open(os.path.join(ROOT, 'engine', 'rl_after', 'rl_model_data.json')))
    affl = sorted({r['affl_team'] for r in store if r.get('affl_team') and r['affl_team'] != 'Free Agents'})
    afl = sorted({r['afl_club'] for r in store if r.get('afl_club') and not r.get('_retired')})

    boot = json.load(open(os.path.join(ROOT, 'data', 'expected_boot.json')))
    doc = {
        'meta': {'generated': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
                 'generator': 'tools/draft_companion/extract_v0_tables.py',
                 'board': boot.get('board'), 'store': boot.get('store'), 'engine_head': boot.get('engine_head'),
                 'draft_year': DRAFT_YEAR, 'curve_last_pick': last, 'units': 'board (pick 1 = 3000)',
                 'basis': 'the pick-value ladder: nd_v0.posv (national 1-64) and pool_v0 cells, by position; no age axis',
                 'age_rule': 'draft age = max(draft year - birth year, 18) (shown on the page; the ladder does not read it)',
                 'proof': {'national_rows_matched': n_nat, 'pool_rows_matched': n_pool, 'age_rule_years': 21}},
        'positions': POS,
        'national': national, 'pool_nd65': pool_nd65, 'rookie': rookie, 'pathways': pathways,
        'affl_clubs': affl, 'afl_clubs': afl, 'free_agents': fas,
    }
    json.dump(doc, open(OUT, 'w'), indent=1)
    print('PROOF OK: %d national + %d pool active players reproduce their published v0; age rule == engine on 21 '
          'birth years.' % (n_nat, n_pool))
    print('wrote', os.path.relpath(OUT, ROOT), '| pick 1 MID = %s, SF = %s | rookie MID %s | ND65+ MID %s | %d free agents'
          % (national['MID'][0], national['SF'][0], rookie['MID'], pool_nd65['MID'], len(fas)))


if __name__ == '__main__':
    main()
