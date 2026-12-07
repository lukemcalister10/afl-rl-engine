#!/usr/bin/env python3
"""tools/record_season_values.py — THE FROZEN RECORD OF CLOSED SEASONS (owner word 2026-12-07).

    "Revalued this time, but going forward frozen is fine."

A player's value for a season that has ended is recorded ONCE and never re-valued. Until this file existed the
export re-valued every past season on every build (ev(p, Y) with the current model and the current season's data),
so a player's "2024" figure on the card, and the -1/-2 lenses, drifted as the live season went on (measured on a
synthetic round 12: 461 players' <=2024 values moved, Daicos 2024 10,428 -> 10,270).

THE RECORD: data/season_values.json — {"seasons": {"<year>": {"<player key>": value, ...}, ...}, "stamp": {...}}.
rl_export reads it: every closed season a player has in the record is taken from it (the card's year-by-year table
and the -1/-2 lenses); only a season the record lacks is computed (a returning retiree, say).

WHEN IT IS WRITTEN:
  * `--init` (once, 2026-12-07): every season <= the season before the live one, from the landed board's own
    figures (vYears, which carries the -1/-2 lens values for the last two seasons) — "revalued this time".
  * `--close <year>` (at each rollover, BEFORE the live season moves on): the just-finished season's values are
    added from the landed board's present value `v` (the end-of-season figure). Existing seasons are never touched;
    a season already recorded is refused.
  * `--start` (at each rollover, AFTER the round-0 board lands): every player's START-OF-SEASON value, the round-0
    board's `v`, under "start" -> "<live season>". The in-season model blends each player's projected season-end
    value with it (owner approved 2026-12-07). Refused unless the season clock is at round 0 (calendar 0).
Both read the landed board (data/rl_build/rl_app_data.json) and write only data/season_values.json.
"""
import argparse
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARD = os.path.join(ROOT, 'data', 'rl_build', 'rl_app_data.json')
RECORD = os.path.join(ROOT, 'data', 'season_values.json')


def _md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def _write(rec):
    rec['seasons'] = {y: dict(sorted(rec['seasons'][y].items())) for y in sorted(rec['seasons'])}
    if 'start' in rec:
        rec['start'] = {y: dict(sorted(rec['start'][y].items())) for y in sorted(rec['start'])}
    tmp = RECORD + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(rec, f, indent=1, sort_keys=True)
        f.write('\n')
    os.replace(tmp, RECORD)


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--init', action='store_true')
    g.add_argument('--close', type=int, metavar='YEAR')
    g.add_argument('--start', action='store_true')
    a = ap.parse_args(argv)
    board = json.load(open(BOARD, encoding='utf-8'))
    live = int(board['BASE_YEAR'])
    active = board['active']
    if a.init:
        if os.path.exists(RECORD):
            sys.exit('the record already exists; --init writes it once (use --close at a rollover)')
        seasons = {}
        for p in active:
            for y, v in (p.get('vYears') or {}).items():
                if int(y) < live and v is not None:
                    seasons.setdefault(str(int(y)), {})[p['key']] = v
        rec = {'seasons': seasons,
               'stamp': {'written_by': 'tools/record_season_values.py --init',
                         'owner_word': 'Revalued this time, but going forward frozen is fine. (2026-12-07)',
                         'from_board': _md5(BOARD), 'live_season': live,
                         'note': 'each closed season is recorded once and never re-valued; rl_export reads it'}}
    elif a.start:
        st = json.load(open(os.path.join(ROOT, 'data', 'season_state.json'), encoding='utf-8'))
        if float(st['calendar_progress']) != 0.0 or int(st['season_year']) != live:
            sys.exit('--start records the ROUND-0 board: the season clock reads %s calendar %s and the board is valued '
                     'for %d' % (st['season_year'], st['calendar_progress'], live))
        rec = json.load(open(RECORD, encoding='utf-8'))
        if str(live) in (rec.get('start') or {}):
            sys.exit('the %d start values are already recorded; a recorded start is never rewritten' % live)
        rec.setdefault('start', {})[str(live)] = {p['key']: p['v'] for p in active if p.get('v') is not None}
        rec['stamp'].setdefault('started', []).append({'season': live, 'from_board': _md5(BOARD)})
    else:
        rec = json.load(open(RECORD, encoding='utf-8'))
        y = str(a.close)
        if y in rec['seasons']:
            sys.exit('season %s is already recorded; a recorded season is never re-valued' % y)
        if a.close != live:
            sys.exit('--close %d: the landed board is valued for %d; close the season the board is on, before '
                     'the rollover moves it' % (a.close, live))
        rec['seasons'][y] = {p['key']: p['v'] for p in active if p.get('v') is not None}
        rec['stamp'].setdefault('closed', []).append({'season': a.close, 'from_board': _md5(BOARD)})
    _write(rec)
    n = sum(len(v) for v in rec['seasons'].values())
    print('wrote %s — %d seasons, %d player-season values' % (os.path.relpath(RECORD, ROOT), len(rec['seasons']), n))


if __name__ == '__main__':
    main()
