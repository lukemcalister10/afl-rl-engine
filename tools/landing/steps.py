"""tools/landing/steps.py — THE TEN STEPS, IN THE DAY'S PROVEN ORDER.

RETIRED 2026-10-14 (owner word: "doesn't seem like it adds any value other than wasting time"): THE
BALANCED SIBLING. Every landing used to carry a `sibling` step between `contract` and `ui` that
rebuilt a SECOND full board through engine/rl_after/ingestion/sibling_repin.py and reconciled its
fixtures — 548 s, 575 s and 1,839 s per landing on 2026-10-13, for a value nothing but its own
parity checks read. The step is gone from all three sequences. `balanced_board_md5` is now a
HISTORICAL field: it stays in every carrier at its last reconciled value and no landing step moves
it or asserts it against a fresh build. (A round advance's staged_apply c3 still carries the
in-transaction sibling; that is the round transaction's own business, not this library's.)

RETIRED 2026-10-14 (owner word: "retire the LTI register"): THE LTI REGISTER. `register` — the md5 of
LTI_REGISTER.md — was a PIN_MEASURERS identity. The file is deleted (the owner's annotation sheet has
been the only injury truth since ORDER 42), so `register` is now a HISTORICAL field exactly like
`balanced_board_md5`: it stays in every carrier at its last value, the lineage step carries it from
expected_boot on both sides, the UI stamp copies it verbatim, and no step measures or moves it.

Every step here is a CONSOLIDATION of a script that already ran and already landed a board on
2026-08-20. The provenance of each is named in its own docstring, and the rule throughout is the one
the per-act scripts stated for themselves:

    EVERY VALUE IS COMPUTED HERE, IN THIS PROCESS, FROM THE TREE — NEVER TYPED IN FROM THE BRIEF.

The only values that arrive from outside are PREDICTIONS (the prereg's board), CITATIONS (the owner
word, the lineage authority) and POLICY (which identities this act is allowed to move). Those are
the three things a tree cannot measure about itself, and they are exactly what the act spec carries.

WHAT THE STEPS SHARE WITH THE ROUND LANDER (2b). `preflight`, `contract`, `ui`, `state`,
`gates`, `claims` and `commit` are act-kind agnostic: 2b registers the same functions in its own sequence and
adds `scores`, `catchup` and `advance_repin` beside them. `build_proofs`, `pins` and `lineage` read
`spec['act_kind']` where the two kinds genuinely differ (a round advance moves the store and the
round; a lever landing must not). That is why they are parameterised rather than duplicated.

AND WITH THE EDIT VERB (`land edit`, directive 2026-08-24). `EDIT_SEQUENCE` is composed FROM
`LEVER_SEQUENCE` with exactly one step inserted — `store_edit`, after `preflight` and before
`build_proofs` — so ten of its eleven steps are the same function objects the lever lander runs.
Where a shared step must know the third kind it is parameterised on `act_kind` in the two places it
genuinely differs (`build_proofs`'s optional prediction and mover assertions, `claims`'s
unmoved-carrier set), and the existing two branches keep their existing behaviour untouched.
"""

import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time


class StepError(RuntimeError):
    """A step could not prove its own postcondition. The driver aborts on it. Always fail-closed."""


# --------------------------------------------------------------------------------------- helpers
def md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _p(ctx, *a):
    return os.path.join(ctx.root, *a)


def _load(ctx, name, rel):
    """Import a module BY PATH FROM THE TREE BEING LANDED, under a root-unique module name.

    The unique name matters: the self-test drives sandboxes and the live tree from processes that
    may share an interpreter, and a cached `config_manifest` from the wrong root is a silent
    cross-tree read — the exact class of defect the mirror-parity check exists to catch.
    """
    key = '%s__%s' % (name, hashlib.md5(ctx.root.encode()).hexdigest()[:8])
    if key in sys.modules:
        return sys.modules[key]
    path = _p(ctx, rel)
    if not os.path.isfile(path):
        raise StepError('the tree at %s has no %s' % (ctx.root, rel))
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    for extra in (ctx.root, _p(ctx, 'engine', 'rl_after'), _p(ctx, 'engine', 'rl_after', 'ingestion')):
        if extra not in sys.path:
            sys.path.insert(0, extra)
    spec.loader.exec_module(mod)
    return mod


#: Identities the PINS step may write into data/expected_boot.json, each measured from the tree.
PIN_MEASURERS = {
    'board':       lambda ctx: md5(_p(ctx, 'data', 'rl_build', 'rl_app_data.json')),
    'store':       lambda ctx: md5(_p(ctx, 'engine', 'rl_after', 'rl_model_data.json')),
    'engine_head': lambda ctx: md5(_p(ctx, 'engine', 'rl_after', '_merged_recover.py')),
    'rl_model':    lambda ctx: md5(_p(ctx, 'engine', 'rl_after', 'rl_model.py')),
    'v0surf':      lambda ctx: md5(_p(ctx, 'data', 'v0surf.pkl')),
    'config':      lambda ctx: _load(ctx, 'config_manifest', 'config_manifest.py')
                                   .manifest_hash(ctx.root),
    'fv':          lambda ctx: (lambda m: m.fv_identity(m.checkout_fv_dir(ctx.root)))(
                                   _load(ctx, 'fv_provenance', 'fv_provenance.py')),
}

#: Identities that ARE tracked but belong to another writer of record. Declaring one in
#: `identities.moves` is legal; the pins step refuses to write it and says who does.
DELEGATED_PINS = {
    'balanced_board_md5': 'HISTORICAL since 2026-10-14 — the balanced sibling is retired; no landing '
                          'step writes it (only a round advance\'s staged_apply c3 still does, in-txn)',
    'register': 'HISTORICAL since 2026-10-14 — the LTI register is retired (owner word) and '
                'LTI_REGISTER.md is deleted; the pin is frozen at its last value and nothing writes it',
    'as_of_round': 'the round lander (2b); a lever landing HOLDS the round',
    'season_state': 'the round lander (2b)',
    'rl_model_data': 'the round lander (2b) — the store is written by a score application',
}

# P4 CROSS-ASSERT (speed act 2026-08-26): spec.py refuses `moves` declarations for identities with
# no writer of record IN THIS TRANSACTION (spec.NO_WRITER_IDENTITIES) — the attempt-4 silent-no-op
# class. That table is only honest while it equals what THIS file actually filters out, so the
# relationship is asserted here, at import, rather than each side carrying this month's list.
from . import spec as _SPEC_TABLES
from .spec import HOME_AND_AWAY_ROUNDS, FINALS_FEED_CEILING
assert set(_SPEC_TABLES.NO_WRITER_IDENTITIES) == \
       set(_SPEC_TABLES.TRACKED_IDENTITIES) - set(PIN_MEASURERS) - set(DELEGATED_PINS), \
    ('spec.NO_WRITER_IDENTITIES has drifted from steps.PIN_MEASURERS/DELEGATED_PINS — update the '
     'spec table in the SAME commit that adds or removes a pin writer')
assert set(_SPEC_TABLES.FLIP_SCOPED_IDENTITIES) <= set(PIN_MEASURERS), \
    'spec.FLIP_SCOPED_IDENTITIES names an identity the pins step cannot even measure'

#: The standing landing gate set. Each is run and its verdict read off the exit code — never taken
#: on trust, never parsed for a hopeful word.
#:
#: `@EVIDENCE@` in an argv is replaced at run time by a per-gate directory INSIDE this landing's
#: evidence dir. A gate that can write its own per-check raw output is pointed at it, so a gate
#: failure is diagnosable from the landing's evidence alone (F-5). The first A-raw attempt ran the
#: acceptance runner with `evidence: (none)` and the r14 failure arrived as a 110-character truncated
#: reason string with the actual suite output nowhere on disk. One flag, one whole class of blind
#: abort removed.
DEFAULT_GATES = (
    {'name': 'release_manifest_check', 'argv': ['python3', 'release_manifest_check.py'],
     'must_contain': 'PASS'},
    {'name': 'release_contract_check', 'argv': ['python3', 'release_contract.py', 'check'],
     'must_contain': 'PASS'},
    {'name': 'acceptance_runner',
     'argv': ['python3', '-m', 'acceptance.runner',
              '--profile', 'in-transaction', '--evidence', '@EVIDENCE@'],
     'must_contain': 'GREEN'},
    {'name': 'movers_transition', 'argv': ['python3', 'engine/rl_after/ingestion/test_movers_transition.py']},
    # THE FINALS-REPORT WRITER'S OWN SUITE. Writer 4c writes the week's report during the landing;
    # this rebuilds the FW1 report that shipped and asserts it comes back identical, so the writer
    # is checked against real history on every act rather than only when a finals week happens.
    {'name': 'finals_report', 'argv': ['python3', 'engine/rl_after/ingestion/test_finals_report.py']},
    # the board's structural invariants (CI's per-push lane) — run here too, so a landing and CI agree
    {'name': 'board_invariants', 'argv': ['python3', 'session_2026-07-21/final_integration/tools/invariant_proof.py'],
     'must_contain': 'PASS  (adoption lane'},   # the exit code carries pass/fail (npass == n); the check count moved 28 -> 26 at 63ee76ae
    {'name': 'movers_ui', 'argv': ['node', 'ui/tests/movers.test.js']},
    # THE UI SUITE, ADDED 2026-09-01. movers.test.js was the ONLY ui/tests file in the gate set, so
    # every other surface's suite ran on nobody's schedule. Measured cost of that: the point-count
    # sentinel in ui_222_items.test.mjs was missed by TWO CONSECUTIVE ACTS (finals week 1, then the
    # bust exclusion), each time discovered by a hand-run afterwards; and the v0 sidecar's own
    # identity check — which names its remedy in the failure text — went red on a landed board with
    # nothing to report it. Both are seconds of node. The gate set is where they belong.
    {'name': 'ui_222_items', 'argv': ['node', 'ui/tests/ui_222_items.test.mjs']},
    {'name': 'ui_defects_2026_08_21', 'argv': ['node', 'ui/tests/ui_defects_2026-08-21.test.js']},
    {'name': 'universe', 'argv': ['node', 'ui/tests/universe.test.js']},
    {'name': 'draftday', 'argv': ['node', 'ui/tests/draftday.test.js']},
    {'name': 'pickvalue', 'argv': ['node', 'ui/tests/pickvalue.test.js']},
    {'name': 'release_seam', 'argv': ['node', 'ui/tests/release_seam.test.js']},
    {'name': 'adoption_gate', 'argv': ['node', 'ui/tests/adoption_gate.test.js']},
    {'name': 'club_totals_parity', 'argv': ['node', 'ui/tests/club_totals_parity.test.js']},
    {'name': 'counting_rule', 'argv': ['node', 'ui/tests/counting_rule.test.js']},
    {'name': 'ownership_sidecar', 'argv': ['node', 'ui/tests/ownership_sidecar.test.js']},
    {'name': 'ownership_single_source', 'argv': ['node', 'ui/tests/ownership_single_source.test.js']},
    {'name': 'responsive_layout', 'argv': ['node', 'ui/tests/responsive_layout.test.mjs']},
    {'name': 'extract_seam', 'argv': ['python3', 'ui/tests/extract_seam.test.py']},
    {'name': 'club_curve_provenance', 'argv': ['python3', 'ui/tests/club_curve_provenance.test.py']},
)


#: CI'S PER-PUSH CHECKS THAT DEFAULT_GATES DID NOT CARRY (owner word 2026-12-08). The in-season act
#: landed green on 21 gates and went red on push: CI's final-integration job ran a season-reader
#: test the lander never ran. These eight cost about 26 s together (measured 2026-12-08). Every
#: real landing runs them on top of whatever list its spec names, and preflight's `ci_parity` check
#: refuses a launch if CI's job names a script that no landing gate runs, so the lists cannot drift.
CI_GATES = (
    {'name': 'season_progress', 'argv': ['python3', 'session_2026-07-21/final_integration/tests/season_progress_test.py']},
    {'name': 'season_state_fenced', 'argv': ['python3', 'session_2026-07-21/final_integration/tests/season_state_fenced_test.py']},
    {'name': 'club_valuation_current', 'argv': ['python3', 'ui/tests/test_club_valuation_current.py']},
    {'name': 'ownership_store_apply', 'argv': ['python3', 'ui/tests/ownership_store_apply.test.py']},
    {'name': 'season_anchor', 'argv': ['python3', 'session_2026-07-21/final_integration/tests/season_anchor_check.py']},
    {'name': 'bundle_equality', 'argv': ['python3', 'tools/probe_bundle_equality.py']},
    {'name': 'weekly_updater', 'argv': ['python3', 'engine/rl_after/ingestion/test_weekly_updater.py']},
    {'name': 'catchup_preflight', 'argv': ['python3', 'engine/rl_after/ingestion/test_catchup_preflight.py']},
)

#: The CI workflow whose per-push scripts every landing must also run.
CI_WORKFLOW_REL = os.path.join('.github', 'workflows', 'final-integration.yml')


def landing_gates(spec, selftest=False):
    """The gates a landing runs: the spec's list (or DEFAULT_GATES), and on a real landing also
    DEFAULT_GATES and CI_GATES, de-duplicated by name. A spec's list ADDS gates; it can no longer
    drop a standing one (the 2027 rollover's list left out board_invariants and CI went red).
    The self-test's practice landings keep their cheap fixture list."""
    out = list(spec.get('gates') or DEFAULT_GATES)
    if not selftest:
        names = {g['name'] for g in out}
        for g in DEFAULT_GATES + CI_GATES:
            if g['name'] not in names:
                out.append(g)
                names.add(g['name'])
    return out


def ci_scripts_not_gated(root, gates=None):
    """-> the scripts CI's final-integration job runs with python3/node that no landing gate runs."""
    import re
    gates = landing_gates({}) if gates is None else gates
    gated = {tok for g in gates for tok in g['argv']}
    pat = re.compile(r'^\s*(?:-\s*)?(?:run:\s*)?(?:python3(?:\.\d+)?|node)\s+(\S+\.(?:py|js|mjs))\b')
    missing = []
    with open(os.path.join(root, CI_WORKFLOW_REL), encoding='utf-8') as f:
        for line in f:
            m = pat.match(line)
            if m and m.group(1) not in gated:
                missing.append(m.group(1))
    return missing


def is_no_op(spec):
    """A declared rehearsal: the act predicts the board it already has and moves no identity."""
    pre = spec.get('prereg') or {}
    return (not (spec.get('identities') or {}).get('moves')
            and pre.get('board_before') and pre.get('board_before') == pre.get('board_after'))


# ============================================================================== STEP 0 — PREFLIGHT
def preflight(ctx):
    """Clean tree, the build lock, and the RESTORE POINT — in that order, and the order is the point.

    The restore point must be a CLEAN tree or it restores somebody else's half-finished work. So the
    cleanliness assertion runs FIRST, the lock second (nothing may write between the assertion and
    the capture), and the snapshot last. A failure here therefore precedes the restore point, and
    the driver says so rather than claiming an abort it did not perform.
    """
    ctx.fault_point('preflight')
    rc, out = ctx.run(['git', 'status', '--porcelain'])
    if rc != 0:
        raise StepError('git status failed in %s: %s' % (ctx.root, out))
    declared_dirt = ctx.declared_dirt() if hasattr(ctx, 'declared_dirt') else ()
    if declared_dirt:
        # WHAT THE LANDER COMMITS IS WHAT THE LANDER EXPECTS UNCOMMITTED. The owner's inputs of
        # record — the score file and the identity-override record — are placed by the SEAT and
        # committed by `catchup_preflight`; a declared sheet re-cut and its prereg-lite are written
        # by the SEAT and committed by `sheet`. Every one is enumerated and printed here; nothing is
        # waved through. (R24 rehearsal §3.1 — the input-commit pincer.)
        ctx.log('DECLARED DIRT (%d path(s), and ONLY these): owner inputs this act is contracted to '
                'COMMIT ITSELF, and which are therefore expected uncommitted at step 0:'
                % len(declared_dirt))
        for p in declared_dirt:
            ctx.log('    %-58s (committed by the `%s` step)'
                    % (p, 'catchup_preflight'
                       if p in ((((ctx.spec.get('round') or {}).get('scores') or {}).get('path'),
                                 CATCHUP_OVERRIDES_REL)) else 'sheet'))
    dirty = [ln for ln in out.splitlines() if ln.strip() and not ctx.is_ignorable_dirt(ln)]
    if dirty:
        raise StepError('THE TREE IS NOT CLEAN. A landing transaction starts from a committed tree, '
                        'or its abort restores a state nobody chose:\n    ' + '\n    '.join(dirty))
    rc, head = ctx.run(['git', 'rev-parse', 'HEAD'])
    if rc != 0:
        raise StepError('cannot read HEAD in %s' % ctx.root)
    base_commit = head.strip()

    # THE RL_-PREFIXED ENVIRONMENT, PRINTED. Every one of these is inherited by every probe and gate
    # child this landing spawns, and `config_manifest.enforce()` treats an unknown one as a divergent
    # model override — which does not always halt loudly; it can instead make an unrelated probe fail
    # a DIFFERENT way, which is how this package's own `RL_LANDING_SNAPSHOT_DIR` red a landing at the
    # ruled-red ledger. It is printed rather than halted on, because RL_REPO and RL_VENV are
    # legitimately present; a seat reading an unexplained gate red should see this line first.
    rl_env = sorted(k for k in os.environ if k.startswith('RL_') or k.startswith('PAR_'))
    ctx.log('RL_/PAR_ environment  %s' % (', '.join(rl_env) or '(none)'))

    ctx.acquire_lock()

    snap = ctx.capture_restore_point()
    boot = json.load(open(_p(ctx, 'data', 'expected_boot.json'), encoding='utf-8'))
    ctx.facts['base'] = {
        'commit': base_commit,
        'expected_boot': {k: boot.get(k) for k in sorted(boot) if not k.startswith('_')},
        'carriers': snap.identities(),
    }
    ctx.log('base commit        %s' % base_commit)
    ctx.log('board pin (before) %s' % boot.get('board'))
    ctx.log('store pin (before) %s' % boot.get('store'))
    ctx.log('restore point      %d carrier(s) captured, %d present on disk'
            % (len(snap.entries), len(snap.present())))
    return {'base_commit': base_commit, 'carriers_captured': len(snap.entries),
            'lock': ctx.lock_tag, 'board_before': boot.get('board')}


# ================================================== EDIT STEP — THE SURGICAL STORE EDIT (2026-08-24)
#: The ONE SOURCE. Named once, here, and read by the edit step, its fault injector and the dry run.
STORE_REL = 'engine/rl_after/rl_model_data.json'

#: The season clock. A store edit moves its PROVENANCE stamp and nothing else — see `season_state`.
SEASON_STATE_REL = 'data/season_state.json'


def store_row_spans(text, keys=None):
    """-> {key: (start, end, row)}: the EXACT character span of each named store row, and its parse.

    THE SPAN IS DECODED, NOT SCANNED FOR. An earlier draft walked backwards from `"key": "x"` to the
    nearest unbalanced `{`, which is a brace-counter that a `{` inside any string value silently
    defeats. `json.JSONDecoder.raw_decode` is the parser of record for this file's own format: it is
    handed the offset of each top-level element in turn and RETURNS the offset where that element
    ends, so the span is the decoder's answer rather than this module's guess.

    IT ALSO PROVES UNIQUENESS. Every top-level row is decoded, so "the store carries exactly one row
    with this key" is a counted fact and a duplicate key is a halt — the edit must never be applied to
    "the first" of two rows.
    """
    dec = json.JSONDecoder()
    want = set(keys) if keys is not None else None
    n = len(text)
    i = text.find('[')
    if i < 0:
        raise StepError('the store is not a JSON array of rows; refusing to edit it')
    i += 1
    found, counts = {}, {}
    while i < n:
        while i < n and text[i] in ' \t\r\n,':
            i += 1
        if i >= n or text[i] == ']':
            break
        row, end = dec.raw_decode(text, i)
        if isinstance(row, dict) and 'key' in row:
            k = row['key']
            counts[k] = counts.get(k, 0) + 1
            if want is None or k in want:
                found[k] = (i, end, row)
        i = end
    dupes = sorted(k for k, c in counts.items() if c > 1 and (want is None or k in want))
    if dupes:
        raise StepError('the store carries MORE THAN ONE row for %s. An edit names a row; it does not '
                        'name "the first one".' % dupes)
    return found


def _depth_at(text, pos):
    """Brace/bracket depth of `text` at offset `pos`, ignoring anything inside JSON strings. A row's
    span opens with its own `{`, so a top-level field of the row sits at depth 1 and a season
    row's field at depth 3 (row -> scoring list -> season object)."""
    depth, in_str, esc = 0, False, False
    for ch in text[:pos]:
        if in_str:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch in '{[':
            depth += 1
        elif ch in '}]':
            depth -= 1
    return depth


def _scalar_json(v):
    """The two encodings a scalar can wear on disk, ascii-escaped and not. Containers are refused.

    BOTH ESCAPINGS ARE TRIED for the same measured reason `_replace_json_scalar` gives: `json.dumps`
    escapes non-ASCII by default and the file on disk may carry the literal character, so a single
    convention matches zero times against half the estate's own data. CONTAINERS ARE REFUSED rather
    than serialised hopefully: a list or object's on-disk spacing is not this function's to assume,
    and a near-match that replaced the wrong bytes is the one outcome a surgical edit may not have.
    """
    if isinstance(v, (dict, list)):
        raise StepError('a store edit may only assert and write a SCALAR value (string, number, '
                        'boolean, null). %r is a container, whose on-disk serialization this step '
                        'cannot match byte-exact — declare the scalar field instead.' % (v,))
    a = json.dumps(v, ensure_ascii=False)
    b = json.dumps(v, ensure_ascii=True)
    return (a,) if a == b else (a, b)


#: A season-row field path: `scoring[2017].games`. The store's scoring rows are a LIST of season
#: objects, and a list is exactly what `_scalar_json` refuses to serialise hopefully — correctly, its
#: on-disk spacing is not this step's to assume. So a season correction addresses the SCALAR inside a
#: named season instead of rewriting the container around it, and every assertion the flat path makes
#: is made again one level down.
_SEASON_FIELD = re.compile(r'^scoring\[(\d{4})\]\.([A-Za-z_][A-Za-z0-9_]*)$')


def _season_spans(span_text, year):
    """EVERY (start, end, parsed) season object for `year` inside one row's text.

    Walks the `scoring` list brace-by-brace rather than regexing for the year, because `"year": 2017`
    can appear inside any season object and the one that MATTERS is the object it opens, not the
    first place those bytes occur. Returns offsets relative to `span_text`.

    ALL matches are returned, not the first, because the caller must REFUSE a row that carries the
    same season twice rather than quietly editing whichever came first — the same law the flat path
    applies to a non-unique text hit. A duplicated year is a broken row; picking one is a guess.
    """
    out = []
    m = re.search(r'"scoring"\s*:\s*\[', span_text)
    if not m:
        return out
    i = m.end()
    depth = 0
    obj_start = None
    while i < len(span_text):
        ch = span_text[i]
        if ch == '{':
            if depth == 0:
                obj_start = i
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0 and obj_start is not None:
                chunk = span_text[obj_start:i + 1]
                try:
                    parsed = json.loads(chunk)
                except ValueError:
                    parsed = None
                if isinstance(parsed, dict) and parsed.get('year') == year:
                    out.append((obj_start, i + 1, parsed))
                obj_start = None
        elif ch == ']' and depth == 0:
            return out
        i += 1
    return out


#: THE ONE SHAPE AN ADDED FIELD MAY HAVE: a flat JSON key. A season path (`scoring[2017].x`) does
#: not match, and that is the point — `add` is a top-level verb and never reaches inside a container.
_ADD_FIELD = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')


def _row_fields(span):
    """-> ([{key, kstart, kend, vstart, vend}, ...], close): the EXACT offsets of every top-level field
    of one row's text, in document order, and the offset of the row's closing brace.

    DECODED, NOT SCANNED FOR, for the same reason `store_row_spans` is: `JSONDecoder.raw_decode` is
    handed the offset of each key and each value in turn and RETURNS where it ends, so a `{` or a `,`
    inside a string value cannot shift a field by a byte. These offsets are what the `add` verb
    inserts between — the bytes between a value's end and the next key's quote are the row's own
    separator, copied, never assumed.
    """
    dec = json.JSONDecoder()
    n = len(span)
    i = span.index('{') + 1
    out = []
    while True:
        while i < n and span[i] in ' \t\r\n':
            i += 1
        if i >= n:
            raise StepError('a row span ends without its closing brace')
        if span[i] == '}':
            return out, i
        if span[i] == ',':
            i += 1
            continue
        k, kend = dec.raw_decode(span, i)
        j = kend
        while span[j] in ' \t\r\n':
            j += 1
        if span[j] != ':':
            raise StepError('a row field is not followed by a colon at char %d of its span' % j)
        j += 1
        while span[j] in ' \t\r\n':
            j += 1
        _v, vend = dec.raw_decode(span, j)
        out.append({'key': k, 'kstart': i, 'kend': kend, 'vstart': j, 'vend': vend})
        i = vend


def _add_anchor(text, field):
    """WHERE an added field sits in a row that lacks it — MEASURED off the rows that already carry it.

    THE STORE'S ROWS ARE NOT KEY-SORTED (measured 2026-10-14: 2,650 rows in 26 distinct key orders,
    none of them sorted — the order is the writer's insertion order), so there is no rule to compute
    a position from. There is only the file's own precedent: every row that carries the field has it
    somewhere, and if they ALL have it after the same key, that key is the anchor and the new field
    goes immediately after it. The 13 `_last_listed` rows all read `_pickless, _last_listed,
    future_position`, so `_last_listed` is added after `_pickless`.

    DISAGREEMENT IS A REFUSAL, NOT A VOTE: exemplar rows that place the field after different keys
    describe no single order, and choosing the majority's would be a guess dressed as a measurement.
    NO EXEMPLAR AT ALL means the file has no order for this field yet; the field is then appended as
    the row's LAST field, which is the one position that asserts nothing about an order the file
    does not have, and is what the store's own writer (`row[field] = v; json.dumps`) would produce.
    """
    # THE ORDER THE EXEMPLARS AGREE ON, with optional keys allowed between (2026-11-06). The first
    # rule took the single key immediately before the field and refused when exemplars differed —
    # which refused `_force_active` (46 rows read `_pickless, _force_active`, 17 read `_pickless,
    # _bd, _force_active`: the same order, with the optional `_bd` present or not). The measurement
    # is now the full precedence: BEFORE = keys that precede the field in every exemplar that carries
    # them, AFTER = keys that follow it in every exemplar that carries them. A key that is before in
    # one exemplar and after in another is a TRUE conflict and still refuses. In the target row the
    # field goes immediately after its last BEFORE key, which must sit before its first AFTER key.
    orders = [list(row) for _k, (_s, _e, row) in store_row_spans(text).items() if field in row]
    if not orders:
        return {'kind': 'last', 'after': None, 'exemplars': 0}
    before, after, conflict = _precedence(orders, field)
    exemplars = len(orders)
    # A key on BOTH sides is a conflict only for a target row that CARRIES it (measured 2026-11-06:
    # `_bd` sits before `_force_active` in 17 rows and after it in 46 — the file has no one order
    # for that pair, but a row without `_bd` cannot break it). The conflict set rides to the
    # insertion, which refuses when the target carries any of it.
    return {'kind': 'ordered', 'before': sorted(before - conflict), 'after_keys': sorted(after - conflict),
            'conflict': sorted(conflict), 'after': None, 'exemplars': exemplars, 'orders': orders}


def _precedence(orders, field):
    """(before, after, conflict) key sets over exemplar key orders that each carry `field`."""
    before, after, conflict = set(), set(), set()
    for ks in orders:
        at = ks.index(field)
        for j, kk in enumerate(ks):
            if j < at:
                if kk in after: conflict.add(kk)
                before.add(kk)
            elif j > at:
                if kk in before: conflict.add(kk)
                after.add(kk)
    return before, after, conflict


def _neighbour_anchor(orders, field, names):
    """THE EXEMPLAR NEIGHBOURHOOD THE TARGET ROW ALREADY HAS (2026-11-06, the end-of-2026 exits).

    The store carries more than one writer order: retired rows read `..., _pickless, _last_listed,
    future_position`, while active rows write `_pickless` much later, so the 107 exits took
    `_last_listed` between `_draft_club` and `afl_club`. Pooled, the two families disagree on
    `_pickless` and the precedence rule refuses every later add. The finer measurement: each exemplar
    shows the field between an immediate PREVIOUS and NEXT key. A target row that carries such a pair
    ADJACENT to each other has exactly that neighbourhood, and the field goes between them. -> the
    previous key when exactly one distinct pair qualifies; None otherwise (the caller refuses).
    """
    # The row's START and END count as neighbours, so an exemplar with the field first or last is a
    # neighbourhood like any other (and a disagreement with it is still a refusal).
    seq = ['<start>'] + list(names) + ['<end>']
    pos = {n: j for j, n in enumerate(seq)}
    hits = set()
    for ks in orders:
        at = ks.index(field)
        prv = ks[at - 1] if at > 0 else '<start>'
        nxt = ks[at + 1] if at < len(ks) - 1 else '<end>'
        if prv in pos and nxt in pos and pos[nxt] == pos[prv] + 1:
            hits.add((prv, nxt))
    if len(hits) != 1:
        return None
    prv = next(iter(hits))[0]
    return None if prv == '<start>' else prv


def _apply_add(cur, i, e, start, end, row, anchor):
    """THE ADD VERB on one row: insert `"<field>": <value>` where the file's own order puts it.

    -> (new_text, applied_record). Refuses, in order: a field that is not a flat JSON key; a value
    that is not a scalar; a row that ALREADY CARRIES the field (an add never overwrites — the value
    the row carries is named in the refusal, because the spec's premise is false and that is a fact
    about the store the seat has to see); a row that lacks the anchor key the exemplars put the field
    after. Then it inserts, with the row's OWN separator and colon bytes copied from the field it is
    inserted beside, and proves the row re-parses as the original dict plus the one key, in the
    expected key order.
    """
    key, field, value = e['key'], e['field'], e['add']
    if not isinstance(field, str) or not _ADD_FIELD.match(field):
        raise StepError('edit %d: `add` takes a FLAT field name (%r is not one). A season path '
                        '(`scoring[Y].x`) adds inside a container, whose on-disk shape this lane '
                        'does not assume; a field the row has gets `old`/`new`, not `add`.'
                        % (i, field))
    enc = _scalar_json(value)
    # THE FILE'S OWN ESCAPING: this store is written ascii-escaped (`\u` sequences, no raw non-ASCII
    # byte), so an added string takes the escaped form when the file is pure ASCII, the literal form
    # when the file already carries literal characters. An int takes the only form it has.
    value_text = enc[0] if len(enc) == 1 else (enc[1] if cur.isascii() else enc[0])
    if field in row:
        raise StepError(
            'THE FIELD AN `add` WOULD CREATE IS ALREADY ON THE ROW.\n'
            '    row    : %s\n    field  : %s\n    carries: %s\n    add    : %s\n'
            'An add never overwrites. This is an ABORT, not a repair: if the value the row carries is '
            'wrong, declare it with `old`/`new`; if it is right, the add was not needed.'
            % (key, field, json.dumps(row[field]), json.dumps(value)))
    span = cur[start:end]
    fields, _close = _row_fields(span)
    names = [f['key'] for f in fields]
    if names != list(row):
        raise StepError('edit %d: row %r decodes to keys %s but its text carries %s; refusing to add '
                        'into a row whose fields are not each present exactly once'
                        % (i, key, list(row), names))
    if anchor['kind'] == 'ordered':
        # the last key of THIS row that every exemplar puts before the field; every key the
        # exemplars put after it must then sit later in this row, or the order cannot be kept.
        bset, aset = set(anchor['before']), set(anchor['after_keys'])
        bad = [n for n in names if n in set(anchor.get('conflict') or ())]
        nb = _neighbour_anchor(anchor['orders'], field, names) if (bad and anchor.get('orders')) else None
        if nb is not None:
            # the pooled exemplars disagree on a key this row carries, but exactly one exemplar
            # neighbourhood is already present, adjacent, in this row: the field goes between that pair.
            bset, aset, bad = {nb}, set(names[names.index(nb) + 1:]), []
        if bad:
            raise StepError('edit %d: the rows that already carry %r do not agree on where it sits '
                            'relative to %s (before it in some rows, after it in others), and row %r '
                            'carries %s — no position keeps the file\'s order; the add is refused rather '
                            'than guessed.' % (i, field, anchor['conflict'], key, bad))
        a_idx = [j for j, n in enumerate(names) if n in aset]
        first_after = min(a_idx) if a_idx else len(names)
        # the last BEFORE key that still precedes every AFTER key in THIS row. A BEFORE key the
        # courier appended at the row's end (its own placement, after `future_position`) is not a
        # usable anchor, because the exemplars put the field before `future_position`.
        b_idx = [j for j, n in enumerate(names) if n in bset and j < first_after]
        if not b_idx:
            raise StepError('edit %d: the rows that carry %r put it after one of %s and before one of '
                            '%s; row %r carries no key that satisfies both — there is no position in '
                            'this row that keeps the file\'s order.'
                            % (i, field, anchor['before'], anchor['after_keys'], key))
        idx = max(b_idx)
        anchor = dict(anchor, after=names[idx])
    elif anchor['kind'] == 'first':
        idx = -1
    else:
        idx = len(fields) - 1
    # THE ROW'S OWN BYTES BETWEEN FIELDS, copied from where the insertion is made.
    ref = fields[idx] if idx >= 0 else fields[0]
    colon = span[ref['kend']:ref['vstart']]
    if idx >= 0 and idx + 1 < len(fields):
        sep = span[fields[idx]['vend']:fields[idx + 1]['kstart']]
    elif len(fields) > 1:
        sep = span[fields[0]['vend']:fields[1]['kstart']]
    else:
        sep = ', '
    if sep.strip() != ',' or colon.strip() != ':':
        raise StepError('edit %d: row %r separates its fields with %r / %r, which this lane does not '
                        'recognise as JSON spacing; refusing to copy it' % (i, key, sep, colon))
    pair = '"%s"%s%s' % (field, colon, value_text)
    if idx >= 0:
        at, ins = fields[idx]['vend'], sep + pair
    else:
        at, ins = fields[0]['kstart'], pair + sep
    nxt = cur[:start] + span[:at] + ins + span[at:] + cur[end:]

    after = store_row_spans(nxt, [key])[key][2]
    if json.dumps(after, sort_keys=True) != json.dumps(dict(row, **{field: value}), sort_keys=True):
        raise StepError('edit %d: the row changed in some way other than the one added field' % i)
    want = names[:idx + 1] + [field] + names[idx + 1:]
    if list(after) != want:
        raise StepError('edit %d: the row\'s keys read %s after the add; expected %s'
                        % (i, list(after), want))
    where = ('after %r' % anchor['after'] if anchor['kind'] == 'ordered'
             else 'as the FIRST field' if anchor['kind'] == 'first' else 'as the LAST field')
    return nxt, {'key': key, 'field': field, 'old': None, 'new': value, 'kind': 'add',
                 'anchor': where, 'exemplars': anchor['exemplars'],
                 'row_span': [start, end], 'at': start + at,
                 'chars_before': len(cur), 'chars_after': len(nxt),
                 'old_text': '', 'new_text': ins}


# ============================================ THE SEASON ADD AND THE ROW ADD (2026-11-06)
#: THE ONE SHAPE A SEASON ADD NAMES: the season, and nothing inside it. `scoring[2026]` adds a whole
#: season object to a row that has none for that year; `scoring[2026].games` is the CHANGE verb's
#: path and is refused here, as the season path is refused by the flat add.
_SEASON_ADD_FIELD = re.compile(r'^scoring\[(\d{4})\]$')


def _season_shape(text):
    """THE FILE'S OWN SEASON SERIALISATION, measured off every season object the store carries.

    -> {'keys': [...], 'sep': ', ', 'objects': n}. A season object is a CONTAINER, and the lane's
    standing law is that a container's on-disk spacing is not its to assume. So it is not assumed:
    every season object in the file is decoded at its own offset, its raw bytes are asserted equal to
    `json.dumps` of its parse (the serializer-identity proof the ownership courier makes of the whole
    file, made here per object), its KEY ORDER is recorded, and the bytes between consecutive
    objects are recorded. Disagreement on any of the three is a refusal, not a vote: a file whose
    season objects do not share one shape has no shape for this verb to copy. Measured 2026-11-06:
    11,484 objects, one key order (`year, avg, games, pos`), one separator (`, `).
    """
    dec = json.JSONDecoder()
    orders, seps, n = {}, {}, 0
    for k, (s, e, row) in store_row_spans(text).items():
        span = text[s:e]
        fields, _close = _row_fields(span)
        sc = [f for f in fields if f['key'] == 'scoring']
        if not sc or not isinstance(row.get('scoring'), list):
            continue
        i = sc[0]['vstart'] + 1                          # just past the list's `[`
        prev_end = None
        while True:
            while span[i] in ' \t\r\n':
                i += 1
            if span[i] == ']':
                break
            if span[i] == ',':
                i += 1
                continue
            obj, end = dec.raw_decode(span, i)
            if not isinstance(obj, dict):
                raise StepError('row %r carries a non-object inside its scoring list; refusing to '
                                'measure a season shape from it' % k)
            if json.dumps(obj) != span[i:end]:
                raise StepError('row %r season %s is not written as json.dumps writes it (%r); the '
                                'file has no single season serialisation to copy'
                                % (k, obj.get('year'), span[i:end][:60]))
            orders.setdefault(tuple(obj), k)
            if prev_end is not None:
                seps.setdefault(span[prev_end:i], k)
            prev_end = end
            n += 1
            i = end
    if n == 0:
        raise StepError('the store carries no season object at all, so there is no season shape to '
                        'copy; a season add is refused')
    if len(orders) > 1:
        raise StepError('the store\'s season objects do not share one key order — %s. No single shape '
                        'to copy means no shape to write; the season add is refused rather than '
                        'guessed.' % '; '.join('%s (e.g. %s)' % (list(o), k) for o, k in orders.items()))
    if len(seps) > 1:
        raise StepError('the store separates its season objects in more than one way — %s; refusing '
                        'to copy either' % ', '.join(repr(s) for s in seps))
    sep = next(iter(seps)) if seps else ', '
    if sep.strip() != ',':
        raise StepError('the store separates its season objects with %r, which this lane does not '
                        'recognise as JSON spacing' % sep)
    return {'keys': list(next(iter(orders))), 'sep': sep, 'objects': n}


def _apply_add_season(cur, i, e, start, end, row, shape):
    """THE SEASON ADD on one row: insert a whole season object where the row's year order puts it.

    -> (new_text, applied_record). Refuses, in order: a value that is not an object with EXACTLY the
    key set the file's season objects carry (measured, `_season_shape`); a `year` that is not the Y
    in the field path; a row with no `scoring` list; a row that ALREADY CARRIES that season (an add
    never overwrites — the season it carries is named); a scoring list whose years are not in
    ascending order (the file's own order is ascending on every row, measured; a row that breaks it
    has no position to insert at). Then it inserts in YEAR ORDER — not blindly at the end — with the
    file's own separator and the file's own key order, and proves the row re-parses as the original
    dict with exactly that one season inserted.
    """
    key, field, value = e['key'], e['field'], e['add']
    yr = int(_SEASON_ADD_FIELD.match(field).group(1))
    if not isinstance(value, dict):
        raise StepError('edit %d: a season add (`%s`) takes an OBJECT — the season to insert — not %r'
                        % (i, field, value))
    want_keys = shape['keys']
    if set(value) != set(want_keys):
        raise StepError('edit %d: the season to add carries keys %s; the store\'s season objects carry '
                        'exactly %s (measured on %d objects). Extra or missing keys are refused.'
                        % (i, sorted(value), want_keys, shape['objects']))
    for k, v in value.items():
        if isinstance(v, (dict, list)):
            raise StepError('edit %d: season field %r is a container (%r); a season carries scalars'
                            % (i, k, v))
    if value['year'] != yr or isinstance(value['year'], bool):
        raise StepError('edit %d: the field path names %d and the season object says year %r; the '
                        'two must agree' % (i, yr, value['year']))
    if not isinstance(row.get('scoring'), list):
        raise StepError('edit %d: row %r has no `scoring` list to add a season to' % (i, key))
    span = cur[start:end]
    fields, _close = _row_fields(span)
    sc = [f for f in fields if f['key'] == 'scoring']
    if len(sc) != 1:
        raise StepError('edit %d: row %r carries `scoring` %d time(s) in its text' % (i, key, len(sc)))
    sc = sc[0]
    dec = json.JSONDecoder()
    elems = []                                           # [(start, end, parsed)] relative to span
    j = sc['vstart'] + 1
    while True:
        while span[j] in ' \t\r\n':
            j += 1
        if span[j] == ']':
            list_close = j
            break
        if span[j] == ',':
            j += 1
            continue
        obj, oend = dec.raw_decode(span, j)
        elems.append((j, oend, obj))
        j = oend
    years = [o.get('year') for _s, _e, o in elems]
    if yr in years:
        have = [o for _s, _e, o in elems if o.get('year') == yr]
        raise StepError(
            'THE SEASON AN `add` WOULD CREATE IS ALREADY ON THE ROW.\n'
            '    row    : %s\n    season : %d\n    carries: %s\n    add    : %s\n'
            'An add never overwrites. This is an ABORT, not a repair: if the season the row carries '
            'is wrong, declare its fields with `old`/`new` (`scoring[%d].games`); if it is right, the '
            'add was not needed.' % (key, yr, json.dumps(have[0]), json.dumps(value), yr))
    if years != sorted(years):
        raise StepError('edit %d: row %r carries its seasons out of year order (%s); the file\'s own '
                        'order is ascending and this row has no position that keeps it'
                        % (i, key, years))
    idx = sum(1 for y in years if y < yr)                # insert before the first later year
    obj_text = json.dumps({k: value[k] for k in want_keys})
    sep = shape['sep']
    if not elems:
        if span[sc['vstart']:list_close + 1].strip() != '[]':
            raise StepError('edit %d: row %r has an empty scoring list written as %r; refusing to '
                            'insert into it' % (i, key, span[sc['vstart']:list_close + 1]))
        at, ins, where = sc['vstart'] + 1, obj_text, 'into an EMPTY scoring list'
    elif idx == 0:
        at, ins, where = elems[0][0], obj_text + sep, 'as the FIRST season (before %d)' % years[0]
    else:
        at, ins = elems[idx - 1][1], sep + obj_text
        where = 'after season %d' % years[idx - 1] + (
            ' (before %d)' % years[idx] if idx < len(years) else ', as the LAST season')
    nxt = cur[:start] + span[:at] + ins + span[at:] + cur[end:]

    after = store_row_spans(nxt, [key])[key][2]
    expect = dict(row)
    expect['scoring'] = list(row['scoring'][:idx]) + [value] + list(row['scoring'][idx:])
    if json.dumps(after, sort_keys=True) != json.dumps(expect, sort_keys=True):
        raise StepError('edit %d: the row changed in some way other than the one added season' % i)
    if list(after['scoring'][idx]) != want_keys:
        raise StepError('edit %d: the added season\'s keys read %s; expected %s'
                        % (i, list(after['scoring'][idx]), want_keys))
    return nxt, {'key': key, 'field': field, 'old': None, 'new': value, 'kind': 'add_season',
                 'anchor': where, 'exemplars': shape['objects'],
                 'row_span': [start, end], 'at': start + at,
                 'chars_before': len(cur), 'chars_after': len(nxt),
                 'old_text': '', 'new_text': ins}


def _row_shape(text):
    """THE FILE'S OWN ROW SHAPE, measured off every row: the keys EVERY row carries (`required`), the
    keys ANY row carries (`allowed`), the pairwise precedence of every two keys, the bytes between
    consecutive rows, and the proof that each row's bytes are `json.dumps` of its parse.

    WHY PAIRWISE AND NOT ONE SORTED LIST: the rows are NOT key-sorted and do not share one order
    (29 distinct orders on 2026-11-06), but they very nearly share one PRECEDENCE — every pair of
    keys that ever co-occurs is unanimous on its order except five, all five involving `_bd`. So the
    order a new row takes is the order the MAJORITY of rows use for each pair of its keys, and a
    pair no row has ever carried together, or a pair the rows split evenly on, is a refusal: there
    is no majority to copy. Measured 2026-11-06: required = 19 keys, allowed = 31, separator `, `,
    every one of 2,650 rows json.dumps-identical to its bytes.
    """
    spans = store_row_spans(text)
    if not spans:
        raise StepError('the store carries no row, so there is no row shape to measure; a row add '
                        'is refused')
    required, allowed, pair = None, set(), {}
    ordered = sorted((s, e, row) for s, e, row in spans.values())
    seps = {}
    for n, (s, e, row) in enumerate(ordered):
        if json.dumps(row) != text[s:e]:
            raise StepError('row %r is not written as json.dumps writes it; the file has no single '
                            'row serialisation to copy' % row['key'])
        ks = list(row)
        required = set(ks) if required is None else required & set(ks)
        allowed |= set(ks)
        for a in range(len(ks)):
            for b in range(a + 1, len(ks)):
                pair[(ks[a], ks[b])] = pair.get((ks[a], ks[b]), 0) + 1
        if n:
            seps.setdefault(text[ordered[n - 1][1]:s], row['key'])
    if len(seps) > 1:
        raise StepError('the store separates its rows in more than one way — %s; refusing to copy '
                        'either' % ', '.join(repr(x) for x in seps))
    sep = next(iter(seps)) if seps else ', '
    if sep.strip() != ',':
        raise StepError('the store separates its rows with %r, which this lane does not recognise as '
                        'JSON spacing' % sep)
    last_end = ordered[-1][1]
    if text[last_end:].strip() != ']':
        raise StepError('the store does not end with `]` after its last row (%r); refusing to append'
                        % text[last_end:last_end + 20])
    return {'required': required, 'allowed': allowed, 'pair': pair, 'sep': sep, 'rows': len(spans)}


ADMITTED_NEW_ROW_FIELDS = frozenset({'_v0_blend'})


def _row_order(shape, keys):
    """The order the majority of rows use for THESE keys, from the measured pairwise precedence.
    -> [keys in order]. Refuses a pair with no precedent or an even split, and an order that
    contradicts any majority pair (a cycle), rather than guessing."""
    pair = shape['pair']
    before = {}
    for a in keys:
        for b in keys:
            if a >= b:
                continue
            ab, ba = pair.get((a, b), 0), pair.get((b, a), 0)
            if ab == ba:
                raise StepError('the store gives no majority order for %r and %r (%d row(s) each way); '
                                'the row add is refused rather than guessed' % (a, b, ab))
            before[(a, b) if ab > ba else (b, a)] = max(ab, ba)
    import functools

    def cmp(a, b):
        if a == b:
            return 0
        return -1 if (a, b) in before else 1
    order = sorted(keys, key=functools.cmp_to_key(cmp))
    pos = {k: n for n, k in enumerate(order)}
    bad = [(a, b) for (a, b) in before if pos[a] > pos[b]]
    if bad:
        raise StepError('the majority precedences for this row\'s keys contradict one another (%s); '
                        'no single order to copy' % bad[:4])
    return order


def _apply_add_row(cur, i, e, shape):
    """THE ROW ADD: append a whole row to the store's top-level list.

    -> (new_text, applied_record). Refuses, in order: an entry that names anything but `add_row`;
    a row without a string `key`; a key the store ALREADY carries (the lane never writes "the second
    one"); a key set that is neither exactly the required set nor a superset of it within the
    allowed set (an unknown key is a key no row has ever carried, and a missing required key is a
    row every reader of the store would trip on — `_has26` among them); a `scoring` that is not a
    list of season objects of the measured shape. Then it serialises the row in the majority order
    (`_row_order`), its seasons in the file's season key order, with the file's own row separator,
    at the END of the list, and proves the store re-parses with exactly one more row, that row equal
    to the declared one, in the expected key order.
    """
    extra = sorted(set(e) - {'add_row'})
    if extra:
        raise StepError('edit %d: `add_row` is a verb of its own — it carries the row and nothing '
                        'else, not %s' % (i, extra))
    value = e['add_row']
    if not isinstance(value, dict):
        raise StepError('edit %d: `add_row` takes an OBJECT — the row — not %r' % (i, value))
    key = value.get('key')
    if not isinstance(key, str) or not key:
        raise StepError('edit %d: a row to add must carry a non-empty string `key`' % i)
    if key in store_row_spans(cur, [key]):
        raise StepError(
            'THE ROW AN `add_row` WOULD CREATE IS ALREADY IN THE STORE.\n    key: %s\n'
            'An add never overwrites and the lane never writes "the second one". This is an ABORT: '
            'if the row the store carries is wrong, declare its fields with `old`/`new`.' % key)
    keys = set(value)
    # FIELDS ADMITTED BY OWNER RULING BEFORE ANY ROW CARRIES THEM, appended LAST (no row gives them an order):
    # `_v0_blend`, the fixed drafted positional blend the v0 reads (owner 2026-12-04, "Positional splits weighted
    # v0 ideally we can implement from here on"; engine _merged_recover._blend_of).
    fresh = sorted(k for k in keys if k in ADMITTED_NEW_ROW_FIELDS and k not in shape['allowed'])
    unknown = sorted(keys - shape['allowed'] - set(fresh))
    if unknown:
        raise StepError('edit %d: row %r carries key(s) %s that NO store row carries (the %d allowed '
                        'keys are the union of every row\'s); an unknown key is refused'
                        % (i, key, unknown, len(shape['allowed'])))
    missing = sorted(shape['required'] - keys)
    if missing:
        raise StepError('edit %d: row %r lacks %s, which EVERY store row carries (%d required keys); '
                        'a row every reader would trip on is refused'
                        % (i, key, missing, len(shape['required'])))
    if not isinstance(value.get('scoring'), list):
        raise StepError('edit %d: row %r must carry `scoring` as a list of season objects' % (i, key))
    seasons = []
    sshape = shape.get('season')
    for s in value['scoring']:
        if not isinstance(s, dict):
            raise StepError('edit %d: row %r carries a non-object season %r' % (i, key, s))
        if sshape is not None and set(s) != set(sshape['keys']):
            raise StepError('edit %d: row %r season %s carries keys %s; the store\'s seasons carry %s'
                            % (i, key, s.get('year'), sorted(s), sshape['keys']))
        if any(isinstance(v, (dict, list)) for v in s.values()):
            raise StepError('edit %d: row %r season %s carries a container value' % (i, key, s.get('year')))
        seasons.append({k: s[k] for k in (sshape['keys'] if sshape else list(s))})
    years = [s.get('year') for s in seasons]
    if years != sorted(years) or len(set(years)) != len(years):
        raise StepError('edit %d: row %r seasons must be in ascending year order without a repeat '
                        '(%s)' % (i, key, years))
    order = _row_order(shape, [k for k in keys if k not in fresh]) + fresh
    ordered = {k: (seasons if k == 'scoring' else value[k]) for k in order}
    row_text = json.dumps(ordered) if cur.isascii() else json.dumps(ordered, ensure_ascii=False)
    # THE END OF THE LIST IS MEASURED ON THE TEXT AS IT NOW STANDS, not on the input: an earlier edit
    # in the same list may have moved every offset after it.
    spans_cur = store_row_spans(cur)
    last_end = max(e for _s, e, _r in spans_cur.values()) if spans_cur else cur.index('[') + 1
    if cur[last_end:].strip() != ']':
        raise StepError('edit %d: the store does not end with `]` after its last row (%r); refusing '
                        'to append' % (i, cur[last_end:last_end + 20]))
    ins = (shape['sep'] + row_text) if spans_cur else row_text
    nxt = cur[:last_end] + ins + cur[last_end:]

    spans_after = store_row_spans(nxt)
    if len(spans_after) != len(spans_cur) + 1:
        raise StepError('edit %d: the store re-parses to %d rows after the add, expected %d'
                        % (i, len(spans_after), len(spans_cur) + 1))
    after = spans_after[key][2]
    if json.dumps(after, sort_keys=True) != json.dumps(ordered, sort_keys=True):
        raise StepError('edit %d: the added row does not re-parse as the declared row' % i)
    if list(after) != order:
        raise StepError('edit %d: the added row\'s keys read %s; expected %s' % (i, list(after), order))
    exemplars = sum(1 for _s, _e, r in spans_cur.values() if list(r) == order)
    return nxt, {'key': key, 'field': None, 'old': None, 'new': ordered, 'kind': 'add_row',
                 'anchor': 'as the LAST row, keys in the majority order', 'exemplars': exemplars,
                 'order': order, 'row_span': [last_end + len(ins) - len(row_text), last_end + len(ins)],
                 'at': last_end, 'chars_before': len(cur), 'chars_after': len(nxt),
                 'old_text': '', 'new_text': ins}


def apply_store_edits(text, edits):
    """THE SURGICAL BYTE REPLACEMENT. -> (new_text, [applied]). Pure: it writes nothing.

    ONE IMPLEMENTATION, THREE CALLERS: the `store_edit` step (which writes the result), the `--dry-run`
    preview (which builds against it in a scratch worktree and throws it away) and the self-test's
    old-value-mismatch fault (which applies the act's own edit ahead of time so the assertion has
    something to catch). A second copy of this function anywhere would be the mirrored-pair hazard the
    whole library exists to refuse.

    FOUR VERBS, DECLARED BY SHAPE. `{key, field, old, new}` CHANGES a field the row carries. `{key,
    field, add}` ADDS a flat field the row does NOT carry (2026-10-14: `_last_listed`, a listing fact
    the owner supplied for ~204 retired rows that never had it). `{key, field: "scoring[Y]", add:
    {season}}` ADDS A SEASON object to a row that has none for Y (2026-11-06: un-retiring a row
    means giving it the current season every active row carries), in the file's own season shape
    (`_season_shape`, measured) and in year order. `{add_row: {row}}` ADDS A ROW (2026-11-06: the
    category-B rookies), in the majority key order (`_row_shape` / `_row_order`, measured), at the
    end of the list. `add` is mutually exclusive with `old`/`new`, and `add_row` stands alone.

    WHAT A CHANGE ASSERTS, PER EDIT, BEFORE IT CHANGES A BYTE:

      1. the store carries EXACTLY ONE row with that `key` (`store_row_spans`);
      2. that row HAS the named field — a field the row does not carry cannot be "corrected" (that
         is what `add` is for);
      3. the field's value is EXACTLY `old`, compared on its JSON encoding so that `true` is not `1`
         and `90` is not `90.0`. A mismatch is an ABORT, never a repair (the exact-string law);
      4. the text `"<field>": <old>` occurs EXACTLY ONCE inside that row's span. Not once in the file
         — once in the SPAN, which is what makes this an edit to a named row rather than a global
         substitution that happens to hit the right one.

    WHAT AN ADD ASSERTS (`_apply_add`): the same unique row; the field is a FLAT key and the value a
    scalar; the row does NOT carry the field — a row that does is an ABORT naming the value it
    carries, never an overwrite; and the position is the file's own (`_add_anchor`: after the key
    every row that already carries the field has it after), with the row's own separator bytes.

    AND AFTER: the row re-parses equal to itself with the one field changed (or plus the one field
    added, in the expected key order), and reversing every replacement — removing every inserted
    text — reproduces the input text CHARACTER FOR CHARACTER. That reverse check is the pins step's
    own byte proof, carried: the only bytes that differ are the declared values.
    """
    applied = []
    cur = text
    anchors = {}   # field -> where the file puts it, measured ONCE per field off the INPUT text
    shapes = {}    # 'season' / 'row': the file's own container shapes, measured ONCE off the INPUT
    for i, e in enumerate(edits):
        if 'add_row' in e:
            # THE ROW ADD (2026-11-06): the one verb that creates a row. It names no existing row,
            # so it is dispatched before the "exactly one row with that key" assertion the other
            # three verbs make — its own assertion is the opposite one (NO row with that key).
            if 'row' not in shapes:
                shapes['row'] = _row_shape(text)
                try:
                    shapes['row']['season'] = _season_shape(text)
                except StepError:
                    shapes['row']['season'] = None      # a store with no season carries no shape
            cur, rec = _apply_add_row(cur, i, e, shapes['row'])
            applied.append(rec)
            continue
        key, field = e['key'], e['field']
        spans = store_row_spans(cur, [key])
        if key not in spans:
            raise StepError('edit %d: the store has no row with key %r. The lander edits a row it '
                            'found; it never creates one (a NEW row is declared with `add_row`).'
                            % (i, key))
        start, end, row = spans[key]
        if 'add' in e:
            if 'old' in e or 'new' in e:
                raise StepError('edit %d: `add` is mutually exclusive with `old`/`new` — one entry is '
                                'one verb, and there is no value to assert on a field the row does '
                                'not have.' % i)
            if isinstance(field, str) and _SEASON_ADD_FIELD.match(field):
                # THE SEASON ADD (2026-11-06): `scoring[Y]` adds a whole season object — the one
                # container the lane writes, in the shape measured off the file's own seasons.
                if 'season' not in shapes:
                    shapes['season'] = _season_shape(text)
                cur, rec = _apply_add_season(cur, i, e, start, end, row, shapes['season'])
                applied.append(rec)
                continue
            if field not in anchors:
                anchors[field] = _add_anchor(text, field)
            cur, rec = _apply_add(cur, i, e, start, end, row, anchors[field])
            applied.append(rec)
            continue
        old, new = e['old'], e['new']

        # A SEASON-ROW PATH (`scoring[2017].games`) narrows the span to that one season object and
        # then behaves exactly as the flat path does inside it: the field must exist, `old` must
        # match on its JSON encoding, the text must occur EXACTLY ONCE in the narrowed span, and the
        # row must re-parse with that one change and nothing else. Owner corrections to a season are
        # the common case (a transposed games/avg pair, a finals week's games and score), and the
        # alternative — declaring the whole `scoring` list as one value — is precisely the container
        # rewrite `_scalar_json` refuses, because its on-disk spacing is not ours to assume.
        sm = _SEASON_FIELD.match(str(field))
        season = None
        if sm:
            yr, sub = int(sm.group(1)), sm.group(2)
            span_txt = cur[start:end]
            found = _season_spans(span_txt, yr)
            if not found:
                raise StepError('edit %d: row %r has no scoring row for %d. The lander edits a '
                                'season it found; it never creates one.' % (i, key, yr))
            if len(found) > 1:
                raise StepError('edit %d: row %r carries the %d season %d times. A duplicated season '
                                'is a broken row, and choosing one of them would be a guess — fix '
                                'the duplication first.' % (i, key, yr, len(found)))
            s_off, s_end, s_obj = found[0]
            if sub not in s_obj:
                raise StepError('edit %d: row %r season %d has no field %r (it carries: %s). A '
                                'field that is not there is not a field that is wrong.'
                                % (i, key, yr, sub, ', '.join(sorted(s_obj))))
            season = {'year': yr, 'sub': sub, 'abs_start': start + s_off, 'abs_end': start + s_end,
                      'obj': s_obj}
            start, end = season['abs_start'], season['abs_end']
            row, field, got = s_obj, sub, s_obj[sub]
        else:
            if field not in row:
                raise StepError('edit %d: row %r has no field %r (it carries: %s). A field that is '
                                'not there is not a field that is wrong; a field the row should '
                                'carry is declared with `add`, not `old`/`new`.'
                                % (i, key, field, ', '.join(sorted(row)[:12])))
            got = row[field]
        if json.dumps(got, sort_keys=True) != json.dumps(old, sort_keys=True):
            raise StepError(
                'THE OLD VALUE THE SPEC ASSERTS IS NOT THE VALUE IN THE STORE.\n'
                '    row   : %s\n    field : %s\n    spec asserts old = %s\n    store carries    = %s\n'
                'This is an ABORT, not a repair. The spec was written against a store that no longer '
                'says what it said — re-measure the row, re-prereg the edit, and fly it again.'
                % (key, field, json.dumps(old), json.dumps(got)))
        span = cur[start:end]
        hits = []
        for enc in _scalar_json(old):
            pat = re.compile(r'("%s"\s*:\s*)%s' % (re.escape(field), re.escape(enc)))
            found = list(pat.finditer(span))
            if season is None:
                # A FLAT path names the row's OWN field. `"games": 21` at the top of a row and
                # `"games": 21` inside one of its seasons are different fields that share a name
                # (career games vs a season's games — measured common once career games is kept
                # equal to the season sum), so only a depth-1 occurrence is a candidate.
                found = [m for m in found if _depth_at(span, m.start()) == 1]
            if found:
                hits = found
                new_enc = _scalar_json(new)[0] if enc == _scalar_json(old)[0] \
                    else json.dumps(new, ensure_ascii=True)
                break
        if len(hits) != 1:
            raise StepError('edit %d: `"%s": %s` occurs %d time(s) inside row %r\'s span; refusing a '
                            'non-unique replacement inside the row.'
                            % (i, field, json.dumps(old), len(hits), key))
        m = hits[0]
        new_span = span[:m.start()] + m.group(1) + new_enc + span[m.end():]
        nxt = cur[:start] + new_span + cur[end:]

        # THE AFTER-CHECK IS MADE AT THE SAME LEVEL THE EDIT WAS: for a season path, the season
        # object must carry the new value and be otherwise identical, AND the whole row must be
        # identical outside that one season — so a replacement that strayed past the season's braces
        # is caught by the row-level comparison rather than passing on the narrow one.
        after_row = store_row_spans(nxt, [key])[key][2]
        if season is not None:
            after_found = _season_spans(nxt[store_row_spans(nxt, [key])[key][0]:
                                            store_row_spans(nxt, [key])[key][1]], season['year'])
            if len(after_found) != 1:
                raise StepError('edit %d: the %d season row of %r is not uniquely present after the '
                                'replacement (%d found)' % (i, season['year'], key, len(after_found)))
            after = after_found[0][2]
            before_row_restored = json.loads(json.dumps(after_row))
            for srow in (before_row_restored.get('scoring') or []):
                if srow.get('year') == season['year']:
                    srow[field] = old
            if json.dumps(before_row_restored, sort_keys=True) != json.dumps(
                    store_row_spans(cur, [key])[key][2], sort_keys=True):
                raise StepError('edit %d: the row changed in some way other than the one declared '
                                'season field' % i)
        else:
            after = after_row
            if json.dumps(dict(after, **{field: old}), sort_keys=True) != json.dumps(row, sort_keys=True):
                raise StepError('edit %d: the row changed in some way other than the one declared field'
                                % i)
        if json.dumps(after[field], sort_keys=True) != json.dumps(new, sort_keys=True):
            raise StepError('edit %d: the row does not carry the new value after the replacement' % i)
        applied.append({'key': key, 'field': e['field'], 'old': old, 'new': new, 'kind': 'change',
                        'row_span': [start, end], 'at': start + m.start(),
                        'chars_before': len(cur), 'chars_after': len(nxt),
                        'old_text': m.group(0), 'new_text': m.group(1) + new_enc})
        cur = nxt

    # THE REVERSE CHECK IS POSITIONAL, NOT TEXTUAL, and the difference is a defect measured out of
    # this function rather than reasoned about. `str.replace(new, old, 1)` reverses the FIRST
    # occurrence in the file, which for `"p_dual_stream": 40` is another player's row entirely — the
    # first draft refused the real Graham edit on its own reverse check for exactly that. Each
    # replacement is undone AT THE OFFSET IT WAS MADE, newest first so the earlier offsets still
    # describe the text they were measured in. An ADD is the same record with an EMPTY `old_text`:
    # undoing it removes the inserted bytes, so the proof that nothing beyond the declared bytes
    # moved covers both verbs without a second loop.
    rev = cur
    for a in reversed(applied):
        at, nt = a['at'], a['new_text']
        if rev[at:at + len(nt)] != nt:
            raise StepError('the reverse check does not find %r where it was written (char %d); '
                            'refusing to trust the replacement' % (nt, at))
        rev = rev[:at] + a['old_text'] + rev[at + len(nt):]
    if rev != text:
        raise StepError('BYTES BEYOND THE DECLARED FIELD VALUES CHANGED. Reversing every declared '
                        'replacement does not reproduce the store this step started from.')
    return cur, applied


def store_edit(ctx):
    """THE STORE EDIT, APPLIED IN THE WORK DIR — after preflight, before the build (directive 2026-08-24).

    WHY THE STEP IS HERE AND NOT IN A COMMIT AHEAD OF THE LANDING, which is the whole argument of this
    verb and is written down in register v836 as three byte-exact refusals:

        the `lineage` step measures `source` from the BASE COMMIT via `git show` and `destination`
        from the LIVE TREE, and asserts the register tail's destination equals this entry's source on
        BOTH board and store (or that a SINGLE movers round report bridges both legs). A store flip
        committed BEFORE the landing makes the source store the POST-flip value, which no round report
        can bridge to — the chain is broken by construction, and the lander correctly refuses.

    Applying the edit HERE, inside the transaction and in the working tree, makes the source side
    pre-edit and the destination side post-edit: the entry STRADDLES the edit, the chain stays
    continuous, the `pins` step re-pins `store` MEASURED from the tree, and there is no flip commit
    and no pin-companion choreography to get wrong.

    THE STORE IS ASSERTED AGAINST ITS PIN FIRST (P2, in its plainest form): a step that edited a store
    the manifest does not name would be writing into a tree nobody has verified. The edit is applied
    to the store this tree's `expected_boot.json` says it has, or not at all.

    IT WRITES ONE FILE, AND THAT FILE IS A CARRIER. `engine/rl_after/rl_model_data.json` has been in
    the carrier set since the library's first draft — captured precisely so an abort could prove it
    byte-exact — so the abort ladder needed no new entry to put this step's work back.
    """
    ctx.fault_point('store_edit')
    path = _p(ctx, STORE_REL)
    boot = json.load(open(_p(ctx, 'data', 'expected_boot.json'), encoding='utf-8'))
    raw = open(path, 'rb').read()
    before_md5 = hashlib.md5(raw).hexdigest()
    ctx.log('store BEFORE  %s   (%d bytes)' % (before_md5, len(raw)))
    if boot.get('store') != before_md5:
        raise StepError('THE STORE THIS ACT WOULD EDIT IS NOT THE STORE THE MANIFEST NAMES: tree %s, '
                        'expected_boot.store %s. Nothing is edited on an unverified store (P2).'
                        % (before_md5, boot.get('store')))
    ctx.log('              == expected_boot.store, so the tree is the one this act was written for.')

    edits = list((ctx.spec.get('edit') or {}).get('store') or ())
    text = raw.decode('utf-8')
    rows_before = len(store_row_spans(text))
    new_text, applied = apply_store_edits(text, edits)
    new_raw = new_text.encode('utf-8')
    after_md5 = hashlib.md5(new_raw).hexdigest()

    ctx.log('THE EDIT — surgical, inside the named row\'s span; `old` asserted, never repaired; '
            '`add` inserted, never overwriting:')
    for a in applied:
        if a.get('kind') == 'add':
            ctx.log('    %-28s %-18s ADD %s   %s, as %d exemplar row(s) carry it   (row span %d..%d, '
                    'at char %d)' % (a['key'], a['field'], json.dumps(a['new']), a['anchor'],
                                     a['exemplars'], a['row_span'][0], a['row_span'][1], a['at']))
        elif a.get('kind') == 'add_season':
            ctx.log('    %-28s %-18s ADD SEASON %s   %s, in the key order of the store\'s %d season '
                    'object(s)   (row span %d..%d, at char %d)'
                    % (a['key'], a['field'], json.dumps(a['new']), a['anchor'], a['exemplars'],
                       a['row_span'][0], a['row_span'][1], a['at']))
        elif a.get('kind') == 'add_row':
            ctx.log('    %-28s %-18s ADD ROW %s   %s (%d existing row(s) use exactly this order)   '
                    '(row span %d..%d, at char %d)'
                    % (a['key'], '(new row)', json.dumps(a['new'])[:120] + '...', a['anchor'],
                       a['exemplars'], a['row_span'][0], a['row_span'][1], a['at']))
        else:
            ctx.log('    %-28s %-18s %s -> %s   (row span %d..%d, at char %d)'
                    % (a['key'], a['field'], json.dumps(a['old']), json.dumps(a['new']),
                       a['row_span'][0], a['row_span'][1], a['at']))
    ctx.log('store AFTER   %s   (%d bytes, %+d)' % (after_md5, len(new_raw), len(new_raw) - len(raw)))
    ctx.log('byte check: reversing every declared replacement (removing every added field, season and '
            'row) reproduces the store byte-for-byte — the ONLY bytes that differ are the declared '
            'values.')
    if after_md5 == before_md5:
        raise StepError('the edited store is byte-identical to the store this step started from. An '
                        'edit that moves no byte is not an edit.')

    # THE ROW COUNT MOVES BY EXACTLY THE NUMBER OF `add_row` RECORDS (2026-11-06) and by nothing
    # else: a field edit, a field add and a season add leave it where it was.
    rows_added = sum(1 for a in applied if a.get('kind') == 'add_row')
    rows_expected = rows_before + rows_added
    out = {'store_before': before_md5, 'store_after': after_md5, 'edits': applied,
           'rows': rows_before, 'rows_after': rows_expected, 'rows_added': rows_added,
           'bytes_before': len(raw), 'bytes_after': len(new_raw), 'written': False}
    if ctx.opts.dry_run:
        ctx.log('--dry-run: the store is NOT written. (`land edit --dry-run` predicts in a scratch '
                'worktree — see tools/landing/preview.py; this leg exists so the sequence can be '
                'walked dry without one.)')
        return out

    tmp = path + '.landing_tmp'
    with open(tmp, 'wb') as fh:
        fh.write(new_raw)
    os.replace(tmp, path)
    back = open(path, 'rb').read()
    if hashlib.md5(back).hexdigest() != after_md5:
        raise StepError('the store on disk is not the store this step composed')
    spans = store_row_spans(back.decode('utf-8'))
    if len(spans) != rows_expected:
        raise StepError('the store row count moved %d -> %d across an edit that declared %d added '
                        'row(s)' % (rows_before, len(spans), rows_added))
    for a in applied:
        # RE-READ AT THE LEVEL THE EDIT WAS MADE. A season path (`scoring[2017].games`) is not a key
        # on the row, so a flat `row.get(field)` reads null and this check fails an edit that in fact
        # applied perfectly — which is exactly what it did on the first flight of the season path.
        # The verification has to resolve the path the same way the editor did, or it is asserting
        # about a field nobody wrote. An added ROW is re-read whole; an added SEASON by its year.
        if a.get('kind') == 'add_row':
            got = spans[a['key']][2] if a['key'] in spans else None
        elif a.get('kind') == 'add_season':
            yr = int(_SEASON_ADD_FIELD.match(a['field']).group(1))
            srows = [x for x in (spans[a['key']][2].get('scoring') or []) if x.get('year') == yr]
            if len(srows) != 1:
                raise StepError('re-read: row %r has %d scoring rows for %d, expected exactly one'
                                % (a['key'], len(srows), yr))
            got = srows[0]
        elif _SEASON_FIELD.match(str(a['field'])):
            sm = _SEASON_FIELD.match(str(a['field']))
            yr, sub = int(sm.group(1)), sm.group(2)
            srows = [x for x in (spans[a['key']][2].get('scoring') or []) if x.get('year') == yr]
            if len(srows) != 1:
                raise StepError('re-read: row %r has %d scoring rows for %d, expected exactly one'
                                % (a['key'], len(srows), yr))
            got = srows[0].get(sub)
        else:
            got = spans[a['key']][2].get(a['field'])
        if json.dumps(got, sort_keys=True) != json.dumps(a['new'], sort_keys=True):
            raise StepError('re-read: row %r field %r is %s, not the written %s'
                            % (a['key'], a['field'], json.dumps(got), json.dumps(a['new'])))
    ctx.log('WRITTEN and re-read: %d edit(s) applied, %d row(s) added, %d rows in the store (was %d), '
            'every other row untouched.' % (len(applied), rows_added, len(spans), rows_before))
    out['written'] = True
    # THE SECOND FILE THIS STEP TOUCHES, AND THE ONLY ONE: the season clock's PROVENANCE stamp, which
    # a moved store makes stale and `release_contract.py check` correctly refuses. See the function.
    out['season_state'] = season_state_rederive(ctx, after_md5)
    return out


def season_state_rederive(ctx, store_md5):
    """RE-DERIVE the season clock from the EDITED store, through the clock's own sole deriver.

    WHY A STORE EDIT HAS TO TOUCH THIS FILE AT ALL, and it is a measured fact rather than a design
    taste. The FIRST run of this step in the self-test sandbox died at `contract` with:

        RELEASE CONTRACT (gate) REJECTED — season_state.json source_store_md5 daa93053 != live store
        d7f053cf — exposure_pace was derived from a STALE store

    and that refusal is CORRECT: `exposure_pace` IS derived from the store (the median current-season
    games of the durable population, `season_state.exposure_pace`), so a tree whose clock names a
    store that no longer exists is a tree whose exposure pace nobody has re-derived. The estate's
    OTHER out-of-round store writer already moves this field for exactly this reason — the #283
    ownership store-apply's `restamp_season_state`, its target 4, "derived values proven unchanged".

    IT RE-DERIVES RATHER THAN RE-STAMPS, which is the one place this step is stricter than that
    precedent. `season_state.derive(as_of_round, store_path)` is the SOLE deriver and a pure function
    of (round, store bytes, immutable policy). This calls it on the EDITED store and compares its
    output to the file on disk field by field: `source_store_md5` MUST move — that is the whole
    point — and every derived VALUE must be unchanged, or this HALTS and names the field.

    A HALT HERE IS A REAL FINDING, NOT A NUISANCE. An edit that moved `exposure_pace` (an edit to a
    row's `scoring[].games`, say) would be an owner-worded edit with a second consequence nobody
    prereg'd, and re-stamping a provenance md5 over values no writer re-derived is precisely the
    "automation re-bases itself green" failure the M1b ruling exists to prevent. Such an act belongs
    to a round advance, or to its own owner-worded re-derivation act — not to this lane, silently.
    """
    SS = _load(ctx, 'season_state', 'season_state.py')
    path = _p(ctx, SEASON_STATE_REL)
    raw = open(path, 'rb').read()
    cur = json.loads(raw)
    body = json.dumps(cur, indent=2).encode()
    if raw != body and raw != body + b'\n':
        raise StepError('%s does not round-trip at indent=2; refusing to reformat it'
                        % SEASON_STATE_REL)
    trailing_newline = (raw == body + b'\n')

    rnd = round_act_number(ctx.spec)
    if rnd is not None and int(cur['as_of_round']) != rnd - 1:
        raise StepError('ROUND %d IS OUT OF ORDER: the season clock stands at round %s, and a round '
                        'lands only on the round before it (as_of_round + 1).' % (rnd, cur['as_of_round']))
    new = SS.derive(int(cur['as_of_round']) if rnd is None else rnd, _p(ctx, STORE_REL),
                    season_year=int(cur['season_year']),
                    season_total_rounds=int(cur['season_total_rounds']))
    moved = [k for k in sorted(set(cur) | set(new))
             if json.dumps(cur.get(k), sort_keys=True) != json.dumps(new.get(k), sort_keys=True)]
    ctx.log('season clock  re-derived from the edited store by season_state.derive (the sole deriver)')
    ctx.log('    source_store_md5  %s -> %s' % (str(cur.get('source_store_md5'))[:12],
                                                str(new.get('source_store_md5'))[:12]))
    if rnd is not None:
        return _round_clock_advance(ctx, path, cur, new, moved, rnd, store_md5, trailing_newline)
    held = _finals_exposure_hold(ctx, SS, cur, new, moved, store_md5)
    if held:
        new, moved = held, ['source_store_md5']
    if moved != ['source_store_md5']:
        raise StepError(
            'THE SEASON CLOCK\'S DERIVED VALUES MOVE UNDER THIS EDIT: %s.\n'
            '    exposure_pace     %s -> %s\n    calendar_progress %s -> %s\n'
            'Only the PROVENANCE stamp may move in a store-edit act. A field that feeds the exposure '
            'derivation (a row\'s scoring games) has been edited, and no out-of-round writer '
            're-derives the clock: that act belongs to a round advance or to its own owner-worded '
            'act. Re-stamping the md5 over values nobody re-derived is the M1b failure by hand.'
            % (moved, cur.get('exposure_pace'), new.get('exposure_pace'),
               cur.get('calendar_progress'), new.get('calendar_progress')))
    if new.get('source_store_md5') != store_md5:
        raise StepError('the re-derived clock names store %s, not the store this act wrote (%s)'
                        % (new.get('source_store_md5'), store_md5))

    tmp = path + '.landing_tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(new, indent=2) + ('\n' if trailing_newline else ''))
    os.replace(tmp, path)
    back = json.load(open(path, encoding='utf-8'))
    if back.get('source_store_md5') != store_md5:
        raise StepError('the season clock stamp did not take')
    ctx.log('    every derived VALUE asserted unchanged (%d field(s) checked); WRITTEN and re-read.'
            % len(set(cur) | set(new)))
    return {'source_store_md5': store_md5, 'fields_checked': len(set(cur) | set(new)),
            'exposure_pace': new.get('exposure_pace'),
            'calendar_progress': new.get('calendar_progress')}


def round_act_number(spec):
    """The home-and-away round a store-edit act lands (its `round_act` marker, spec.py), or None for
    every out-of-round act. The ONE reader the steps share, so the marker means one thing."""
    ra = (spec or {}).get('round_act')
    if spec.get('act_kind') != 'store-edit' or not isinstance(ra, dict):
        return None
    return int(ra['number'])


#: THE FIELDS A ROUND MAY MOVE IN THE SEASON CLOCK: the round and everything derived from it and from
#: the store. The derivation policy, the season and its length are not among them.
ROUND_CLOCK_FIELDS = ('as_of_round', 'calendar_progress', 'exposure_pace', 'exposure_derivation',
                      'source_store_md5')


def _round_clock_advance(ctx, path, cur, new, moved, rnd, store_md5, trailing_newline):
    """A ROUND ADVANCES THE CALENDAR (P2-1): the season clock N-1 -> N, derived at N by the sole
    deriver from the edited store, and expected_boot.as_of_round with it — both BEFORE the build, so
    the board is priced at round N and Guard 5 reads one round in both files. The contract follows
    from these two at the contract step (restamp_dynamic reads expected_boot's round and this state).

    Only ROUND_CLOCK_FIELDS may move; the policy id, the season and its length are asserted unmoved.
    expected_boot.json is edited textually (the old `"as_of_round": N-1` must occur exactly once), so
    every note and byte of whitespace survives, exactly as the pins step edits it."""
    bad = [k for k in moved if k not in ROUND_CLOCK_FIELDS]
    if bad:
        raise StepError('THE ROUND MOVES SEASON-CLOCK FIELDS IT MAY NOT: %s (a round moves only %s)'
                        % (bad, list(ROUND_CLOCK_FIELDS)))
    if int(new.get('as_of_round')) != rnd or new.get('source_store_md5') != store_md5:
        raise StepError('the re-derived clock names round %s / store %s, not round %d / store %s'
                        % (new.get('as_of_round'), new.get('source_store_md5'), rnd, store_md5))
    bp = _p(ctx, 'data', 'expected_boot.json')
    braw = open(bp, encoding='utf-8').read()
    if int(json.loads(braw).get('as_of_round')) != rnd - 1:
        raise StepError('expected_boot.as_of_round is %s; round %d lands only on round %d'
                        % (json.loads(braw).get('as_of_round'), rnd, rnd - 1))
    old_s, new_s = '"as_of_round": %d,' % (rnd - 1), '"as_of_round": %d,' % rnd
    if braw.count(old_s) != 1:
        raise StepError('%r occurs %d times in expected_boot.json; refusing a non-unique textual '
                        'replacement' % (old_s, braw.count(old_s)))
    nb = braw.replace(old_s, new_s)
    before, after = json.loads(braw), json.loads(nb)
    if sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k)) != ['as_of_round']:
        raise StepError('the expected_boot round edit moved more than as_of_round')

    tmp = path + '.landing_tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(new, indent=2) + ('\n' if trailing_newline else ''))
    os.replace(tmp, path)
    with open(bp + '.landing_tmp', 'w', encoding='utf-8') as fh:
        fh.write(nb)
    os.replace(bp + '.landing_tmp', bp)
    back, bback = json.load(open(path, encoding='utf-8')), json.load(open(bp, encoding='utf-8'))
    if int(back['as_of_round']) != rnd or int(bback['as_of_round']) != rnd:
        raise StepError('the round advance did not take')
    for k in ROUND_CLOCK_FIELDS[1:4]:
        ctx.log('    %-17s %s -> %s' % (k, json.dumps(cur.get(k))[:60], json.dumps(new.get(k))[:60]))
    ctx.log('    ROUND %d: season clock and expected_boot.as_of_round advanced %d -> %d (derived at %d '
            'by season_state.derive); WRITTEN and re-read.' % (rnd, rnd - 1, rnd, rnd))
    return {'source_store_md5': store_md5, 'round': rnd, 'as_of_round': [rnd - 1, rnd],
            'moved': moved, 'exposure_pace': new.get('exposure_pace'),
            'calendar_progress': new.get('calendar_progress')}


def _finals_exposure_hold(ctx, SS, cur, new, moved, store_md5):
    """A FINALS WEEK HOLDS THE EXPOSURE CLOCK AT ROUND 24 (owner ruling 2026-09-24, extending the
    2026-09-02 calendar ruling to the clock's other half). FW4's first run stopped here: its games
    lifted the durable median from 20 to 21, so exposure_pace re-derived 0.909 -> 0.955 — the season
    clock advancing on finals football, which the calendar is ruled never to do. FW1-FW3 only passed
    because the median happened not to cross.

    Returns the season state to write (the live derivation with the exposure fields HELD), or None when
    the hold does not apply. It applies only to a finals column, only when nothing but the exposure
    fields and the provenance stamp moved, and only when the round-24 view — the edited store less
    every finals week played (prior weeks from the reports of record, this week from the act's own
    edits) — re-derives EXACTLY the held values. So the held number is re-derived, never trusted."""
    if not set(moved) <= {'source_store_md5', 'exposure_pace', 'exposure_derivation'}:
        return None
    _rm = _load(ctx, 'round_movers', 'engine/rl_after/ingestion/round_movers.py')
    _fr = _load(ctx, 'finals_report', 'engine/rl_after/ingestion/finals_report.py')
    # ANY out-of-round act while the season clock is held (as_of_round at the home-and-away ceiling)
    # may hold the exposure fields — not only a finals-prefixed column (Phase 0, 2026-10-13: the
    # Harrison Jones twin-game edit and the AFL-club courier both halted here with the honest column
    # ids, for a store whose round-24 view re-derives the held value exactly). The proof is the
    # re-derivation below, never the column's name.
    col = (ctx.spec.get('column') or {}).get('id')
    if int(cur.get('as_of_round', -1)) < int(cur.get('season_total_rounds', 24)):
        return None
    year = int(cur['season_year'])
    src = open(_p(ctx, 'ui/data/movers.js'), encoding='utf-8').read()
    reports = json.loads(src[src.index('{', src.index('__MATCHDAY_MOVERS__')):].strip().rstrip(';'))
    played = SS.finals_played(reports.get('reports') or {}, int(cur['as_of_round']))
    gf = 'scoring[%d].games' % year
    for e in (ctx.spec.get('edit') or {}).get('store') or []:
        # A CHANGE to this season's games moves the count; an `add` is a flat field by construction
        # (`_ADD_FIELD`) and carries no `old` to subtract, so it never reaches this arithmetic.
        if e.get('field') == gf and 'add' not in e:
            played[e['key']] = played.get(e['key'], 0) + int(e['new']) - int(e['old'])
    rows = json.load(open(_p(ctx, STORE_REL), encoding='utf-8'))
    ep, meta = SS.exposure_pace(SS.home_and_away_rows(rows, played, year), year)
    if ep != cur.get('exposure_pace') or json.dumps(meta, sort_keys=True) != json.dumps(
            cur.get('exposure_derivation'), sort_keys=True):
        raise StepError('FINALS HOLD REFUSED: the round-24 view of the edited store re-derives '
                        'exposure_pace %s, not the held %s — the finals subtraction does not reproduce '
                        'the clock, so holding it would be a guess' % (ep, cur.get('exposure_pace')))
    out = dict(new)
    out['exposure_pace'], out['exposure_derivation'] = cur['exposure_pace'], cur['exposure_derivation']
    ctx.log('    FINALS HOLD: live store derives exposure_pace %s; the round-24 view (%d finals '
            'appearances subtracted) re-derives the held %s exactly — held.'
            % (new.get('exposure_pace'), sum(played.values()), ep))
    return out


def board_values(path):
    """{key: (v, name, section)} over every valued board row — `active` and `back`.

    BOTH SECTIONS, because a store edit can move a row in either and a summary that printed one of
    them would be a summary that hid the other. Rows without a `v` are not values and are skipped.
    """
    d = json.load(open(path, encoding='utf-8'))
    out = {}
    for sec in ('active', 'back'):
        for p in d.get(sec) or ():
            if isinstance(p, dict) and 'key' in p and 'v' in p:
                out[p['key']] = (p['v'], p.get('name'), sec)
    return out, d


def board_movers(before_path, after_path):
    """-> ([movers], facts). EVERY row whose `v` moved, with values. Measured off the two boards."""
    a, da = board_values(before_path)
    b, db = board_values(after_path)
    movers = []
    for k in sorted(set(a) | set(b)):
        va = a.get(k, (None, None, None))
        vb = b.get(k, (None, None, None))
        if va[0] != vb[0]:
            movers.append({'key': k, 'name': vb[1] or va[1], 'section': vb[2] or va[2],
                           'before': va[0], 'after': vb[0],
                           'delta': (None if va[0] is None or vb[0] is None else vb[0] - va[0])})
    pool_a = sum(p['v'] for p in (da.get('active') or ()) if 'v' in p)
    pool_b = sum(p['v'] for p in (db.get('active') or ()) if 'v' in p)
    facts = {'rows_compared': len(set(a) | set(b)), 'n_movers': len(movers),
             'pool_before': pool_a, 'pool_after': pool_b, 'pool_delta': pool_b - pool_a,
             'rows_added': sorted(set(b) - set(a)), 'rows_removed': sorted(set(a) - set(b))}
    return movers, facts


def _mover_key(t):
    """Sort key for a (key, before, after) mover triple: an appearance carries `before: None` and a
    vanishing `after: None`, and None does not order against a number — the JSON text does."""
    return (t[0], json.dumps(t[1]), json.dumps(t[2]))


def _edit_board_checks(ctx, res):
    """THE EDIT'S OWN BUILD PROOFS: built FROM the edited store, and the movers it declared.

    TWO THINGS A LEVER LANDING NEVER HAS TO ASK, and a store edit does:

      * DID THE BUILD READ THE EDITED STORE? The build stages a copy of `engine/rl_after`, so a board
        built before the edit landed in the work dir would look perfectly normal and be wrong. The
        board's own sidecar carries `source_md5` — written BY the build, from the store it read — and
        it is asserted equal to the store md5 the edit step measured after writing. This is the same
        sidecar predicate the `pins` step already asserts, moved one step earlier because here it is
        the thing that could actually be false.
      * WHO MOVED? The movers are measured off the two boards and printed IN FULL — every one, with
        its values — and, when the act declared `expected_movers`, asserted EQUAL to the declaration.
        A second, undeclared mover is an abort with the mover named, not a footnote in a diff.
    """
    pre = ctx.spec['prereg']
    edited_store = (ctx.facts.get('store_edit') or {}).get('store_after')
    sc_path = res.get('sidecar_path')
    if not sc_path or not os.path.isfile(sc_path):
        raise StepError('the build produced no .srcmd5 sidecar, so nothing proves which store it read')
    sc = json.load(open(sc_path, encoding='utf-8'))
    if edited_store and sc.get('source_md5') != edited_store:
        raise StepError('THE BUILD DID NOT READ THE EDITED STORE. Its sidecar names source_md5 %s; the '
                        'store this transaction wrote is %s. A board built from the pre-edit store '
                        'would look entirely normal and be entirely wrong.'
                        % (sc.get('source_md5'), edited_store))
    ctx.log('built FROM the edited store: sidecar source_md5 %s == the store this act wrote'
            % str(sc.get('source_md5'))[:12])

    before_path = _p(ctx, 'data', 'rl_build', 'rl_app_data.json')
    live_before = md5(before_path)
    if pre.get('board_before') and live_before != pre['board_before']:
        raise StepError('the published board this act starts from is %s and the spec declares '
                        'board_before %s. The movers would be measured against the wrong tree.'
                        % (live_before, pre['board_before']))
    movers, facts = board_movers(before_path, res['board_path'])
    ctx.log('MOVERS — EVERY ONE, WITH VALUES  (%d of %d valued row(s) moved)'
            % (facts['n_movers'], facts['rows_compared']))
    for m in movers:
        ctx.log('    %-28s %-26s %s -> %s   (%s)  [%s]'
                % (m['key'], (m['name'] or '')[:26], m['before'], m['after'],
                   '%+d' % m['delta'] if m['delta'] is not None else 'appeared/vanished',
                   m['section']))
    if not movers:
        ctx.log('    (none — no valued board row moved)')
    ctx.log('pool (sum of active v)  %d -> %d  (%+d)'
            % (facts['pool_before'], facts['pool_after'], facts['pool_delta']))

    declared = (ctx.spec.get('edit') or {}).get('expected_movers')
    if declared is None:
        ctx.log('edit.expected_movers is not declared: the movers above are PRINTED and asserted '
                'against nothing. Declaring them makes each one a falsifier.')
    else:
        # AN APPEARANCE IS A MOVER WITH `before: null` (an added row that becomes ACTIVE appears on
        # the board, exactly as a back-section appearance does; `board_movers` reads BOTH sections
        # and keys the comparison by row key, so a row present only in the `after` board is a mover
        # with before None). The triples are ordered on their JSON text so that a null never meets
        # a number in a comparison.
        want = sorted(((str(m['key']), m['before'], m['after']) for m in declared), key=_mover_key)
        got = sorted(((str(m['key']), m['before'], m['after']) for m in movers), key=_mover_key)
        if want != got:
            unexpected = [g for g in got if g not in want]
            missing = [w for w in want if w not in got]
            raise StepError(
                'THE MOVERS ARE NOT THE MOVERS THIS ACT DECLARED.\n'
                '    UNEXPECTED MOVER(S): %s\n    DECLARED AND ABSENT: %s\n'
                'A store edit predicts who moves; a second mover means the edit did something the '
                'act did not say it would, and that is an abort.'
                % (', '.join('%s %s -> %s' % u for u in unexpected) or '(none)',
                   ', '.join('%s %s -> %s' % m for m in missing) or '(none)'))
        ctx.log('DECLARED MOVERS MET: %d of %d, each key and both values' % (len(got), len(want)))
    return {'movers': movers, 'store_read_by_build': sc.get('source_md5'), **facts}


# =========================================================================== STEP 1 — BUILD+PROOFS
def build_proofs(ctx):
    """The bare build, the predicted identity, the kill-switch leg, the byte-diff against a reference.

    Consolidates `d8_build.py` / `br_build.py` / the F5 seat's build driver, all three of which are
    the same file with a different env prefix, plus the assertions their `0*_builds.txt` captures
    recorded by hand afterwards. The assertion the prereg made is now made BY the program, before
    anything is pinned.

    THE BUILD IS A CHILD PROCESS with RL_BUILD_LOCK_HELD dropped from its environment — the lock is
    still held by this process's fd. That is not a nicety: `config_manifest.enforce()` rejects any
    unknown RL_-prefixed variable as a model override, so a canonical-mode build launched from
    inside the lock HALTS. The estate has burned this twice; it is written down here as code.
    """
    ctx.fault_point('build_proofs')
    pre = ctx.spec['prereg']
    predicted = pre['board_after']

    # THE PROOF STASH (shrink S13, owner word 2026-08-28): a relaunch whose INPUT identities are
    # byte-identical to an already-proven flight INSTALLS the proven artifacts and verifies them
    # instead of rebuilding — the combined-build landing re-proved one board four times (77 min).
    # Never consulted in a selftest or fault run (those exercise the real machinery), never for
    # the edit verb (its proofs are per-edit), and only when a prediction exists to verify against.
    _stash_ok = (not ctx.opts.selftest and not ctx.fault and predicted
                 and ctx.spec['act_kind'] != 'store-edit')
    _stash_key = _stash_hit = None
    if _stash_ok:
        from tools.landing import proofstash as PS
        _stash_key = PS.build_key(ctx)
        _stash_hit = PS.load('build', _stash_key)
        if _stash_hit and _stash_hit[1].get('board_md5') != predicted:
            _stash_hit = None                       # a proof of a different prediction is no proof

    if _stash_hit:
        _files, _sfacts = _stash_hit
        bp = os.path.join(ctx.work_dir, 'stash_board.json')
        sp = os.path.join(ctx.work_dir, 'stash_board.json.srcmd5')
        for name, dst in (('board', bp), ('sidecar', sp)):
            with open(_files[name], 'rb') as s, open(dst, 'wb') as d:
                d.write(s.read())
        got = md5(bp)
        if got != predicted:
            raise StepError('the stashed proof re-hashed to %s, not the prereg prediction %s — '
                            'the stash is discarded and the full build must run (delete the entry '
                            'and relaunch)' % (got, predicted))
        res = {'rc': 0, 'board_md5': got, 'elapsed_s': 0.0,
               'board_path': bp, 'sidecar_path': sp, 'stashed': True}
        ctx.log('build         PROVEN EARLIER — stash key %s: the board re-hashed to the prereg '
                'prediction (%s); inputs byte-identical, nothing re-derived (S13)'
                % (_stash_key, got))
    else:
        res = ctx.builder.build(ctx, tag='LANDING', mode='dev')
        ctx.log('build         rc=%s board=%s  (%.1fs)' % (res['rc'], res['board_md5'], res['elapsed_s']))
        if res['rc'] != 0:
            raise StepError('the bare build failed (rc=%s). See %s' % (res['rc'], res.get('stdout_path')))

    # ---- THE EDIT VERB'S OWN PROOFS, before the prediction is judged ----------------------------
    # They run FIRST so that an act which moved the wrong rows dies naming the ROWS. An md5 mismatch
    # is a true statement that tells a seat nothing about what happened; `UNEXPECTED MOVER: <key>
    # <before> -> <after>` is the same halt with the answer in it.
    edit_facts = None
    if ctx.spec['act_kind'] == 'store-edit':
        edit_facts = _edit_board_checks(ctx, res)

    if predicted:
        if res['board_md5'] != predicted:
            raise StepError(
                'THE BUILD DID NOT REPRODUCE THE PREREG PREDICTION.\n'
                '    predicted (prereg %s): %s\n    built                 : %s\n'
                'The prediction is an INPUT to this lander. A landing that accepted its own build as '
                'the answer would assert nothing at all.'
                % (pre.get('path'), predicted, res['board_md5']))
        ctx.log('PREDICTED BOARD MET: %s == prereg %s' % (res['board_md5'], pre.get('path')))
    else:
        # ONLY A STORE EDIT REACHES HERE — `spec.validate` requires `board_after` of every other kind
        # that builds. The act declared no board prediction because THE DRY RUN IS ITS PREDICTION OF
        # RECORD: the owner read the one-screen summary, gave his word, and the spec carries it. What
        # is left to assert is internal consistency, and this step says out loud that it asserted no
        # prediction rather than printing a line that could be mistaken for one.
        ctx.log('NO PREREG BOARD PREDICTION IS DECLARED (prereg.board_after is null). This act\'s '
                'prediction of record is its DRY RUN; the assertions made here are internal '
                'consistency only — the board was built FROM the edited store (proved above), and it '
                'moved if and only if this act declared that it would.')
        moves_board = 'board' in list((ctx.spec.get('identities') or {}).get('moves') or ())
        board_before = pre.get('board_before')
        if moves_board and board_before and res['board_md5'] == board_before:
            raise StepError('this act declares the board MOVES and the build reproduced the board it '
                            'started from (%s). The store moved and the board did not.' % board_before)
        if not moves_board and board_before and res['board_md5'] != board_before:
            raise StepError('this act does NOT declare the board among its movers and the build '
                            'produced %s against a starting board of %s.'
                            % (res['board_md5'], board_before))

    facts = {'board_built': res['board_md5'], 'build_elapsed_s': res['elapsed_s'],
             'predicted_board': predicted, 'kill_switch': None, 'reference_board': None,
             'day0_rebase': 'off'}
    if edit_facts is not None:
        facts['edit'] = edit_facts

    # ---- the reference arm, where one exists ----------------------------------------------------
    ref = pre.get('reference_board')
    if ref:
        rp = _p(ctx, ref) if os.path.sep in str(ref) or str(ref).endswith('.json') else None
        if rp and os.path.isfile(rp):
            got = md5(rp)
            if got != res['board_md5']:
                raise StepError('the reference board %s (%s) is not byte-identical to this build (%s)'
                                % (ref, got, res['board_md5']))
            facts['reference_board'] = 'byte-identical to %s' % ref
            ctx.log('reference arm : %s BYTE-IDENTICAL' % ref)
        else:
            if str(ref) != res['board_md5']:
                raise StepError('the declared reference board %s != this build %s'
                                % (ref, res['board_md5']))
            facts['reference_board'] = str(ref)
            ctx.log('reference arm : %s == this build' % ref)

    # ---- the kill-switch leg, when the act declares a switch -------------------------------------
    ks = pre.get('kill_switch')
    if ks and _stash_hit:
        facts['kill_switch'] = dict(_stash_hit[1].get('kill_switch') or {})
        facts['kill_switch']['stashed'] = True
        ctx.log('switch-off    PROVEN EARLIER (stashed with the build proof): board_off=%s'
                % facts['kill_switch'].get('board_off'))
    elif ks:
        off = ctx.builder.build(ctx, tag='SWITCH_OFF', mode='dev', env_overrides=ks['env'])
        ctx.log('switch-off    rc=%s board=%s  (%.1fs)' % (off['rc'], off['board_md5'], off['elapsed_s']))
        if off['rc'] != 0:
            raise StepError('the kill-switch build failed (rc=%s)' % off['rc'])
        if off['board_md5'] != ks['board_with_switch_off']:
            raise StepError('the switch-OFF build produced %s, not the declared %s — the switch does '
                            'not do what the act says it does'
                            % (off['board_md5'], ks['board_with_switch_off']))
        if off['board_md5'] == res['board_md5']:
            raise StepError('the switch-OFF board equals the switch-ON board. A dial that changes '
                            'nothing is either dead or silently deleted, and this is the positive '
                            'control that says so.')
        facts['kill_switch'] = {'name': ks['name'], 'board_off': off['board_md5']}

    # ---- the proof is BANKED after the full path succeeded (S13) --------------------------------
    if _stash_ok and not _stash_hit:
        from tools.landing import proofstash as PS
        PS.save('build', _stash_key,
                {'board': res['board_path'], 'sidecar': res['sidecar_path']},
                {'board_md5': res['board_md5'], 'kill_switch': facts.get('kill_switch'),
                 'act': ctx.spec.get('act'), 'proven_elapsed_s': res.get('elapsed_s')})
        ctx.log('proof stash   BANKED under key %s — a relaunch with byte-identical inputs '
                'installs and verifies instead of rebuilding (S13)' % _stash_key)

    # ---- DAY-0 RE-BASING: EXPLICIT, OFF BY DEFAULT, WITH A PRINTED ROW DIFF (M1b / A-F6) ---------
    facts['day0_rebase'] = _day0(ctx)

    # ---- install the board and its sidecars, together (the bake precedent) -----------------------
    if not ctx.opts.dry_run:
        _install_board(ctx, res)
    facts['installed'] = not ctx.opts.dry_run
    return facts


def _day0(ctx):
    """Day-0 re-basing. OFF unless the spec says otherwise AND names the owner word that says so.

    THE RULING, folded in verbatim from MODERNISATION_PROGRAMME M1b: "Day-0 re-basing becomes an
    explicit, owner-visible, off-by-default input with a mandatory printed diff of every moved row —
    a suite inheriting the capability without the judgement re-bases itself green on the first halt."

    THE LANDER DOES NOT COMPUTE DAY-0. It prints the diff between the standing reference and the new
    one the act's own emitter produced, and installs the new one only when the re-base is activated.
    Computing the day-0 law here would create a second implementation of it beside the byte-carried
    emitter — the mirrored-pair hazard M1b itself warns about.
    """
    d0 = ctx.spec.get('day0_rebase') or {'state': 'off'}
    state = str(d0.get('state', 'off')).lower()
    if state != 'on':
        ctx.log('day-0 re-base : OFF (default). No day-0 reference is regenerated by this landing.')
        return 'off'
    old_p, new_p = _p(ctx, d0['reference']), _p(ctx, d0['new_reference'])
    for p in (old_p, new_p):
        if not os.path.isfile(p):
            raise StepError('day-0 re-base is ACTIVATED and %s does not exist' % p)
    old_rows = {r['key']: r.get('printed') for r in json.load(open(old_p, encoding='utf-8'))['rows']}
    new_rows = {r['key']: r.get('printed') for r in json.load(open(new_p, encoding='utf-8'))['rows']}
    moved = [(k, old_rows.get(k), new_rows.get(k))
             for k in sorted(set(old_rows) | set(new_rows))
             if old_rows.get(k) != new_rows.get(k)]
    ctx.log('day-0 re-base : ACTIVATED by %r' % d0.get('activated_by'))
    ctx.log('   %s -> %s' % (d0['reference'], d0['new_reference']))
    ctx.log('   THE MANDATORY ROW DIFF — every moved row, printed, %d of %d:'
            % (len(moved), len(set(old_rows) | set(new_rows))))
    for k, a, b in moved:
        ctx.log('     %-34s %s -> %s' % (k, a, b))
    if not moved:
        raise StepError('day-0 re-base is ACTIVATED and NO row moves. An activated re-base that '
                        'changes nothing is a re-base nobody needed to authorise; refusing.')
    if not ctx.opts.dry_run:
        with open(new_p, 'rb') as s, open(old_p, 'wb') as d:
            d.write(s.read())
    return {'state': 'on', 'activated_by': d0.get('activated_by'), 'rows_moved': len(moved),
            'reference': d0['reference']}


def _install_board(ctx, res):
    """The board + BOTH sidecars + the generator-side copy, installed as ONE lockstep.

    `land_a_pins.py` (D8) moved four files here and named the reason: Guard 5 asserts the published
    copy, the bake moved the generator copy, and the sidecars are written BY the build rather than
    hand-composed. Installing three of the four is the shape of a landing that passes its own gates
    and fails somebody else's.
    """
    src_board, src_sc = res['board_path'], res.get('sidecar_path')
    if not src_sc or not os.path.isfile(src_sc):
        raise StepError('the build produced no .srcmd5 sidecar beside its board. The sidecar is '
                        'written BY the build; a hand-composed one is not the same artifact.')
    for dst in (_p(ctx, 'data', 'rl_build', 'rl_app_data.json'),
                _p(ctx, 'engine', 'rl_after', 'rl_app_data.json')):
        with open(src_board, 'rb') as s, open(dst, 'wb') as d:
            d.write(s.read())
        with open(src_sc, 'rb') as s, open(dst + '.srcmd5', 'wb') as d:
            d.write(s.read())
    ctx.log('installed     board + both sidecars + the generator copy (4 files, lockstep)')


# ================================================================================== STEP 2 — PINS
def pins(ctx):
    """`data/expected_boot.json` — the pins that move, computed from the tree, replaced surgically.

    Carried from `land_f5_pins.py` / `land_a_pins.py`, including the three assertions that make it a
    landing instrument rather than a JSON edit:

      * the published board, the generator copy and BOTH sidecars are proved coherent BEFORE the pin
        moves (and the sidecars are checked against the LIVE STORE, not against each other);
      * the replacement is textual and the old value must occur EXACTLY ONCE — json.load/json.dump
        never touch the file, so every note field, key order and byte of whitespace survives;
      * the set of fields that moved is asserted EQUAL to the declared set. Not a subset.
    """
    ctx.fault_point('pins')
    pin_path = _p(ctx, 'data', 'expected_boot.json')
    raw = open(pin_path, encoding='utf-8').read()
    before = json.loads(raw)

    pub = md5(_p(ctx, 'data', 'rl_build', 'rl_app_data.json'))
    gen = md5(_p(ctx, 'engine', 'rl_after', 'rl_app_data.json'))
    built = ctx.facts['build_proofs']['board_built']
    ctx.log('published board  %s' % pub)
    ctx.log('generator board  %s' % gen)
    if pub != built:
        raise StepError('the published board %s is not the board this landing built (%s)' % (pub, built))
    if gen != pub:
        raise StepError('the generator copy %s != the published copy %s' % (gen, pub))
    store_md5 = md5(_p(ctx, 'engine', 'rl_after', 'rl_model_data.json'))
    for rel in ('data/rl_build/rl_app_data.json.srcmd5', 'engine/rl_after/rl_app_data.json.srcmd5'):
        sc = json.load(open(_p(ctx, rel), encoding='utf-8'))
        if sc.get('own_md5') != pub or sc.get('source_md5') != store_md5:
            raise StepError('sidecar %s disagrees with the board it sits beside or with the live '
                            'store (own_md5=%s source_md5=%s; board=%s store=%s)'
                            % (rel, sc.get('own_md5'), sc.get('source_md5'), pub, store_md5))
    ctx.log('both sidecars agree with the board beside them and with the live store. OK.')

    declared = list((ctx.spec['identities'].get('moves') or ()))
    unmoved = list((ctx.spec['identities'].get('unmoved') or ()))
    writable = [k for k in declared if k in PIN_MEASURERS]
    for k in declared:
        if k in DELEGATED_PINS:
            ctx.log('delegated     %-20s is written by %s, not here' % (k, DELEGATED_PINS[k]))

    new_raw, moved_here = raw, []
    for k in writable:
        new_val = PIN_MEASURERS[k](ctx)
        old_val = before.get(k)
        ctx.log('COMPUTED from the tree (never typed): %-12s = %s' % (k, new_val))
        if old_val == new_val:
            raise StepError('%r is DECLARED MOVING and the tree says it did not move (still %s). '
                            'The prereg and the tree disagree; the tree wins and this halts.'
                            % (k, new_val))
        n = new_raw.count(str(old_val))
        ctx.log('  expected_boot %-12s %s -> %s   (old value occurs %d time(s))'
                % (k, str(old_val)[:12], str(new_val)[:12], n))
        if n != 1:
            raise StepError('the old %s value occurs %d times in expected_boot.json; refusing a '
                            'non-unique textual replacement' % (k, n))
        new_raw = new_raw.replace(str(old_val), str(new_val))
        moved_here.append(k)

    after = json.loads(new_raw)
    for k in unmoved:
        if k in PIN_MEASURERS and k in before:
            measured = PIN_MEASURERS[k](ctx)
            if str(measured) != str(before.get(k)):
                raise StepError('%r is declared UNMOVED and the tree measures %s against a pin of %s'
                                % (k, measured, before.get(k)))
    bad = [k for k in unmoved if before.get(k) != after.get(k)]
    if bad:
        raise StepError('these are declared unmoved and the pin file moved them: %s' % bad)
    moved = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    if moved != sorted(moved_here):
        raise StepError('expected exactly %s to move in expected_boot.json, got %s'
                        % (sorted(moved_here), moved))
    ctx.log('fields that moved in expected_boot.json: %s' % moved)
    ctx.log('must-not-move list: %d checked, 0 moved' % len(unmoved))

    if moved_here:
        rev = new_raw
        for k in moved_here:
            rev = rev.replace(str(after.get(k)), str(before.get(k)))
        if rev != raw:
            raise StepError('bytes beyond the declared pin values changed')
        ctx.log('byte check: the ONLY bytes that differ are the declared pin values.')
    else:
        ctx.log('NO PIN MOVES — this act is a declared no-op rehearsal; expected_boot is untouched.')

    if not ctx.opts.dry_run and moved_here:
        tmp = pin_path + '.landing_tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            fh.write(new_raw)
        os.replace(tmp, pin_path)
        back = json.load(open(pin_path, encoding='utf-8'))
        for k in moved_here:
            if back.get(k) != after.get(k):
                raise StepError('the %s pin did not take' % k)
        for k in unmoved:
            if back.get(k) != before.get(k):
                raise StepError('%r moved on re-read' % k)
        ctx.log('WRITTEN and re-read.')
    return {'moved': moved_here, 'board': pub, 'store': store_md5,
            'unmoved_checked': len(unmoved)}


# =============================================================================== STEP 3 — LINEAGE
def lineage(ctx):
    """The out-of-round history column and the append-only transition entry.

    Two writers of record, both carried:
      * `out_of_round_column.add_column` — the standing owner rule of 2026-07-28: whenever the board
        moves OUTSIDE a round, write a column at that point. It is also what keeps the movers lineage
        honest, because `ui/app/movers.js` requires the NEWEST STORED POINT to be the board the app
        is serving.
      * the append-only register in `data/release_lineage.json`, with the chain assertion in the form
        `append_f5_transition.py` proved correct after its first draft halted: the register records
        OUT-OF-ROUND transitions only, so a gap is legitimate when a SINGLE movers round report
        bridges BOTH legs (board AND store). A gap an independent record can close is a gap; one
        nothing can close is a broken chain, and this halts on it.

    THE IDENTITIES ARE MEASURED, NOT TYPED. `source` is re-hashed from the BASE COMMIT's tree via
    `git show`, `destination` from the live tree — which retires `lineage_measured.json` and the
    `measure_lineage.py` that had to be written for each act.
    """
    ctx.fault_point('lineage')
    spec = ctx.spec
    out = {'column': None, 'entry': None}
    board_moved = 'board' in (ctx.facts.get('pins') or {}).get('moved', [])

    # A ROUND (spec `round_act`) records numbered point N in the histories — the round's own point —
    # and earns neither an out-of-round column nor a lineage entry (the validator refuses both).
    if round_act_number(spec) is not None:
        if not board_moved:
            raise StepError('a round that does not move the board has nothing to record')
        out['round_point'] = _round_point(ctx, round_act_number(spec))
        ctx.log('no column and no lineage entry: a round is IN round (R23 ERRATUM E5); the next '
                'out-of-round act is bridged by this round\'s movers report.')
        return out

    if spec.get('column') and board_moved:
        out['column'] = _column(ctx)
    elif spec.get('column'):
        raise StepError('a column is declared and the board did not move out of round. A column '
                        'marks a point in the histories; there is no point to mark.')
    else:
        ctx.log('no column declared%s' % ('' if not board_moved else
                                          ' — and the board MOVED, which the spec validator refuses'))

    if spec.get('lineage') and board_moved:
        out['entry'] = _append_transition(ctx)
    else:
        ctx.log('no lineage entry owed (board unmoved out of round).')
    return out


def _column(ctx):
    col = ctx.spec['column']
    ooc = _load(ctx, 'out_of_round_column', 'engine/rl_after/ingestion/out_of_round_column.py')
    bp = _p(ctx, 'data', 'rl_build', 'rl_app_data.json')
    board_md5 = md5(bp)
    board = json.load(open(bp, encoding='utf-8'))
    ev = ooc.add_column(ctx.root, column_id=col['id'], label=col['label'],
                        after_round=int(col['after_round']), board=board, board_md5=board_md5,
                        dry_run=ctx.opts.dry_run, registered_at=col.get('registered_at')
                        or ctx.spec.get('date'))
    ctx.log('column        %s registered (dry_run=%s)' % (col['id'], ctx.opts.dry_run))
    if not ctx.opts.dry_run:
        vh = json.load(open(_p(ctx, 'engine/rl_after/ingestion/value_history.json'), encoding='utf-8'))
        pts = ooc.selectable_points(vh)
        last = pts[-1]
        if last['id'] != col['id']:
            raise StepError('the newest stored point is %r, not this column. The movers lineage '
                            'would not name the board the app is serving.' % last['id'])
        if last['board'] != board_md5:
            raise StepError('the newest stored point names board %s, not the live board %s'
                            % (last['board'], board_md5))
        ctx.log('ASSERTED: the newest stored point is this column, naming the live board %s' % board_md5)
    return {'id': col['id'], 'board': board_md5, 'event': ev.get('id') if isinstance(ev, dict) else None}


def _round_point(ctx, rnd):
    """Record ROUND `rnd` in the three histories from the board this landing built — the same writer
    the armed advance uses (round_history.update_histories, append-only, never overwriting a recorded
    point). Asserted: point `rnd` is then the NEWEST stored point, so the movers lineage names the board
    the app serves (the ONE ASSERT; the round's own point carries its board in its report)."""
    rh = _load(ctx, 'round_history', 'engine/rl_after/ingestion/round_history.py')
    ooc = _load(ctx, 'out_of_round_column', 'engine/rl_after/ingestion/out_of_round_column.py')
    ing = _p(ctx, 'engine', 'rl_after', 'ingestion')
    season = int(json.load(open(_p(ctx, SEASON_STATE_REL), encoding='utf-8'))['season_year'])
    board = json.load(open(_p(ctx, 'data', 'rl_build', 'rl_app_data.json'), encoding='utf-8'))
    hists, paths = {}, {}
    for name, kind, _f in rh.HISTORIES:
        paths[name] = os.path.join(ing, '%s_history.json' % name)
        hists[name] = rh.load_history(paths[name], kind, season)
        if int(hists[name].get('season', season)) != season:
            raise StepError('%s is the %s record; round %d is season %d'
                            % (os.path.basename(paths[name]), hists[name].get('season'), rnd, season))
        if rnd in rh.rounds_recorded(hists[name]):
            raise StepError('%s already records round %d — a round is recorded once'
                            % (os.path.basename(paths[name]), rnd))
    hists = rh.update_histories(hists, season=season, round_n=rnd, prev_board=None, new_board=board)
    if not ctx.opts.dry_run:
        for name, _k, _f in rh.HISTORIES:
            rh.save_history(paths[name], hists[name])
    pts = ooc.selectable_points(hists['value'])
    if not pts or pts[-1]['id'] != str(rnd):
        raise StepError('after recording round %d the newest stored point is %r, not the round'
                        % (rnd, pts[-1]['id'] if pts else None))
    ctx.log('round point   %d recorded in the value / rank / positional-rank histories (%d players); '
            'it is the newest stored point, after %s' % (rnd, len(rh.board_metrics(board)),
                                                         pts[-2]['id'] if len(pts) > 1 else '(none)'))
    return {'round': rnd, 'players': len(rh.board_metrics(board)),
            'previous_point': pts[-2]['id'] if len(pts) > 1 else None}


def _round_report(ctx):
    """THE ROUND'S WEEKLY MOVERS REPORT, written by the act that lands the round (P2-1; the round
    counterpart of writer 4c). round_movers builds it exactly as the round lane's finaliser does —
    from the stored points (the point before round N, and N), with the played scores from the round's
    resolved list — and writes movers_R<N>.json/.csv and the bundle entry (accumulate_bundle, which
    refuses a conflicting identity). The scores are RECONCILED against the act's own edits first:
    every listed player's games moved by exactly one and, where the average moved, it moved by
    exactly his score. The participation follows scores/fixtures.json (no entry: every club played).
    """
    rnd = round_act_number(ctx.spec)
    ra = ctx.spec['round_act']
    rm = _load(ctx, 'round_movers', 'engine/rl_after/ingestion/round_movers.py')
    season = int(json.load(open(_p(ctx, SEASON_STATE_REL), encoding='utf-8'))['season_year'])
    res = json.load(open(_p(ctx, ra['resolved']), encoding='utf-8'))
    if int(res.get('season')) != season or int(res.get('feed_round')) != rnd:
        raise StepError('%s is season %s round %s; this act lands season %d round %d'
                        % (ra['resolved'], res.get('season'), res.get('feed_round'), season, rnd))
    played = {p['key']: p['score'] for p in res['players']}
    ed = {}
    for e in (ctx.spec.get('edit') or {}).get('store') or ():
        ed[(e.get('key'), e.get('field'))] = e
    gk, ak = 'scoring[%d].games' % season, 'scoring[%d].avg' % season
    bad = []
    for k, sc in sorted(played.items()):
        g = ed.get((k, gk))
        if not g or int(g['new']) != int(g['old']) + 1:
            bad.append('%s: no games +1 edit' % k)
            continue
        a = ed.get((k, ak))
        if a is not None and abs(g['new'] * a['new'] - g['old'] * a['old'] - float(sc)) > 0.6:
            bad.append('%s: the average moved by %.2f, not by his score %s'
                       % (k, g['new'] * a['new'] - g['old'] * a['old'], sc))
    extra = sorted(k for (k, f) in ed if f == gk and k not in played)
    if extra:
        bad.append('games edited for players not in the resolved list: %s' % extra[:8])
    if bad:
        raise StepError('THE ROUND\'S SCORES DO NOT RECONCILE WITH THE EDITS THAT APPLIED THEM:\n  %s'
                        % '\n  '.join(bad[:12]))
    store_before = (ctx.snapshot.identities() or {}).get(STORE_REL)
    boot = json.load(open(_p(ctx, 'data', 'expected_boot.json'), encoding='utf-8'))
    evidence = {'store_md5_before': store_before, 'store_md5_after': boot['store'],
                'board_md5_before': ctx.facts['base']['expected_boot']['board'],
                'board_md5_after': boot['board'],
                'txn_id': 'txn_ingest_%d_r%d' % (season, rnd)}
    if evidence['store_md5_after'] != md5(_p(ctx, STORE_REL)) or \
            evidence['board_md5_after'] != md5(_p(ctx, 'data', 'rl_build', 'rl_app_data.json')):
        raise StepError('expected_boot does not name the live store/board; the report would not either')
    ctx.log('WRITER 4r/8: the round\'s weekly movers report (round_movers.build_report, compared from '
            'the point before round %d)' % rnd)
    try:
        rep = rm.build_report(ctx.root, rnd, played=played, evidence=evidence,
                              generated_at=ctx.spec.get('date'),
                              from_point=rm.previous_point(ctx.root, rnd))
    except Exception as _e:                                    # noqa: BLE001 - reported, not swallowed
        raise StepError('the round report could not be built: %s: %s' % (type(_e).__name__, _e))
    if rep['views']['played_count'] != len(played):
        raise StepError('%d players are listed but the report marks %d played'
                        % (len(played), rep['views']['played_count']))
    conflict, why = rm.movers_conflict(ctx.root, rnd, rep)
    if conflict:
        raise StepError('the round report conflicts with one already recorded: %s' % why)
    if not ctx.opts.dry_run:
        jp = rm.write_report_json(ctx.root, rnd, rep)
        cp = rm.write_report_csv(ctx.root, rnd, rep)
        br = rm.accumulate_bundle(_p(ctx, 'ui', 'data', 'movers.js'), rep, repo_root=ctx.root)
        if br.get('overwrite_conflict') or not br.get('wrote'):
            raise StepError('the movers bundle refused round %d: %s' % (rnd, br))
        ctx.log('  %s, %s and the bundle entry written' % (os.path.relpath(jp, ctx.root),
                                                           os.path.basename(cp)))
    ctx.log('  round %d: %d players, %d played, %d DNP, %d unrecorded; from %s (board %s) to board %s'
            % (rnd, rep['player_count'], rep['views']['played_count'], rep['views']['dnp_count'],
               rep['views']['unrecorded_count'], rep['previous_round'],
               str(evidence['board_md5_before'])[:8], str(evidence['board_md5_after'])[:8]))
    return {'round': rnd, 'player_count': rep['player_count'],
            'played': rep['views']['played_count'], 'dnp': rep['views']['dnp_count'],
            'previous_round': rep['previous_round']}


def _git_show_md5(ctx, commit, rel):
    p = subprocess.run(['git', 'show', '%s:%s' % (commit, rel)], cwd=ctx.root,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise StepError('cannot read %s at %s: %s' % (rel, commit, p.stderr.decode()[-300:]))
    return hashlib.md5(p.stdout).hexdigest()


def _measure_sides(ctx):
    """source = the base commit's tree, destination = the live tree. Both re-hashed, never typed."""
    base = ctx.facts['base']['commit']
    files = {'board': 'data/rl_build/rl_app_data.json',
             'store': 'engine/rl_after/rl_model_data.json',
             'engine_head': 'engine/rl_after/_merged_recover.py',
             'rl_model': 'engine/rl_after/rl_model.py',
             'v0surf': 'data/v0surf.pkl'}
    src = {k: _git_show_md5(ctx, base, rel) for k, rel in files.items()}
    dst = {k: md5(_p(ctx, rel)) for k, rel in files.items()}
    boot_before = ctx.facts['base']['expected_boot']
    boot_after = json.load(open(_p(ctx, 'data', 'expected_boot.json'), encoding='utf-8'))
    # register is HISTORICAL since 2026-10-14 (the LTI register is retired, the file deleted): carried
    # from each side's expected_boot like balanced_board_md5, never re-hashed from a file.
    for k in ('config', 'fv', 'balanced_board_md5', 'register', 'as_of_round', 'release_version'):
        src[k] = boot_before.get(k)
        dst[k] = boot_after.get(k)
    # The measured side is cross-checked against THAT TREE'S OWN manifest, exactly as the per-act
    # measure_lineage.py did. A side that disagrees with its own manifest is not a side.
    for k in ('board', 'store', 'engine_head', 'rl_model'):
        if boot_before.get(k) is not None and boot_before[k] != src[k]:
            raise StepError('base-commit %s (%s) disagrees with that tree\'s expected_boot (%s)'
                            % (k, src[k], boot_before[k]))
        if boot_after.get(k) is not None and boot_after[k] != dst[k]:
            raise StepError('live %s (%s) disagrees with the landed expected_boot (%s)'
                            % (k, dst[k], boot_after[k]))
    moved = sorted(k for k in src if src[k] != dst[k])
    unchanged = sorted(k for k in src if src[k] == dst[k])
    return src, dst, moved, unchanged


def _append_transition(ctx):
    lin = ctx.spec['lineage']
    path = _p(ctx, 'data', 'release_lineage.json')
    raw = open(path, 'rb').read()
    doc = json.loads(raw)
    if json.dumps(doc, indent=1).encode() != raw:
        raise StepError('release_lineage.json does not round-trip at indent=1; refusing to reformat it')
    base_balanced, base_version = doc.get('balanced_board_md5'), doc.get('release_version')
    reg = doc.get('release_transition_register')
    if not isinstance(reg, list):
        raise StepError('release_transition_register missing or not a list')
    before_blob = json.dumps(reg)

    src, dst, moved, unchanged = _measure_sides(ctx)
    boundary = lin.get('boundary') or [str(json.load(open(_p(ctx, 'data', 'expected_boot.json'),
                                                          encoding='utf-8')).get('as_of_round')),
                                       (ctx.spec.get('column') or {}).get('id')]
    for e in reg:
        if isinstance(e, dict) and (e.get('applies_to') or {}).get('boundary') == boundary:
            ctx.log('lineage entry for boundary %r already present — no-op' % boundary)
            return {'boundary': boundary, 'appended': False}
    for e in [doc.get('release_transition') or {}] + [x for x in reg if isinstance(x, dict)]:
        if (e.get('destination') or {}).get('board') == dst['board']:
            raise StepError('an existing record already declares destination.board %s (ruling %r)'
                            % (dst['board'], e.get('owner_ruling_id')))

    # ---- THE CHAIN, asserted in the form that is TRUE ------------------------------------------
    prev = (reg[-1].get('destination') or {}) if reg else {}
    tail_board, tail_store = str(prev.get('board')), str(prev.get('store'))
    # A STORE-ONLY TRANSITION'S TAIL (2026-08-28, caught by the edit-verb selftest the first time a
    # landing followed an ownership apply): the #283 lane's entries carry NO destination.board —
    # DELIBERATELY and load-bearing (a board key would make the pointer note supersede the real
    # board-boundary record in round_movers.model_changes). The entry still RECORDS the board, as
    # the invariant it actually is: `invariants.board_unmoved_by_transition`. The chain law reads
    # the tail's board from that declared field — never inferred, never skipped; a tail carrying
    # NEITHER field still halts below.
    if prev.get('board') is None and reg:
        _inv_board = ((reg[-1].get('invariants') or {}).get('board_unmoved_by_transition'))
        if _inv_board:
            tail_board = str(_inv_board)
            ctx.log('chain: the tail is a store-only transition (no destination.board by design); '
                    'its board read from invariants.board_unmoved_by_transition = %s' % tail_board[:12])
    if (tail_board, tail_store) == (src['board'], src['store']):
        ctx.log('chain OK: register tail destination == this entry\'s source on board and store')
        bridge = None
    else:
        mv = _p(ctx, 'ui', 'data', 'movers.js')
        txt = open(mv, encoding='utf-8').read()
        b = json.loads(txt[txt.index('{'):txt.rindex('}') + 1])
        bridge = next((r for r in sorted(b.get('reports', {}), key=int)
                       if b['reports'][r].get('board_md5_before') == tail_board
                       and b['reports'][r].get('board_md5_after') == src['board']
                       and b['reports'][r].get('source_store_md5_before') == tail_store
                       and b['reports'][r].get('source_store_md5_after') == src['store']), None)
        if bridge is None:
            raise StepError(
                'register tail destination (board %s / store %s) != this entry\'s source (board %s / '
                'store %s), and NO SINGLE movers round report bridges BOTH legs. That is a broken '
                'chain, not a gap.' % (tail_board, tail_store, src['board'], src['store']))
        ctx.log('chain GAP, CLOSED BY EVIDENCE — bridged by the ROUND %s advance (board %s -> %s, '
                'store %s -> %s)' % (bridge, tail_board[:8], src['board'][:8], tail_store[:8],
                                     src['store'][:8]))

    keys = ('release_version', 'board', 'store', 'rl_model', 'engine_head', 'fv', 'config',
            'register', 'balanced_board_md5', 'v0surf', 'as_of_round')
    entry = {
        '_doc': lin['doc'],
        'kind': lin.get('kind', 'movers_release_transition'),
        'schema_version': 2,
        'owner_approved': True,
        'owner_ruling_id': lin['owner_ruling_id'],
        'owner_ruling': lin['owner_ruling'],
        'authority': lin['authority'],
        'applies_to': {'bundle': lin.get('bundle', 'ui/data/movers.js'), 'boundary': boundary},
        'source': {k: src.get(k) for k in keys},
        'destination': {k: dst.get(k) for k in keys},
        'moved_by_transition': moved,
        'unchanged_across_transition': unchanged,
        'invariants': lin.get('invariants') or {},
        '_measured_note': (
            'moved/unchanged are MEASURED by tools/landing (steps._measure_sides), not asserted: '
            'every `source` identity is re-hashed from the committed tree at %s via git show, every '
            '`destination` identity from the live tree, and each side is cross-checked against THAT '
            'TREE\'S OWN data/expected_boot.json before the entry is composed.' % ctx.facts['base']['commit'][:7]),
    }
    if bridge:
        entry['_chain_note'] = (
            'This entry\'s source board %s is not the register tail\'s destination %s. The gap is a '
            'ROUND ADVANCE, which moves the board legitimately and gets no register entry because '
            'this register records OUT-OF-ROUND transitions only. It is closed by an independent '
            'record: ui/data/movers.js\'s round %s report carries board_md5_before/after and '
            'source_store_md5_before/after naming exactly both legs.' % (src['board'], tail_board, bridge))

    reg.append(entry)
    if json.dumps(reg[:-1]) != before_blob:
        raise StepError('a prior register entry changed; append-only violated')
    if doc.get('balanced_board_md5') != base_balanced or doc.get('release_version') != base_version:
        raise StepError('release_lineage top-level present-lens baseline moved — it must never move')
    ctx.log('append-only OK: %d prior entries byte-verbatim; top-level baseline %s / %s UNMOVED'
            % (len(reg) - 1, base_balanced, base_version))
    ctx.log('MOVED by this transition: %s (of %d identities)' % (moved, len(moved) + len(unchanged)))

    if not ctx.opts.dry_run:
        out = json.dumps(doc, indent=1).encode()
        open(path, 'wb').write(out)
        back = open(path, 'rb').read()
        d2 = json.loads(back)
        if json.dumps(d2, indent=1).encode() != back:
            raise StepError('the written lineage file does not round-trip at indent=1')
        if json.dumps(d2['release_transition_register'][:-1]) != before_blob:
            raise StepError('re-read shows a prior entry changed')
        ctx.log('re-read OK: round-trips at indent=1; prior entries still byte-verbatim.')
    # THE TWO SIDES ARE REPORTED, NOT JUST WRITTEN. They were already measured (`_measure_sides`) and
    # already in the entry; putting them on the step's facts is what lets a self-test case assert the
    # SHAPE of a transition from the machine-readable report rather than by re-parsing the carrier —
    # and for the edit verb it is the whole proof: source measured at the base commit is the PRE-edit
    # store, destination measured live is the POST-edit store, so the entry STRADDLES the edit.
    return {'boundary': boundary, 'appended': True, 'moved': moved, 'entries': len(reg),
            'bridged_by_round': bridge, 'source': entry['source'], 'destination': entry['destination']}


# ============================================================================== STEP 4 — CONTRACT
def contract(ctx):
    """`data/release_contract.json` through its writers of record, then the seal check.

    Carried from `land_f5_contract.py` / `land_br_contract.py`. Two writers, in order:
      1. `release_contract.restamp_dynamic(root, as_of_round, store, board, season_state)` — the SAME
         call `staged_apply.py` and `ownership_store_apply.py` make.
      2. the BAKE-LANE identities restamp_dynamic will not touch (config_sha256 / engine_head /
         rl_model / fv), each RE-MEASURED from the checkout and asserted against the accepted
         manifest BEFORE anything is written.

    The seal is asserted self-consistent BEFORE the act as well as after: a contract that does not
    verify going in cannot be shown to have been changed only as declared.
    """
    ctx.fault_point('contract')
    RCT = _load(ctx, 'release_contract', 'release_contract.py')
    cp = _p(ctx, 'data', 'release_contract.json')
    raw = open(cp, 'rb').read()
    rc = json.loads(raw)
    body = json.dumps(rc, indent=2).encode()
    if raw != body and raw != body + b'\n':
        raise StepError('release_contract.json does not round-trip at indent=2; refusing to reformat it')
    if rc['contract_sha256'] != RCT.contract_hash(rc):
        raise StepError('the contract seal is not self-consistent BEFORE this act')
    ctx.log('contract seal self-consistent before the act: %s' % rc['contract_sha256'][:12])

    boot = json.load(open(_p(ctx, 'data', 'expected_boot.json'), encoding='utf-8'))
    measured = {k: PIN_MEASURERS[k](ctx) for k in ('config', 'engine_head', 'rl_model', 'fv')}
    store_md5 = PIN_MEASURERS['store'](ctx)
    board_md5 = PIN_MEASURERS['board'](ctx)
    for k, v in list(measured.items()) + [('store', store_md5), ('board', board_md5)]:
        if boot.get(k) != v:
            raise StepError('manifest and tree disagree on %s: tree %s, expected_boot %s'
                            % (k, v, boot.get(k)))
        ctx.log('  %-12s %s   == expected_boot' % (k, v))

    before = {'config_sha256': rc['config_sha256'], 'as_of_round': rc['as_of_round'],
              'contract_sha256': rc['contract_sha256'],
              **{'identities.' + k: v for k, v in rc['identities'].items()}}
    ss = json.load(open(_p(ctx, 'data', 'season_state.json'), encoding='utf-8'))
    as_of = int(boot['as_of_round'])
    ctx.log('WRITER 1: release_contract.restamp_dynamic(root, as_of_round=%d, store, board, '
            'season_state)' % as_of)
    if ctx.opts.dry_run:
        ctx.log('   --dry-run: not called.')
    else:
        seal = RCT.restamp_dynamic(ctx.root, as_of, store_md5, board_md5, ss)
        ctx.log('   restamp_dynamic returned seal %s' % str(seal)[:12])
        rc = json.loads(open(cp, 'rb').read())

    # WRITER 2 IS NOW release_contract.restamp_bake_identities (shrink S6, 2026-08-30). It used to be
    # written out here, inline, which made this transaction the ONLY way to restamp a contract's
    # bake-lane identities — so a dial flip committed by hand had to do it by hand, and the ORDER 49
    # flip got it wrong (the identities and the self-hash were two of five stamps left behind, each
    # found by a gate rather than by noticing). The same function now serves this step and
    # `tools/restamp`: one place where these four fields are written, one definition of what may
    # move while they are, and the trailing-newline preservation that makes a no-op landing
    # genuinely byte-exact lives with the write instead of beside it.
    ctx.log('WRITER 2: the bake-lane identities restamp_dynamic does not touch '
            '(release_contract.restamp_bake_identities — shared with tools/restamp)')
    try:
        rep = RCT.restamp_bake_identities(ctx.root, measured,
                                          frozen_extra=ctx.spec.get('contract_frozen_extra') or (),
                                          dry_run=bool(ctx.opts.dry_run))
    except AssertionError as exc:
        # the shared writer speaks AssertionError; inside the transaction every refusal must be a
        # StepError so the abort ladder names the failed step and restores the carriers.
        raise StepError('the bake-lane contract restamp refused: %s' % exc)
    for field, was, now in rep['moved']:
        ctx.log('  contract %-24s %s -> %s' % (field, str(was)[:12], str(now)[:12]))
    ctx.log('  contract_sha256             %s -> %s' % (rep['seal_before'][:12], rep['seal_after'][:12]))
    ctx.log('  frozen fields asserted unmoved: %d checked, 0 moved' % rep['frozen_checked'])

    out = {'seal_before': before['contract_sha256'], 'seal_after': rep['seal_after'],
           'trailing_newline_in_committed_file': rep['trailing_newline_in_committed_file']}
    if not ctx.opts.dry_run:
        rc2 = json.load(open(cp, encoding='utf-8'))
        if rc2['identities']['store'] != boot['store'] or rc2['identities']['board'] != boot['board']:
            raise StepError('the contract store/board pins do not name the live tree')
        if int(rc2['as_of_round']) != as_of:
            raise StepError('the contract must name round %d — the round expected_boot names. A '
                            'lever landing HOLDS the round it found; a round advance has already '
                            'moved it, and either way the contract follows the manifest, never the '
                            'other way about.' % as_of)
        rcc, cout = ctx.run(['python3', 'release_contract.py', 'check'])
        if rcc != 0 or 'PASS' not in cout:
            raise StepError('release_contract.py check did not PASS after the restamp:\n%s' % cout[-1500:])
        ctx.log('RE-STAMPED, re-read, and release_contract.py check PASSES.')
        out['check'] = 'PASS'
    return out


# ==================================================================================== STEP 6 — UI
def _js_obj(path):
    """The payload of a `window.__X__ = {...}` bundle, read the way the r14 gate reads it.

    Deliberately the SAME crude slice `test_movers_transition._loadjs` uses — first `{` to last `}`.
    A different parser here could accept a file the gate rejects, and the whole point of asserting
    the gate's predicates in this step is that they ARE the gate's predicates, not near neighbours.
    """
    with open(path, encoding='utf-8') as fh:
        t = fh.read()
    return json.loads(t[t.index('{'):t.rindex('}') + 1])


def _mirror_register(path):
    """The mirror's `release_transition_register`."""
    return _js_obj(path).get('release_transition_register')


def _lines_with(out, *needles):
    """The child's own verdict lines, SELECTED BY NAME rather than by position.

    Writers 3 and 4 log `splitlines()[-1]`, which is the writer's verdict only while the writer's
    verdict happens to be the last thing written. `ingest_inputs.py` emitted a DeprecationWarning on
    3.12 (`datetime.utcnow`) AFTER its summary, so the tail read `drift guard: return
    datetime.datetime.utcnow()...` — a log line that names no verdict at all, in the transcript a
    landing is judged from. Naming the line we want cannot drift that way.

    THAT PARTICULAR WARNING IS GONE — v827 removed the wall clock from both bundles and with it the
    `datetime` import — and this helper stays, because the lesson was never about `utcnow`: a child's
    last line is not its verdict, and the next child to print something after its summary would put
    the defect back for free.
    """
    return [ln.strip() for ln in out.strip().splitlines()
            if any(n in ln for n in needles)]


def _own_stamp(path):
    """The ownership mirror's `stamp` — the block `ui/app/ownership.js:pin()` authenticates.

    Read through the SAME crude slice the rest of this module uses, and fail-soft to `{}`: a mirror
    the browser cannot parse is a mirror the browser refuses, and the predicate below must report
    that as a refusal rather than dying with a traceback that names no file.
    """
    try:
        return _js_obj(path).get('stamp') or {}
    except (OSError, ValueError):
        return {}


def _cv_stamp(path):
    """The picks bundle's `stamp` — the block `ui/app/club_totals.js:pin()` authenticates (v827).

    Same crude slice and the same fail-soft rule as `_own_stamp`, for the same reason: a bundle the
    browser cannot parse is a bundle the browser refuses, and writer 6's predicate must report that
    as a refusal rather than as a traceback.
    """
    try:
        return _js_obj(path).get('stamp') or {}
    except (OSError, ValueError):
        return {}


def _do_stamp(path):
    """The draft outcome record's `stamp` — the block `ui/app/draftday.js:pin()` authenticates.

    Same crude slice and the same fail-soft rule as `_own_stamp` and `_cv_stamp`, for the same
    reason: a bundle the browser cannot parse is a bundle the browser refuses, and writer 7's
    predicate must report that as a refusal rather than as a traceback. `_js_obj` reads the object
    after the first `=`, which is what this file is — one `window.__DRAFT_OUTCOMES__ = {...};`.
    """
    try:
        return _js_obj(path).get('stamp') or {}
    except (OSError, ValueError):
        return {}


def ui(ctx):
    """ALL SEVEN UI writers. The thrice-proven trap, now code — and it keeps proving there is one more.

    THE CLASS, CLOSED ONE CARRIER AT A TIME: the UI bundles this estate ships are all written in this
    transaction now — `board_view_working.js` and `board_view_public.js` (writers 1-2),
    `movers_transition.js` (writer 3, the lineage's mirror), `movers.js` (writer 4, the blocks DERIVED
    from that mirror), `ownership.js` (writer 5, the store's ownership mirror),
    `club_valuation.js` (writer 6, the owner's PICK LOCATIONS priced off the engine's curve) and
    `draft_outcomes.js` (writer 7, the draft-day career record). Six of the seven were found the same
    way: a landing moved a record or an identity, shipped a reader that could not see it, and a
    standing gate said so.

    THE SEVENTH IS THE FIRST ONE WIRED BEFORE IT BROKE, which is the only thing about it worth
    noting. `ui/data_aux/draft_outcomes.js` carries a career fact per national-draft selection, and a
    career GROWS — so every round advance and every store edit legitimately moves it, faster than any
    bundle above it. Its reader pins it to the store it was generated from, so the failure would have
    been a dark tab rather than a wrong number; the tab shipped and this writer shipped in the same
    act. The habit it comes from is expensive: the v0 sidecar had no writer of record, the Finals
    Week 1 store edit staled it, and every player card lost its entry price for a day (2026-08-30).
    Writers 5 and 6 were each wired AFTER a stale bundle had already shipped. This one is not.

    THE FIFTH TIME, AND THE ONE THAT SAID IT OUT LOUD. Writer 5's own note below records that "closed
    by exhaustion" was wrong once; it was wrong twice. `ui/data/club_valuation.js` is the picks
    bundle, and on 2026-08-21 it was found carrying board a05fe951 / store cc02567f (R22) while the
    tree stood on b3e8da99 / b745002e (R23) — and it was WORSE than the mirror's case, because the
    mirror at least refuses when its pin does not match. This bundle had no reader-side guard at all:
    the pocket and club pages showed R22-board pick VALUES, silently. The owner's word that night is
    why it is closed here rather than queued: "It is essential that the UI displays the correct player
    locations and pick locations. I supplied them recently for that purpose!" Register v827 carries
    both halves — `MD.clubTotals.pin()` (the reader's refusal) and this writer (so the refusal never
    has to fire on a landed tree).

    AND WHY IT COULD NOT HAVE BEEN WIRED EARLIER, WHICH IS THE INTERESTING HALF. Writer 5's fence note
    says of this bundle "a wall-clock bundle that is not a carrier and could not be proved
    byte-exact", and that was true: its stamp carried a `generated` ISO timestamp, so an abort could
    never prove the restore byte-exact and a drift guard could never be an equality. v827 dropped that
    field — the stamp's identity fields (board/store/engine/asOfRound/tag + the two curve md5s) carry
    every scrap of provenance a reader needs, and the one reader that read the clock wanted provenance
    anyway. The FULL ingest is byte-stable across two runs as a result, which is what let this file
    become a carrier and this writer exist.

    THE FOURTH TIME, AND WHY THE "CLOSED BY EXHAUSTION" LINE THAT USED TO STAND HERE WAS WRONG. This
    docstring said in as many words "There is no fifth bundle behind them." There was.
    `ui/data/ownership.js` is a MIRROR of the store's `affl_team`, and it carries the board + store
    identity it was generated from because `ui/app/ownership.js:pin()` REFUSES a mirror whose pin does
    not match the loaded app — the #232 hole, closed by #283. So the failure mode is not a wrong club
    on the board; it is the LIVE OWNERSHIP LANE SWITCHED OFF, and nothing renders an error. Measured
    on 2026-08-21: the tree stood on board b3e8da99 / store b745002e (R23) while the shipped mirror
    still carried a05fe951 / cc02567f (R22) — the R23 advance moved the store and no writer moved the
    mirror. `ui/tests/ownership_sidecar.test.js` was 22/35, `ownership_single_source` 15/17, and all
    of it was one stale stamp. Exhaustion is not a proof; enumeration against the carrier set is, and
    carriers.py now names this file's writer of record.

    `ui/tools/extract_board_view.py` REGENERATES the bundle from the board and DROPS `stamp.release`;
    only `round_movers.inject_release_contract` puts it back. Running the first without the second
    leaves the html app with no release block — a failure this tree has caught THREE times
    (landing_tail 02a_*.txt, 28_reinject_release_contract.txt, and d8_restamp.py §3, which runs them
    as a pair for exactly this reason). Every landing since has carried a hand-written script whose
    docstring explains the trap. This function is that docstring, executable.

    WRITER 3 — SUPERVISOR RULING, 2026-08-21, on finding F-9:

        "A landing that moves the lineage record moves its mirror in the same transaction — the
         projector ui/tools/generate_movers_transition.py becomes the lever landing's third UI
         writer, and ui/data/movers_transition.js's writer-of-record entry in carriers.py names the
         lever landing alongside round_movers (2b inherits, no conflict: same projector, same law).
         This is the T7 both-writers law completing itself: the trap was thrice-proven for two
         writers and today proved there was a third. Option 2 is rejected in the ruling's own words —
         a board whose reader cannot see the transition that produced it; option 3 spends the owner's
         given word on a dependency it does not need."

    HOW IT WAS FOUND, because the shape of the defect is the argument for the fix. Step 3 appends to
    `data/release_lineage.json`'s `release_transition_register`; `ui/data/movers_transition.js` is the
    mirror a standing gate asserts EQUAL to it; and no lever landing wrote the mirror, because
    `carriers.py` named its writer of record as the 2b round lander, WHICH IS NOT BUILT. So every
    lever landing that registered an out-of-round column red its own `gates` step by construction:
    on 2026-08-21 the record went 12 entries -> 13 while the mirror stayed at 12, and
    `oneliner_r14_restore` failed on exactly that inequality. The landing was writing a record its
    own reader could never see.

    IT IS AUTHORLESS AND IT IS SELF-VERIFYING. The projector is a MECHANICAL SERIALIZATION of the
    lineage carrying, in its own charter's words, "ZERO authorship" — so running it can only make the
    mirror equal the record, never assert anything of its own. It runs UNCONDITIONALLY: a projection
    of a record that did not move produces a byte-identical file and no carrier movement, so there is
    no branch to get wrong, and pre-existing drift is repaired rather than carried. Then its own
    `--check` drift guard is run, and the r14 predicate — mirror register == lineage register — is
    asserted here, on the two files, BEFORE the gate that will assert it again. THE GATE NOW PASSES
    ON TRUE EQUALITY, NOT ON SCOPING.

    The identity is then read back OUT of the html bundle — the page's own embedded stamp — because
    a bundle that was regenerated but not re-stamped renders perfectly and says nothing true.
    """
    ctx.fault_point('ui')
    bundle = _p(ctx, 'ui', 'data', 'board_view_working.js')
    public = _p(ctx, 'ui', 'data', 'board_view_public.js')
    boot = json.load(open(_p(ctx, 'data', 'expected_boot.json'), encoding='utf-8'))

    def has_release(p):
        return '"release"' in open(p, encoding='utf-8').read()

    mirror = _p(ctx, 'ui', 'data', 'movers_transition.js')
    movers = _p(ctx, 'ui', 'data', 'movers.js')
    own = _p(ctx, 'ui', 'data', 'ownership.js')
    clubval = _p(ctx, 'ui', 'data', 'club_valuation.js')
    draftout = _p(ctx, 'ui', 'data_aux', 'draft_outcomes.js')
    ctx.log('BEFORE  working %s  release-block=%s' % (md5(bundle), has_release(bundle)))
    ctx.log('BEFORE  public  %s  release-block=%s' % (md5(public), has_release(public)))
    ctx.log('BEFORE  mirror  %s  register=%d entr(ies)'
            % (md5(mirror), len(_mirror_register(mirror) or [])))
    ctx.log('BEFORE  movers  %s  model_changes=%d boundar(ies)'
            % (md5(movers), len(_js_obj(movers).get('model_changes') or [])))
    ctx.log('BEFORE  owners %s  pinned board=%s store=%s'
            % (md5(own), _own_stamp(own).get('board', '?')[:8],
               _own_stamp(own).get('generatedFromStore', '?')[:8]))
    ctx.log('BEFORE  picks  %s  stamped board=%s store=%s R%s'
            % (md5(clubval), str(_cv_stamp(clubval).get('board', '?'))[:8],
               str(_cv_stamp(clubval).get('store', '?'))[:8],
               _cv_stamp(clubval).get('asOfRound', '?')))
    ctx.log('BEFORE  draft  %s  stamped store=%s'
            % (md5(draftout), str(_do_stamp(draftout).get('store', '?'))[:8]))
    if ctx.opts.dry_run:
        ctx.log('--dry-run: none of the seven writers is run.')
        return {'writers': 0, 'dry_run': True}

    # ---- WRITER 0 (conditional): THE v0 SIDECAR, AHEAD OF THE JOIN THAT READS IT (2026-11-06) -------
    # Writer 1 JOINS ui/data_aux/v0.js into the public bundle and publishes an entry price only when
    # the sidecar's entry-inputs signature (ui/tools/v0_identity.py) equals the landed store's. Writer
    # 8 regenerates the sidecar LAST, for the fail-fast reason it states — which is correct on every
    # act that leaves the entry inputs alone (a round advance, a score, a listing fact) and wrong on
    # the one kind that moves them: a roster act. The returns act of 2026-11-06 (two rows added, two
    # re-based) shipped a public bundle joined to the OLD sidecar — nPriced 0, nAbsent 808 — and the
    # ui_defects gate refused it after the engine load had already been paid. So: when the landed
    # store's signature differs from the sidecar's, pay the engine load HERE, before the join; writer
    # 8 then finds a byte-identical file and moves nothing. On every other act this block costs one
    # JSON read.
    v0side_early = _p(ctx, 'ui', 'data_aux', 'v0.js')
    try:
        sys.path.insert(0, _p(ctx, 'ui', 'tools'))
        from v0_identity import entry_inputs_sig_of_store as _eis
        want_sig = _eis(_p(ctx, 'engine', 'rl_after', 'rl_model_data.json'))
    finally:
        sys.path.pop(0)
    have_sig = str(_do_stamp(v0side_early).get('entryInputsSig') or '')
    # The signature covers every store row, retired or not, so an act that brings a retired row back
    # onto the board leaves it unchanged while the sidecar (active rows only) misses the new row. The
    # PSD returns act of 2026-11-24 (seven rows un-retired) was refused at ui_defects for exactly that.
    try:
        _act = {r.get('key') for r in json.load(open(_p(ctx, 'data', 'rl_build', 'rl_app_data.json'),
                                                     encoding='utf-8')).get('active') or []}
        _uncovered = sorted(_act - set((_js_obj(v0side_early).get('byKey') or {}).keys()))
    except (OSError, ValueError):
        _uncovered = ['(sidecar unreadable)']
    # An ENGINE act (lever landing) can move an entry price with no store input moving at all (the NGA cap,
    # 2026-12-04: Bedford's v0 313 -> 153), so a lever landing always regenerates the sidecar before the join.
    _engine_act = ctx.spec.get('act_kind') == 'lever-landing'
    if have_sig != want_sig or _uncovered or _engine_act:
        ctx.log('WRITER 0/9: ui/tools/gen_v0_sidecar.py  (sidecar sig %s, landed store %s; %d landed board row(s) '
                'not in the sidecar%s%s — regenerated BEFORE writer 1 joins it)'
                % (have_sig[:8] or '-', want_sig[:8], len(_uncovered),
                   (', e.g. ' + ', '.join(_uncovered[:3])) if _uncovered else '',
                   '; an engine act' if _engine_act else ''))
        v0_b0 = md5(v0side_early)
        rc, out = ctx.run([sys.executable, _p(ctx, 'ui', 'tools', 'gen_v0_sidecar.py')], timeout=3600)
        if rc != 0:
            raise StepError('the early v0 sidecar regeneration failed (exit %s):\n%s' % (rc, out[-2000:]))
        for ln in _lines_with(out, 'v0 sidecar', 'wrote'):
            ctx.log('  %s' % ln.strip())
        if str(_do_stamp(v0side_early).get('entryInputsSig') or '') != want_sig:
            raise StepError('THE v0 SIDECAR STILL CARRIES A DIFFERENT ENTRY-INPUTS SIGNATURE after regeneration; '
                            'writer 1 would publish no entry price.')
        ctx.log('  carrier moved: ui/data_aux/v0.js  %s -> %s' % (v0_b0[:12], md5(v0side_early)[:12]))
    else:
        ctx.log('WRITER 0/9: v0 sidecar entry-inputs signature == the landed store (%s); no early regeneration.'
                % want_sig[:8])

    ctx.log('WRITER 1/8: ui/tools/extract_board_view.py')
    rc, out = ctx.run([sys.executable, _p(ctx, 'ui', 'tools', 'extract_board_view.py')], timeout=900)
    if rc != 0:
        raise StepError('extract_board_view failed:\n%s' % out[-2000:])
    ctx.log('  working after writer 1: %s   release-block=%s   <-- DROPPED, as it always is'
            % (md5(bundle), has_release(bundle)))

    if not ctx.skip_second_ui_writer:
        ctx.log('WRITER 2/8: round_movers.inject_release_contract(bundle, root, %s)' % boot['as_of_round'])
        rm = _load(ctx, 'round_movers', 'engine/rl_after/ingestion/round_movers.py')
        rel = rm.inject_release_contract(bundle, ctx.root, int(boot['as_of_round']))
        ctx.log('  release block: %s' % json.dumps(rel, sort_keys=True)[:200])
    else:
        # Since 2026-10-14 writer 1 writes the release block itself, so skipping writer 2 alone moved
        # nothing and this fault could no longer be caught (the self-test refused every landing). The
        # fault now also removes the block writer 1 wrote: the bundle writer 2 exists to repair.
        with open(bundle, encoding='utf-8') as fh:
            _txt = fh.read()
        _i, _j = _txt.index('{'), _txt.rindex('}')
        _obj = json.loads(_txt[_i:_j + 1])
        (_obj.get('stamp') or {}).pop('release', None)
        with open(bundle, 'w', encoding='utf-8') as fh:
            fh.write(_txt[:_i] + json.dumps(_obj, ensure_ascii=False, separators=(',', ':')) + _txt[_j + 1:])
        ctx.log('WRITER 2/8: SKIPPED BY FAULT INJECTION, and the release block writer 1 wrote removed — '
                'the trap is live in this transaction.')

    mirror_before = md5(mirror)
    ctx.log('WRITER 3/8: ui/tools/generate_movers_transition.py  '
            '(the lineage projection — supervisor ruling on F-9)')
    rc, out = ctx.run([sys.executable, _p(ctx, 'ui', 'tools', 'generate_movers_transition.py')],
                      timeout=300)
    if rc != 0:
        raise StepError('the movers-transition projector failed (exit %s):\n%s' % (rc, out[-2000:]))
    for ln in out.strip().splitlines():
        ctx.log('  %s' % ln.strip())

    # ITS OWN DRIFT GUARD, RUN — the projector ships a `--check` that recomputes the projection and
    # compares it to what is on disk. Running the writer and then asking the writer's own checker is
    # the same discipline writer 2 gets from the stamp read-back below: a writer that reports success
    # has not proved anything until something re-derives its output.
    rc, out = ctx.run([sys.executable, _p(ctx, 'ui', 'tools', 'generate_movers_transition.py'),
                       '--check'], timeout=300)
    if rc != 0:
        raise StepError('the mirror does not match what the lineage projects after regenerating it '
                        '(exit %s):\n%s' % (rc, out[-2000:]))
    ctx.log('  drift guard: %s' % out.strip().splitlines()[-1].strip())

    # THE r14 PREDICATE, ASSERTED HERE ON THE TWO FILES, before the gate asserts it again. This is
    # the exact comparison test_movers_transition.py:107 makes ("era succession: ALL entries reach
    # the reader"), and F-9 is the record of what happens when a landing reaches step 7 without it.
    lin_reg = json.load(open(_p(ctx, 'data', 'release_lineage.json'),
                             encoding='utf-8')).get('release_transition_register')
    mir_reg = _mirror_register(mirror)
    if mir_reg != lin_reg:
        raise StepError('THE MIRROR\'S REGISTER IS NOT THE LINEAGE\'S REGISTER after writer 3: '
                        'mirror %d entr(ies), lineage %d. This is the F-9 predicate '
                        '(test_movers_transition.py:107) and it must hold BEFORE the gates step.'
                        % (len(mir_reg or []), len(lin_reg or [])))
    ctx.log('  mirror register == lineage register: %d entr(ies), EQUAL  (the F-9 predicate holds)'
            % len(lin_reg or []))

    # ---- WRITER 4: the movers bundle's DERIVED blocks (supervisor ruling on F-10) ----------------
    # THE SAME LAW, ONE CARRIER ALONG, AND THE SAME PATTERN: unconditional, self-verifying, and the
    # gate's own predicate asserted here in-step. `model_changes` is DERIVED from the register that
    # writer 3 just mirrored, and it is BAKED into ui/data/movers.js at write time — so a landing that
    # appends to the register and stops at writer 3 ships a bundle whose boundary labels do not know
    # about the move that produced them. That is F-10, and it red attempt 3 at
    # test_movers_transition.py:137.
    #
    # THIS IS THE WRITER THE PROVEN HAND-WALKED LANDINGS USED, NOT A NEW INVENTION. The backrows
    # reseal's own UI step (docs/evidence/backrows_reseal_2026-08-20/09_landing_e_ui.txt) records
    # exactly this pair, in this order:
    #     --- WRITER 3: ui/tools/generate_movers_transition.py (mirror the lineage register) ---
    #     --- WRITER 4: ui/tools/rebuild_movers_derived.py (points / values / model_changes) ---
    #     --- both --check ---
    # That landing passed this suite after registering a column. The recipe was already in the tree;
    # what was missing was the lander running it.
    movers_before = md5(movers)
    ctx.log('WRITER 4/8: ui/tools/rebuild_movers_derived.py  '
            '(points / values / model_changes — supervisor ruling on F-10)')
    rc, out = ctx.run([sys.executable, _p(ctx, 'ui', 'tools', 'rebuild_movers_derived.py')],
                      timeout=900)
    if rc != 0:
        raise StepError('the movers derived-block rebuild failed (exit %s):\n%s' % (rc, out[-2000:]))
    for ln in out.strip().splitlines():
        ctx.log('  %s' % ln.strip())

    rc, out = ctx.run([sys.executable, _p(ctx, 'ui', 'tools', 'rebuild_movers_derived.py'),
                       '--check'], timeout=900)
    if rc != 0:
        raise StepError('the movers bundle\'s derived blocks do not match what the live tree rebuilds '
                        '(exit %s):\n%s' % (rc, out[-2000:]))
    ctx.log('  drift guard: %s' % out.strip().splitlines()[-1].strip())

    # THE F-10 PREDICATE, ASSERTED HERE — the exact comparison test_movers_transition.py:137 makes:
    # model_changes recomputed from the LIVE TREE against the SHIPPED bundle's baked copy.
    rm4 = _load(ctx, 'round_movers', 'engine/rl_after/ingestion/round_movers.py')
    live_mc = rm4.model_changes(ctx.root)
    shipped_mc = _js_obj(movers).get('model_changes') or []
    if live_mc != shipped_mc:
        raise StepError('THE SHIPPED MOVERS BUNDLE\'S model_changes IS NOT WHAT THE LIVE TREE DERIVES '
                        'after writer 4: live %d boundar(ies), shipped %d. This is the F-10 predicate '
                        '(test_movers_transition.py:137) and it must hold BEFORE the gates step.'
                        % (len(live_mc), len(shipped_mc)))
    ctx.log('  shipped model_changes == live-derived: %d boundar(ies), EQUAL  (the F-10 predicate holds)'
            % len(shipped_mc))

    # ---- WRITER 4b: THE WALK-FORWARD RETROSPECTIVE, RE-EMITTED AFTER THE REBUILD -----------------
    # WRITER 4 REGENERATES ui/data/movers.js FROM THE STORED WEEKLY REPORTS, and a retro point is not
    # one of those, so writer 4 DROPS the whole R14-R24 series every time it runs. Measured 2026-09-01
    # on the first landing since that series was added: the shipped bundle came out of writer 4 with
    # `points` carrying zero retro entries, and movers.test.js red the gates step with
    #     [FAIL] the SHIPPED bundle carries the whole retrospective series R14-R24  (got [])
    # after 40 minutes of building. Nothing about that was act-specific — ANY landing wiped it, and
    # the only reason it had never been seen is that no landing had run since the series landed.
    #
    # SO THE EMITTER RUNS HERE, one carrier along, in writers 3/4/5's own pattern: unconditionally,
    # then its own predicate asserted in-step before any gate asserts it. It is idempotent by
    # construction (it replaces existing retro points rather than appending), so a landing that did
    # not disturb the series rewrites it byte-identically and moves no carrier.
    #
    # IT IS NOT A NEW INSTRUMENT. emit_retro_series.py is the series' writer of record and has been
    # since 2026-08-29; what was missing is the lander running it, which is exactly the finding
    # writer 4's own note records about rebuild_movers_derived.py ("the recipe was already in the
    # tree; what was missing was the lander running it").
    #
    # A MISSING BANK IS A HALT, NOT A SKIP. The emitter reads values_rN.json banked by
    # pass_retro_series.py. If a bank is absent the series cannot be rebuilt, and shipping a bundle
    # with the block silently missing is the defect this writer exists to close.
    #
    # THIS WRITER PRESERVES THE SERIES; IT DOES NOT RE-PRICE IT, and the two are deliberately separate
    # because of an ordering that cannot be collapsed. The retrospective's own CONTROL is that R24's
    # truncation is a no-op, so its prices must reproduce THE LIVE BOARD exactly — which means the
    # series can only be honestly re-priced AFTER the board it is measured against is the live one.
    # Inside this transaction the live board is still the pre-act board, so a re-price here would be
    # validated against the very board this act replaces. An act that moves the board therefore ships
    # the series at its previous scale and owes an immediate follow-up: run pass_retro_series.py (ONE
    # engine load for all eleven rounds — the owner's "load things once"; retro_walkforward.py's
    # per-round subprocess builds are SUPERSEDED and cost a full load each), then re-emit and commit.
    # That window is short, disclosed in the act's own commit, and strictly better than the
    # alternative this writer replaces, which was shipping no series at all.
    _retro = _p(ctx, 'docs', 'evidence', 'walkforward_retro_2026-08-29', 'emit_retro_series.py')
    # THE RETROSPECTIVE BELONGS TO ITS SEASON (2026-12-04, the 2027 rollover; owner word "Archive.").
    # The series re-prices 2026 rounds (emit_retro_series.SEASON); once 2026 closed it was archived with
    # the 2026 bundle, and the live bundle names its own season. Writer 4 rebuilt the live bundle without
    # retro points, which is correct for a season the series does not describe, so 4b — the control
    # (banked r24 vs the live board, meaningless across seasons) and the re-emission — runs only when
    # the live bundle IS the series' season. Not a switch: both seasons are read from the files.
    _live_season = _js_obj(movers).get('season')
    _retro_season = None
    if os.path.exists(_retro):
        _m_season = re.search(r'^SEASON = (\d+)', open(_retro, encoding='utf-8').read(), re.M)
        _retro_season = int(_m_season.group(1)) if _m_season else None
    if (os.path.exists(_retro) and _live_season is not None and _retro_season is not None
            and int(_live_season) != _retro_season):
        _pts_live = [q.get('id') for q in (_js_obj(movers).get('points') or []) if q.get('kind') == 'retro']
        if _pts_live:
            raise StepError('the live %s movers bundle carries retro points %s after writer 4; the '
                            'retrospective re-prices %d rounds and must not appear on another season\'s '
                            'page.' % (_live_season, _pts_live[:3], _retro_season))
        ctx.log('WRITER 4b/8: not run — the live bundle is the %s season and the walk-forward series '
                're-prices %d rounds (archived with ui/data/archive/movers_%d.js); live bundle carries '
                'no retro points' % (_live_season, _retro_season, _retro_season))
    elif os.path.exists(_retro):
        # THE CONTROL RUNS HERE, AND IT COSTS MILLISECONDS. MAINTAINER.md has always said "Re-run that
        # control before trusting any re-emission" and nothing ever ran it, so the series was trusted
        # for three days while it was measurably wrong (2026-09-01: 233 of 804 rows adrift, because the
        # truncated stores predated Finals Week 1 — the owner spotted it from four player names).
        #
        # It was never re-run because it LOOKS expensive: the control lives beside an engine harness.
        # It is not. `retro_walkforward.py control-check` loads two JSON files and compares them —
        # the banked r24 against the live board, whose truncation is a no-op by construction. No
        # engine, no store, no build. There is no reason it should not run on every landing, and one
        # very good reason it must: a board move is exactly what invalidates it.
        _ctl = _p(ctx, 'docs', 'evidence', 'walkforward_retro_2026-08-29', 'retro_walkforward.py')
        ctx.log('WRITER 4b/8: the retro CONTROL first (engine-free: banked r24 vs the live board)')
        rc, out = ctx.run([sys.executable, _ctl, 'control-check'], timeout=120)
        for ln in out.strip().splitlines()[-2:]:
            ctx.log('  %s' % ln.strip())
        if rc != 0:
            raise StepError(
                'THE RETROSPECTIVE IS STALE AGAINST THE BOARD THIS ACT LANDS and must not be shipped '
                'as if it were current (exit %s). r24\'s truncation is a no-op, so it MUST reproduce '
                'the live board exactly; it does not.\n\n'
                'THE REMEDY, in order, and the first is engine-free:\n'
                '  1. python3 docs/evidence/walkforward_retro_2026-08-29/retro_walkforward.py '
                'emit-stores      # rebuilds the truncated stores from the CURRENT store\n'
                '  2. rm docs/evidence/walkforward_retro_2026-08-29/values_r*.json\n'
                '  3. bash tools/harness docs/evidence/walkforward_retro_2026-08-29/'
                'pass_retro_series.py   # ONE engine load, all eleven rounds\n\n'
                'Step 1 alone fixes staleness caused by APPLIED FOOTBALL (the FW1 class). Steps 2-3 '
                'are needed when the BOARD moved, which is this case.\n\n%s' % (rc, out[-1500:]))
        ctx.log('WRITER 4b/8: emit_retro_series.py  (the R14-R24 walk-forward series writer 4 drops)')
        rc, out = ctx.run([sys.executable, _retro], timeout=900)
        if rc != 0:
            raise StepError('the retrospective re-emission failed (exit %s). Writer 4 has already '
                            'dropped the series, so the bundle would ship without it:\n%s'
                            % (rc, out[-2000:]))
        for ln in out.strip().splitlines()[-3:]:
            ctx.log('  %s' % ln.strip())
        # THE SERIES IS COUNTED AGAINST THE BANKS, NOT AGAINST A TYPED NUMBER. This read `!= 11`
        # and meant "the whole R14-R24 series", which stopped being the whole series the moment a
        # finals week was banked — it refused the FW2 landing over a series that had correctly
        # GROWN by one. The property actually worth protecting is that writer 4's rebuild did not
        # DROP anything: every banked round must come back, contiguously from the first, with no
        # hole in the middle. That holds at 11 points, at 12, and at whatever the Grand Final
        # leaves behind, with no edit here.
        _bank = sorted(int(_m.group(1)) for _m in
                       (re.match(r'values_r(\d+)\.json$', _f)
                        for _f in os.listdir(os.path.dirname(_retro)))
                       if _m)
        _pts = [q.get('id') for q in (_js_obj(movers).get('points') or [])
                if q.get('kind') == 'retro']
        _got = sorted(int(_i.split('-r')[-1]) for _i in _pts)
        if _got != _bank:
            _lost = [r for r in _bank if r not in _got]
            raise StepError('the shipped movers bundle carries retro rounds %s after the '
                            're-emission; the banked series is %s%s. Writer 4 drops the series and '
                            '4b puts it back — anything missing here was LOST in that round trip. '
                            'movers.test.js asserts this at the gates step; asserting it here costs '
                            'a second instead of forty minutes.'
                            % (_got or 'none', _bank,
                               (' — missing %s' % _lost) if _lost else ''))
        ctx.log('  retro series present: %d points, %s .. %s (every banked round, no gap)'
                % (len(_pts), _pts[0], _pts[-1]))

    # ---- WRITER 4c: THE FINALS WEEK'S WEEKLY REPORT, WRITTEN BY THE ACT THAT LANDS THE WEEK -------
    # A finals week lands as a STORE EDIT and that lane produces no weekly report. The report is what
    # the movers page reads a week's scores from, and what the retrospective reads to decide which
    # games to subtract. FW1 landed without one; both broke, and it cost a full re-price to repair.
    #
    # THE GUARD ADDED AFTER THAT THEN MADE THE ORDERING IMPOSSIBLE. movers.test.js derives its
    # expected round list from the landed finals COLUMNS, so the moment a finals column lands the
    # bundle owes a report for it — and during the landing that creates the week, no such report can
    # exist yet. Flight 5 of FW2 aborted there. The guard is right; what was wrong is that the report
    # was a manual step after the act. A step that must be remembered is a step that gets forgotten,
    # and it was.
    #
    # So the act writes it, HERE, between the bundle rebuild and the gates — the bundle the gates
    # inspect already carries the week. Nothing to fill in afterwards, nothing to remember, and the
    # next finals week is one command.
    _rmf = _load(ctx, 'round_movers', 'engine/rl_after/ingestion/round_movers.py')
    _fr = _load(ctx, 'finals_report', 'engine/rl_after/ingestion/finals_report.py')
    _col = (ctx.spec.get('column') or {}).get('id')
    if _col and _fr.feed_round_of(_col, _rmf) is not None:
        _ed = (ctx.spec.get('edit') or {}).get('store') or []
        _seasons = sorted({int(_m.group(1)) for _m in
                           (re.match(r'scoring\[(\d+)\]\.', str(_e.get('field', ''))) for _e in _ed)
                           if _m})
        if len(_seasons) != 1:
            raise StepError('a finals act must edit exactly one season row; this one touches %s. '
                            'The weekly report is a record of ONE week of football.' % (_seasons,))
        _store_before = (ctx.snapshot.identities() or {}).get('engine/rl_after/rl_model_data.json')
        if not _store_before:
            raise StepError('the step-0 snapshot carries no identity for the store, so the report '
                            'cannot name the store it moved from.')
        ctx.log('WRITER 4c/8: the finals week\'s weekly report (the movers page reads its scores here)')
        try:
            _res = _fr.emit(ctx.root, _col, _ed, _seasons[0], _store_before,
                            time.strftime('%Y-%m-%d'), _rmf)
        except Exception as _e:                                    # noqa: BLE001 - reported, not swallowed
            raise StepError('the finals weekly report could not be written, so the week would land '
                            'with its scores nowhere on the movers page — the FW1 defect exactly:\n'
                            '%s: %s' % (type(_e).__name__, _e))
        if _res.get('already_present'):
            ctx.log('  report %d already on the bundle — left alone' % _res['feed_round'])
        else:
            ctx.log('  %s written as feed round %d: %d players, %d played, %d DNP; store -> %s'
                    % (_res['week'], _res['feed_round'], _res['player_count'], _res['played'],
                       _res['dnp'], _res['store_after'][:8]))

        # ---- AND THE WEEK'S POINT ON THE MOVERS LIST, FROM THE BOARD THIS ACT JUST BUILT ---------
        # The last thing the act owed and the last thing that was manual. For the NEWEST applied
        # week the retrospective's truncation removes nothing, so the truncated store IS the live
        # store and its pricing IS the live board — the identity pass_retro_series.py asserts as its
        # control and which was measured at FW1 (r25 vs live: 0 diffs over 804 rows). So the point
        # is a read of the board that step 2 built, not a 35-minute re-price of it. The owner,
        # 2026-09-09: "We don't need to reprice previous rounds under the same model here... it's
        # literally just adding a week, editing the players who played, and creating a single movers
        # list entry."
        #
        # Rounds 14..R-1 are NOT touched: their football has not changed, and each was priced from a
        # store that never contained this week's game.
        _bank = _p(ctx, 'docs', 'evidence', 'walkforward_retro_2026-08-29',
                   'bank_from_landed_board.py')
        if os.path.exists(_bank) and not _res.get('already_present'):
            ctx.log('WRITER 4c/8: the week\'s point on the movers list (read off the built board, '
                    'not re-priced)')
            rc, out = ctx.run([sys.executable, _bank, str(_res['feed_round'])], timeout=300)
            if rc != 0:
                raise StepError('the finals week\'s retro point could not be banked (exit %s), so '
                                'the movers list would end at the week before the one this act '
                                'lands:\n%s' % (rc, out[-1500:]))
            for _ln in out.strip().splitlines()[-2:]:
                ctx.log('  %s' % _ln.strip())
            rc, out = ctx.run([sys.executable, _retro], timeout=900)
            if rc != 0:
                raise StepError('re-emitting the series with the new week failed (exit %s):\n%s'
                                % (rc, out[-1500:]))
            ctx.log('  %s' % out.strip().splitlines()[-1].strip())
            _bank2 = sorted(int(_m.group(1)) for _m in
                            (re.match(r'values_r(\d+)\.json$', _f)
                             for _f in os.listdir(os.path.dirname(_retro)))
                            if _m)
            _got2 = sorted(int(_i.split('-r')[-1]) for _i in
                           [q.get('id') for q in (_js_obj(movers).get('points') or [])
                            if q.get('kind') == 'retro'])
            if _got2 != _bank2:
                raise StepError('after banking the finals week the shipped series is %s but the '
                                'banks are %s.' % (_got2, _bank2))
            ctx.log('  retro series now %s .. %s — the week this act lands is its last point'
                    % (_got2[0], _got2[-1]))

    # ---- WRITER 4r: THE ROUND'S WEEKLY REPORT (P2-1) — where 4c runs, for a round act ------------
    # A round landed by tools/ingest (spec `round_act`) owes its weekly movers report exactly as the
    # finals week owes 4c's: the movers page and movers.test.js derive the live season's expected
    # rounds from the manifest's as_of_round, which this act has just advanced.
    _round_rep = _round_report(ctx) if round_act_number(ctx.spec) is not None else None

    # ---- WRITER 5: the ownership mirror, re-pinned to the board and store this landing lands ------
    # THE SAME LAW AGAIN, ONE CARRIER ALONG, AND THE SAME THREE-PART PATTERN writers 3 and 4 use:
    # run the writer UNCONDITIONALLY, run the writer's OWN checker, then assert the reader's own
    # predicate here, in-step, before any gate asserts it.
    #
    # UNCONDITIONAL FOR THE REASON WRITER 3 IS: the mirror is a pure function of the store and the
    # board (no wall clock — #283 acceptance 4 requires exactly that so "regenerate and compare" can
    # be an equality), so regenerating it on a landing that moved neither produces a byte-identical
    # file and no carrier movement. There is no branch to get wrong, and pre-existing drift — the
    # state this tree was actually in — is repaired rather than carried.
    #
    # `--mirror-only` IS NOT A SHORTCUT, IT IS THE FENCE. The full ingest also performs the #283 STORE
    # APPLY as its step 0 — an identity-moving write with its own writer of record. A landing is not
    # that writer. In this lane the store is read and never written, and an un-couriered CSV edit
    # HALTs the step by name instead of moving the store mid-flight.
    #
    # THIS NOTE USED TO CARRY A SECOND REASON — that the full ingest also writes
    # ui/data/club_valuation.js, "a wall-clock bundle that is not a carrier and could not be proved
    # byte-exact". That reason is DEAD as of v827 and is recorded here rather than deleted, because it
    # is the sentence that named the work: the wall clock was dropped, the bundle became a carrier,
    # and it is now written by WRITER 6 below through its own fenced lane. The store-apply half of the
    # fence stands unchanged and is why both lanes exist at all.
    own_before = md5(own)
    if not ctx.skip_ownership_writer:
        ctx.log('WRITER 5/8: ui/tools/ingest_inputs.py --mirror-only  '
                '(the ownership mirror, re-pinned to the landed board + store)')
        rc, out = ctx.run([sys.executable, _p(ctx, 'ui', 'tools', 'ingest_inputs.py'),
                           '--mirror-only'], timeout=900)
        if rc != 0:
            raise StepError('the ownership mirror regeneration failed (exit %s):\n%s' % (rc, out[-2000:]))
        for ln in _lines_with(out, 'LIVE MIRROR', 'MIRROR-ONLY'):
            ctx.log('  %s' % ln)

        rc, out = ctx.run([sys.executable, _p(ctx, 'ui', 'tools', 'ingest_inputs.py'),
                           '--check'], timeout=900)
        if rc != 0:
            raise StepError('the ownership mirror is not what this tree projects after regenerating '
                            'it (exit %s):\n%s' % (rc, out[-2000:]))
        ctx.log('  drift guard: %s'
                % (_lines_with(out, 'MIRROR DRIFT GUARD') or ['(no verdict line)'])[-1])
    else:
        ctx.log('WRITER 5/8: SKIPPED BY FAULT INJECTION — the mirror keeps the pin of a store this '
                'landing is replacing.')

    # THE READER'S OWN PREDICATE, ASSERTED HERE: this is `ui/app/ownership.js:pin()`, which compares
    # the mirror's stamped board + store against the working bundle's stamp and DEACTIVATES the mirror
    # on any mismatch. Asserting it in-step is what turns "the writer ran" into "the browser will
    # honour what the writer wrote" — the same distinction the stamp read-back below draws for
    # writer 2. A mirror that is regenerated but not authenticated renders perfectly and says nothing.
    ost = _own_stamp(own)
    own_fails = []
    for k, exp in (('board', boot['board']), ('generatedFromStore', boot['store']),
                   ('store', boot['store'][:8]), ('expectedBoard', boot['board'][:8]),
                   ('asOfRound', boot['as_of_round'])):
        if str(ost.get(k)) != str(exp):
            own_fails.append('stamp.%s (%s != %s)' % (k, ost.get(k), exp))
    if ost.get('nOverriding') not in (0, '0'):
        own_fails.append('stamp.nOverriding is %r — a mirror cannot override the field it mirrors'
                         % ost.get('nOverriding'))
    if own_fails:
        raise StepError('THE OWNERSHIP MIRROR WOULD BE REFUSED BY ui/app/ownership.js:pin() — %s. '
                        'The live ownership lane would ship SWITCHED OFF, which is what happened '
                        'between the R23 advance and 2026-08-21, and it must hold BEFORE the gates '
                        'step.' % own_fails)
    ctx.log('  mirror pin == the landed identity: board %s store %s R%s, %d player(s) mirrored '
            '(pin() would ACTIVATE it)'
            % (str(ost.get('board'))[:8], str(ost.get('generatedFromStore'))[:8],
               ost.get('asOfRound'), ost.get('nAuthored')))

    # ---- WRITER 6: the picks bundle, re-stamped to the board and store this landing lands ---------
    # THE SAME LAW, ONE CARRIER FURTHER ALONG, AND THE SAME THREE-PART PATTERN writers 3, 4 and 5 use:
    # run the writer UNCONDITIONALLY, run the writer's OWN checker, then assert the reader's own
    # predicate here, in-step, before any gate asserts it.
    #
    # UNCONDITIONAL FOR THE REASON WRITER 5 IS: since v827 this bundle carries NO wall clock, so it is
    # a pure function of the board, the store, the owner's pick workbook and the release-active curve.
    # Regenerating it on a landing that moved none of those produces a byte-identical file and no
    # carrier movement — there is no branch to get wrong, and pre-existing drift (the state this tree
    # was actually found in on 2026-08-21) is repaired rather than carried.
    #
    # `--clubs-only` IS NOT A SHORTCUT, IT IS THE FENCE, and it is the fence for a sharper reason than
    # writer 5's. The FULL ingest performs the #283 STORE APPLY as its step 0 — an identity-moving
    # write with its own writer of record (ui/tools/ownership_store_apply.py), which moves the store
    # md5 and every pin that ripples into it, MID-FLIGHT, inside a transaction whose whole claim is
    # that it moves only what it declared. A landing is not that writer. In this lane the store is
    # read and never written, and an un-couriered CSV edit HALTs the step by name instead.
    clubval_before = md5(clubval)
    if not ctx.skip_clubs_writer:
        ctx.log('WRITER 6/8: ui/tools/ingest_inputs.py --clubs-only  '
                '(the picks bundle, re-stamped to the landed board + store)')
        rc, out = ctx.run([sys.executable, _p(ctx, 'ui', 'tools', 'ingest_inputs.py'),
                           '--clubs-only'], timeout=900)
        if rc != 0:
            raise StepError('the picks bundle regeneration failed (exit %s):\n%s' % (rc, out[-2000:]))
        for ln in _lines_with(out, 'CLEAN INGEST', 'CLUBS-ONLY'):
            ctx.log('  %s' % ln)

        rc, out = ctx.run([sys.executable, _p(ctx, 'ui', 'tools', 'ingest_inputs.py'),
                           '--clubs-check'], timeout=900)
        if rc != 0:
            raise StepError('the picks bundle is not what this tree projects after regenerating it '
                            '(exit %s):\n%s' % (rc, out[-2000:]))
        ctx.log('  drift guard: %s'
                % (_lines_with(out, 'PICKS DRIFT GUARD') or ['(no verdict line)'])[-1])
    else:
        ctx.log('WRITER 6/8: SKIPPED BY FAULT INJECTION — the picks bundle keeps the stamp of a board '
                'this landing is replacing.')

    # THE READER'S OWN PREDICATE, ASSERTED HERE: this is `ui/app/club_totals.js:pin()`, which compares
    # the bundle's stamped board + store against the working bundle's stamp and sends the picks overlay
    # to the HALTED path on any mismatch. Asserting it in-step is what turns "the writer ran" into "the
    # browser will honour what the writer wrote" — and until v827 there was no such predicate to
    # assert, which is precisely how an R22 bundle rode a R23 tree in silence.
    cst = _cv_stamp(clubval)
    cv_fails = []
    for k, exp in (('board', boot['board']), ('store', boot['store'][:8]),
                   ('expectedBoard', boot['board'][:8]), ('asOfRound', boot['as_of_round'])):
        if str(cst.get(k)) != str(exp):
            cv_fails.append('stamp.%s (%s != %s)' % (k, cst.get(k), exp))
    if _js_obj(clubval).get('halt') is not None:
        cv_fails.append('the bundle carries a HALT block — the ingest refused to price the picks')
    if not cst.get('pvcOk'):
        cv_fails.append('stamp.pvcOk is %r — the picks were not priced off a validated curve'
                        % cst.get('pvcOk'))
    if cv_fails:
        raise StepError('THE PICKS BUNDLE WOULD BE REFUSED BY ui/app/club_totals.js:pin() — %s. The '
                        'pick surface would ship UNAVAILABLE (or, before v827, ship SILENTLY STALE, '
                        'which is what happened between the R23 advance and 2026-08-21), and it must '
                        'hold BEFORE the gates step.' % cv_fails)
    ctx.log('  picks stamp == the landed identity: board %s store %s R%s, %s pick(s) priced off %s '
            '(pin() would ACCEPT it)'
            % (str(cst.get('board'))[:8], str(cst.get('store'))[:8], cst.get('asOfRound'),
               cst.get('nPicks'), cst.get('pvcCurveMd5')))

    # ---- WRITER 7/7 — THE DRAFT OUTCOME RECORD (ui/data_aux/draft_outcomes.js) ------------------
    # THE SEVENTH BUNDLE, AND THE ONE THAT WOULD HAVE GONE STALE FASTEST. It carries a career fact
    # per national-draft selection — games, debut lag, best season — and a career GROWS, so every
    # round advance and every store edit legitimately moves it. Its reader pins it to the store it
    # was generated from (`MD.draftday.pin()`), so a landing that moves the store and does not
    # rewrite this file does not ship stale outcomes: it ships a DARK TAB, refusing by design.
    #
    # That is exactly the shape of the defect this session opened with — the v0 sidecar had no
    # writer of record, FW1 moved the store, and every player card lost its entry price for a day.
    # The lesson was written down; this is it being applied BEFORE the same thing happens rather
    # than after. It is also cheap enough that there is no argument for deferring it: the generator
    # loads no engine and reads one JSON file, so it costs about a second against the hour a landing
    # already takes.
    draftout_before = md5(draftout)
    ctx.log('WRITER 7/8: ui/tools/gen_draft_outcomes.py  '
            '(the draft outcome record, re-stamped to the landed store)')
    rc, out = ctx.run([sys.executable, _p(ctx, 'ui', 'tools', 'gen_draft_outcomes.py')], timeout=300)
    if rc != 0:
        raise StepError('the draft outcome record regeneration failed (exit %s):\n%s' % (rc, out[-2000:]))
    for ln in _lines_with(out, 'rows', 'never played', 'maturity rule'):
        ctx.log('  %s' % ln.strip())

    # THE READER'S OWN PREDICATE, ASSERTED IN-STEP, exactly as writers 5 and 6 assert theirs: "the
    # writer ran" is not the claim worth making, "the browser will honour what the writer wrote" is.
    dst = _do_stamp(draftout)
    do_fails = []
    if str(dst.get('store')) != str(boot['store']):
        do_fails.append('stamp.store (%s != %s)' % (str(dst.get('store'))[:8], boot['store'][:8]))
    if not dst.get('nRows'):
        do_fails.append('stamp.nRows is %r — the record ships no selections' % dst.get('nRows'))
    # The population claim the whole surface rests on. A record with no gameless selections is a
    # survivor list, and every base rate drawn off it would be fiction; the page says so in words,
    # so the landing refuses to ship one rather than let the words become false.
    if not dst.get('nNeverPlayed'):
        do_fails.append('stamp.nNeverPlayed is %r — the population would be survivor-filtered, and '
                        'every rate the Draft day page prints would be fiction' % dst.get('nNeverPlayed'))
    if do_fails:
        raise StepError('THE DRAFT OUTCOME RECORD WOULD BE REFUSED BY ui/app/draftday.js:pin(), or '
                        'would be dishonest if it were not — %s. The Draft day tab would ship DARK '
                        '(or, worse, ship a survivor list), and it must hold BEFORE the gates step.'
                        % do_fails)
    ctx.log('  draft stamp == the landed store %s: %s selections, %s never played, maturity %s '
            'season(s) (pin() would ACCEPT it)'
            % (str(dst.get('store'))[:8], dst.get('nRows'), dst.get('nNeverPlayed'),
               dst.get('maturitySeasons')))

    # ---- WRITER 8: THE v0 SIDECAR, re-stamped to the landed board --------------------------------
    # ui/data_aux/v0.js CARRIES THE BOARD IT WAS BUILT FROM and refuses to be read on a different one.
    # It was not a writer of this step, so the bust-exclusion landing shipped a board the sidecar did
    # not recognise, and its own identity check said so by name:
    #
    #     the v0 sidecar was generated from board c8c2f2b6 but the app is loaded on board b005096b
    #     — regenerate with ui/tools/gen_v0_sidecar.py
    #
    # which then took four more assertions with it: the sidecar reads INACTIVE, so no row resolves to
    # a v0, so neither the absolute (live − v0) nor the ratio (live ÷ v0) can be computed. One stale
    # stamp, five reds, found by a hand-run after the landing had already committed.
    #
    # It costs an engine load, which is why it is LAST: every cheaper writer and every in-step
    # predicate has already run and failed fast if it was going to. Same three-part pattern as writers
    # 5, 6 and 7 — run it unconditionally, then assert the READER'S predicate here, in-step. A landing
    # that moved no board regenerates a byte-identical file and moves no carrier.
    v0side = _p(ctx, 'ui', 'data_aux', 'v0.js')
    v0_before = md5(v0side)
    ctx.log('WRITER 8/8: ui/tools/gen_v0_sidecar.py  (the v0 sidecar, re-stamped to the landed board)')
    rc, out = ctx.run([sys.executable, _p(ctx, 'ui', 'tools', 'gen_v0_sidecar.py')], timeout=3600)
    if rc != 0:
        raise StepError('the v0 sidecar regeneration failed (exit %s):\n%s' % (rc, out[-2000:]))
    for ln in _lines_with(out, 'v0 sidecar', 'wrote'):
        ctx.log('  %s' % ln.strip())

    v0st = _do_stamp(v0side)
    v0_board = str(v0st.get('board') or '')
    if v0_board and v0_board != str(boot['board']):
        raise StepError('THE v0 SIDECAR STILL NAMES A DIFFERENT BOARD after regeneration: sidecar %s, '
                        'landed %s. ui/tests/ui_defects_2026-08-21.test.js refuses it and the card '
                        'ships without a v0 column.' % (v0_board[:8], str(boot['board'])[:8]))
    ctx.log('  v0 sidecar == the landed board %s (the card\'s v0 column will resolve)'
            % str(boot['board'])[:8])
    if md5(v0side) != v0_before:
        ctx.log('  carrier moved: ui/data_aux/v0.js  %s -> %s' % (v0_before[:12], md5(v0side)[:12]))

    # ---- WRITER 9/9 — THE POSITIONS MAP (ui/app/positions_data.js), 2026-11-06 ----------------------
    # Stamped with the board's roster signature and the locations CSV md5; counting_rule.test.js and
    # ui_defects refuse a stale one. It was never a lander writer, so a roster change (a player added
    # or retired) or a re-cut sheet staled it until somebody ran the extractor by hand (the roster
    # returns act, flight 9, failed its gates on exactly that).
    posmap = _p(ctx, 'ui', 'app', 'positions_data.js')
    pos_before = md5(posmap)
    ctx.log('WRITER 9/9: ui/tools/extract_positions.py  (the positions map, re-stamped to the landed roster + sheet)')
    rc, out = ctx.run([sys.executable, _p(ctx, 'ui', 'tools', 'extract_positions.py')], timeout=600)
    if rc != 0:
        raise StepError('the positions map regeneration failed (exit %s):\n%s' % (rc, out[-2000:]))
    if md5(posmap) != pos_before:
        ctx.log('  carrier moved: ui/app/positions_data.js  %s -> %s' % (pos_before[:12], md5(posmap)[:12]))

    ctx.log('AFTER   working %s  release-block=%s' % (md5(bundle), has_release(bundle)))
    ctx.log('AFTER   public  %s  release-block=%s' % (md5(public), has_release(public)))
    ctx.log('AFTER   movers  %s  %s' % (md5(movers),
                                        'UNMOVED (nothing it derives from moved)'
                                        if md5(movers) == movers_before else
                                        'MOVED %s -> %s, tracking the register append'
                                        % (movers_before[:12], md5(movers)[:12])))
    ctx.log('AFTER   mirror  %s  %s' % (md5(mirror),
                                        'UNMOVED (the lineage did not move)'
                                        if md5(mirror) == mirror_before else
                                        'MOVED %s -> %s, tracking the lineage append'
                                        % (mirror_before[:12], md5(mirror)[:12])))
    ctx.log('AFTER   owners %s  %s' % (md5(own),
                                       'UNMOVED (neither the board nor the store moved)'
                                       if md5(own) == own_before else
                                       'MOVED %s -> %s, tracking the landed board + store'
                                       % (own_before[:12], md5(own)[:12])))
    ctx.log('AFTER   picks  %s  %s' % (md5(clubval),
                                       'UNMOVED (neither the board, the store, the pick workbook nor '
                                       'the curve moved)'
                                       if md5(clubval) == clubval_before else
                                       'MOVED %s -> %s, tracking the landed board + store'
                                       % (clubval_before[:12], md5(clubval)[:12])))
    ctx.log('AFTER   draft  %s  %s' % (md5(draftout),
                                       'UNMOVED (no career fact in the store moved)'
                                       if md5(draftout) == draftout_before else
                                       'MOVED %s -> %s, tracking the landed store'
                                       % (draftout_before[:12], md5(draftout)[:12])))

    src = open(bundle, encoding='utf-8').read()
    m = re.search(r'window\.__MATCHDAY_WORKING__\s*=\s*(\{.*)\n?', src, re.S)
    if not m:
        raise StepError('the working bundle carries no __MATCHDAY_WORKING__ payload')
    st = json.loads(m.group(1).rstrip().rstrip(';'))['stamp']
    fails = []
    # balanced_board_md5 is HISTORICAL (the sibling was retired 2026-10-14): the extractor copies the
    # frozen expected_boot value into the stamp verbatim, and that copy is all this asserts — never
    # agreement with a freshly built sibling, because none is built.
    for k, exp in (('board_md5', boot['board']), ('board', boot['board']), ('srcmd5', boot['board']),
                   ('store_md5', boot['store']),
                   ('balanced_board_md5', boot['balanced_board_md5']),
                   ('asOfRound', boot['as_of_round'])):
        ok = str(st.get(k)) == str(exp)
        ctx.log('  stamp.%-20s %-34s %s' % (k, st.get(k), 'OK' if ok else '*** != %s ***' % exp))
        if not ok:
            fails.append('stamp.' + k)
    # stamp.register is likewise HISTORICAL (the LTI register was retired 2026-10-14): the extractor
    # copies the frozen expected_boot value, and that copy is all this asserts.
    for k, exp in (('engine', boot['engine_head'][:8]), ('store', boot['store'][:8]),
                   ('register', boot['register'][:8]), ('config', boot['config'][:12])):
        ok = str(st.get(k)) == exp
        if not ok:
            fails.append('stamp.' + k)

    # stamp.release is assembled from TWO sources and says so in its own manifest_source field: the
    # identity pins come from expected_boot; balanced_board_md5 and release_version come from the
    # LINEAGE file's frozen present-lens baseline. Asserted against its REAL source rather than the
    # one it does not read — the correction land_f5_ui.py recorded and every later landing inherits.
    relb = st.get('release') or {}
    lin = json.load(open(_p(ctx, 'data', 'release_lineage.json'), encoding='utf-8'))
    expect_rel = {'board': boot['board'], 'store': boot['store'], 'engine_head': boot['engine_head'],
                  'rl_model': boot['rl_model'], 'fv': boot['fv'], 'config': boot['config'],
                  'register': boot['register'], 'as_of_round': boot['as_of_round'],
                  'balanced_board_md5': lin['balanced_board_md5'],
                  'release_version': lin['release_version']}
    if not relb:
        fails.append('stamp.release IS ABSENT — writer 2 did not run, or did not take')
    for k, exp in sorted(expect_rel.items()):
        if relb and str(relb.get(k)) != str(exp):
            fails.append('stamp.release.%s (%s != %s)' % (k, relb.get(k), exp))
    if fails:
        raise StepError('THE UI BUNDLE IDENTITY IS WRONG: %s' % fails)
    ctx.log("THE HTML APP'S EMBEDDED BOARD IDENTITY IS %s. All seven writers ran; the release block "
            "is back, the reader can see the transition that produced this board, the ownership "
            "mirror is pinned to it rather than to the store it replaced, and the pick surface is "
            "stamped to it rather than to the board before it." % boot['board'])
    return {'writers': 7, 'bundle_md5': md5(bundle), 'public_md5': md5(public),
            'embedded_board': st.get('board_md5'), 'round_report': _round_rep,
            'mirror_md5': md5(mirror), 'mirror_moved': md5(mirror) != mirror_before,
            'register_entries': len(lin_reg or []),
            'movers_md5': md5(movers), 'movers_moved': md5(movers) != movers_before,
            'model_changes': len(shipped_mc),
            'ownership_md5': md5(own), 'ownership_moved': md5(own) != own_before,
            'ownership_pin': str(ost.get('generatedFromStore'))[:8],
            'club_valuation_md5': md5(clubval),
            'club_valuation_moved': md5(clubval) != clubval_before,
            'club_valuation_pin': str(cst.get('board'))[:8], 'n_picks': cst.get('nPicks'),
            'draft_outcomes_md5': md5(draftout),
            'draft_outcomes_moved': md5(draftout) != draftout_before,
            'draft_outcomes_pin': str(dst.get('store'))[:8], 'n_selections': dst.get('nRows')}


# ================================================================================= STEP 7 — GATES
def gates(ctx):
    """The landing gate set. Verdicts are read off exit codes; none is taken on trust.

    fv-provenance is NEVER run here. PLAN_v6 2a.1: the suite overwrites a shared pickle, so it runs
    in isolated workspaces only and CI excludes it on shared runners. The lander calls the FV
    builder FUNCTION for its builds (which is safe and is what the day's build drivers did) and
    never the suite.

    THE ACCEPTANCE RUNNER RUNS UNDER `--profile in-transaction`, which is `full` minus TWO checks:
    the lander's own self-test (not skipped, MOVED — `cli.cmd_lever` runs it standalone immediately
    before the transaction opens and refuses to open one if it fails; see the ruling quoted in
    `acceptance/checks/landing.py`) and build_twice_determinism (owner word "Skip it.", 2026-08-21,
    register v820 — the transaction's own machinery builds the board, and the determinism proof
    keeps running in the full profile CI and every supervisor verification use; see the ruling
    recorded at `acceptance/checks/m1a.py` per P11). Coverage identical outside the flight.

    EVERY GATE'S RAW OUTPUT LANDS IN THE EVIDENCE DIR, and a gate that can write per-check output of
    its own gets `@EVIDENCE@` substituted for a directory to write it into (F-5).
    """
    ctx.fault_point('gates')
    rows, failed = [], []
    for g in landing_gates(ctx.spec, selftest=bool(ctx.opts.selftest)):
        if 'fv_provenance' in ' '.join(g['argv']):
            raise StepError('a gate names the fv-provenance suite. It overwrites a shared pickle and '
                            'is never run on the shared box (PLAN_v6 2a.1).')
        argv = _gate_argv(ctx, g)
        t0 = time.time()
        rc, out = ctx.run(argv, timeout=g.get('timeout_s', 1800))
        el = time.time() - t0
        ok = (rc == 0) and (g.get('must_contain') is None or g['must_contain'] in out)
        ctx.write_evidence('gate_%s.txt' % g['name'], '$ %s\n\n%s\n[exit %s]' % (' '.join(argv), out, rc))
        ctx.log('  %-24s %-6s exit=%s  (%.1fs)' % (g['name'], 'PASS' if ok else 'FAIL', rc, el))
        rows.append({'name': g['name'], 'argv': argv, 'exit': rc, 'ok': ok,
                     'elapsed_s': round(el, 1)})
        if not ok:
            # EVERY GATE RUNS, EVERY FAILURE IS REPORTED. This used to raise here, on the FIRST
            # failing gate, so a tree with three failing gates took three ~35-minute flights to
            # yield three names. FW2 paid that three times over: flights 7, 8 and 9 died on
            # ui_222_items, then ui_defects, then universe — and all three were already true on
            # flight 7. The owner, 2026-09-10: "every time we do any sort of update it takes 10-20
            # attempts... surely there's a time where you stop and go 'this isn't working'."
            #
            # The gate set costs under a minute in total, so running the rest of it after a failure
            # is free next to another build. Nothing is softened: one red gate still fails the step
            # and still aborts the landing byte-exact. What changes is that the abort names all of
            # them.
            failed.append({'name': g['name'], 'rc': rc,
                           'why': ('' if g.get('must_contain') is None or g['must_contain'] in out
                                   else '%r absent from output' % g['must_contain']),
                           'tail': out[-1200:],
                           'evidence': (_gate_evidence_dir(ctx, g) if '@EVIDENCE@' in g['argv']
                                        else os.path.join(ctx.evidence_dir,
                                                          'gate_%s.txt' % g['name']))})
    if failed:
        parts = ['%d of %d gate(s) did not pass. ALL of them are listed — fix them together, '
                 'because the next flight costs a full build.'
                 % (len(failed), len(rows))]
        for f in failed:
            parts.append('')
            parts.append('--- gate %s (exit %s)%s'
                         % (f['name'], f['rc'], ('; ' + f['why']) if f['why'] else ''))
            parts.append(f['tail'])
            parts.append('    raw output: %s' % f['evidence'])
        raise StepError('\n'.join(parts))
    return {'gates': rows, 'all_pass': True}


def _gate_evidence_dir(ctx, g):
    """Where a gate that writes its own per-check output writes it: inside THIS landing's evidence."""
    return os.path.join(ctx.evidence_dir, 'gate_%s_evidence' % g['name'])


def _gate_argv(ctx, g):
    """Substitute `@EVIDENCE@` for a per-gate evidence directory, creating it. (F-5)"""
    if '@EVIDENCE@' not in g['argv']:
        return list(g['argv'])
    d = _gate_evidence_dir(ctx, g)
    os.makedirs(d, exist_ok=True)
    return [d if tok == '@EVIDENCE@' else tok for tok in g['argv']]


# ================================================================================ STEP 8 — CLAIMS
def claims(ctx):
    """Emit the act's claims file (tools/claims.py, this act's own kind) and VERIFY it.

    PLAN_v6 1c: every seat's final act includes a claims file, and one standard checker verifies
    claims against artifacts. The lander does not hand the seat a template to fill in — it emits the
    claims from what it MEASURED during the transaction, and then runs the checker, which recomputes
    every one of them from the tree. A claims file the lander wrote and nobody re-derived would
    certify nothing but the lander's consistency with itself.

    The negative control lives in the checker (`tools/claims.py selftest`) and is asserted by the
    lander's own self-test; a false claim emitted here must red this step.
    """
    ctx.fault_point('claims')
    boot = json.load(open(_p(ctx, 'data', 'expected_boot.json'), encoding='utf-8'))
    board_path = 'data/rl_build/rl_app_data.json'
    board = json.load(open(_p(ctx, board_path), encoding='utf-8'))
    section = next((s for s in ('active', 'players', 'rows') if isinstance(board.get(s), list)), None)

    cl = [{'kind': 'file_md5', 'path': board_path, 'value': md5(_p(ctx, board_path)),
           'label': 'the published board of record'},
          {'kind': 'file_md5', 'path': 'engine/rl_after/rl_model_data.json',
           'value': md5(_p(ctx, 'engine/rl_after/rl_model_data.json')), 'label': 'the store'},
          {'kind': 'json_field', 'path': 'data/expected_boot.json', 'field': 'board',
           'value': boot['board'], 'label': 'expected_boot.board'},
          {'kind': 'json_field', 'path': 'data/expected_boot.json', 'field': 'engine_head',
           'value': boot['engine_head'], 'label': 'expected_boot.engine_head'},
          {'kind': 'json_field', 'path': 'data/expected_boot.json', 'field': 'as_of_round',
           'value': boot['as_of_round'],
           'label': {'round-advance': 'the round, ADVANCED to',
                     'store-edit': 'the round, HELD by a store edit'}.get(
                         ctx.spec['act_kind'], 'the round, HELD by a lever landing')},
          {'kind': 'json_field', 'path': 'data/release_contract.json', 'field': 'contract_sha256',
           'value': json.load(open(_p(ctx, 'data/release_contract.json'),
                                   encoding='utf-8'))['contract_sha256'],
           'label': 'the release seal'}]
    if section:
        cl.append({'kind': 'board_count', 'path': board_path, 'section': section, 'metric': 'rows',
                   'value': len(board[section]), 'label': 'board rows'})
    for g in (ctx.facts.get('gates') or {}).get('gates', []):
        cl.append({'kind': 'gate', 'name': g['name'], 'argv': g['argv'], 'expect': 'PASS',
                   'label': g['name'], 'timeout_s': 1800})
    # The carriers this landing did NOT move, claimed as unmoved against the restore point.
    #
    # WHICH CARRIERS THOSE ARE IS THE ACT KIND'S ONE REAL DIFFERENCE HERE. A lever landing must leave
    # the STORE byte-unmoved and claims exactly that. A round advance moves the store by definition —
    # so what it claims unmoved instead is the SHEET PIN DECLARATION, whenever it declares no re-cut:
    # `land round` is that file's sole writer, and "the sole writer did not write it this week" is a
    # claim worth being able to recompute.
    #
    # AND A STORE EDIT IS THE THIRD CASE. It moves the store BY DEFINITION, so it cannot claim what a
    # lever landing claims; what it claims instead is the pair of OWNER INPUTS it never touches — the
    # sitter sheet and its pin declaration. "This act edited one field of the store and did not go
    # near the owner's sheet" is exactly the kind of claim worth being able to recompute.
    snap = ctx.snapshot
    unmoved_claims = ()
    if ctx.spec['act_kind'] == 'lever-landing':
        unmoved_claims = ('engine/rl_after/rl_model_data.json',)
    elif ctx.spec['act_kind'] == 'store-edit':
        unmoved_claims = (SHEET_PIN_REL, 'docs/owner_annotations/SITTER_2026_v1.csv')
    elif not ctx.spec.get('sheet'):
        unmoved_claims = (SHEET_PIN_REL, 'docs/owner_annotations/SITTER_2026_v1.csv')
    for rel, before_md5 in sorted((snap.identities() if snap else {}).items()):
        if before_md5 and rel in unmoved_claims:
            cl.append({'kind': 'unmoved', 'path': rel, 'value': before_md5,
                       'label': 'BYTE-UNMOVED by this %s' % ctx.spec['act_kind']})

    # DAY-0 ACTIVATION STATE IS ON EVERY LANDING'S CLAIMS FILE (PLAN_v6 1c), and it is read from
    # whichever step owns it: `build_proofs` for a lever landing, the `day0` step for a round advance
    # (where the re-base has its natural home — register v810 item 1).
    d0 = ctx.facts.get('day0') if 'day0' in ctx.facts else \
        (ctx.facts.get('build_proofs') or {}).get('day0_rebase', 'off')
    activation = {'day0_rebase': ({'state': 'off',
                                   '_doc': 'off by default; the M1b ruling — automation never '
                                           're-bases itself green'}
                                  if d0 == 'off' else
                                  {'state': 'on', 'activated_by': d0.get('activated_by'),
                                   'rows_moved': d0.get('rows_moved')})}
    for name, spec_sw in (ctx.spec.get('activation') or {}).items():
        activation[name] = spec_sw

    landed_by = {'round-advance': 'tools/landing (`land round`), PLAN_v6 PACKAGE 2b',
                 'store-edit': 'tools/landing (`land edit`), THE EDIT VERB, directive 2026-08-24'}
    doc = {'schema_version': 1, 'act_type': ctx.spec['act_kind'], 'act': ctx.spec['act'],
           'date': ctx.spec['date'], 'base_commit': ctx.facts['base']['commit'],
           'owner_word': ctx.spec['owner_word'], 'activation': activation, 'claims': cl,
           '_restore_point': ctx.facts['base']['carriers'],
           '_step_timings_s': ctx.timings_dict(),
           '_landed_by': landed_by.get(ctx.spec['act_kind'],
                                       'tools/landing (`land lever`), PLAN_v6 PACKAGE 2a')}

    if ctx.false_claim:
        # SELF-TEST ONLY (txn.FAULTS['claims']). One claim is made false, and the checker — the same
        # one every seat runs — must red it. This is the negative control firing INSIDE the lander.
        cl[0] = dict(cl[0], value='0' * 32)
        ctx.log('*** the emitted claims file now carries a FALSE board md5 (fault injection)')

    out_path = ctx.claims_path
    if not ctx.opts.dry_run:
        with open(out_path, 'w', encoding='utf-8') as fh:
            json.dump(doc, fh, indent=2, sort_keys=False)
            fh.write('\n')
        rc, out = ctx.run(['python3', 'tools/claims.py', 'check', os.path.relpath(out_path, ctx.root),
                           '--root', ctx.root], timeout=2400)
        ctx.write_evidence('claims_check.txt', out)
        ctx.log(out.strip().splitlines()[-1] if out.strip() else '(claims checker printed nothing)')
        if rc != 0:
            raise StepError('THE CLAIMS FILE DOES NOT VERIFY AGAINST THE TREE:\n%s' % out[-2500:])
    return {'claims_path': out_path, 'n_claims': len(cl), 'verified': not ctx.opts.dry_run,
            'activation': activation}


# ================================================================================ STEP 9 — COMMIT
def _git_commit(ctx, rel_paths, message, skip_if_unchanged=False):
    """THE ONE PLACE THIS PACKAGE MAKES A COMMIT. Explicit paths, both verbs, no sweep.

    Process law P8: "Every commit stages named paths. No `git add -A`, no sweep, no bare
    `git commit`." Every commit the lander makes — the final landing commit, and the round lander's
    two INPUT commits (the sheet re-cut and the owner's score file) — comes through here, so the law
    is asserted in one function rather than three times over.

    THE SHA IS RECORDED ON `ctx.commits_made`, and that is what makes a mid-flight commit safe to
    abort: `txn._abort` rewinds exactly the commits this landing created and no others, before the
    carrier restore runs. A landing that committed and then failed must leave no commit behind, or
    the abort's byte-exactness claim stops at the working tree and quietly excludes history.

    `skip_if_unchanged` IS FOR AN INPUT COMMIT AND NOTHING ELSE, and it is a MEASUREMENT, not a
    shrug: after the explicit `git add`, the index is asked whether those exact paths carry a staged
    change, and only a measured NOTHING returns None — with the reason printed. It exists because
    `git commit -m … -- <unchanged paths>` exits 1 ("nothing added to commit"), which turned a seat
    who had already committed the owner's score file into a step-3 halt (R24 rehearsal §3.1, RUN C).
    An OUTPUT commit never gets it: a landing step that believes it wrote something and staged
    nothing is a defect, and it must still die where it stands.
    """
    rel_paths = sorted(set(rel_paths))
    if not rel_paths:
        return None
    ctx.log('explicit paths (%d):' % len(rel_paths))
    for rel in rel_paths:
        ctx.log('    %s' % rel)
    if ctx.opts.dry_run or ctx.opts.no_commit:
        ctx.log('--%s: not committing.' % ('dry-run' if ctx.opts.dry_run else 'no-commit'))
        return None
    rc, out = ctx.run(['git', 'add', '--'] + rel_paths)
    if rc != 0:
        raise StepError('git add failed: %s' % out)
    if skip_if_unchanged:
        rc, staged = ctx.run(['git', 'diff', '--cached', '--name-only', '--'] + rel_paths)
        if rc != 0:
            raise StepError('cannot read the index for %s: %s' % (rel_paths, staged))
        if not staged.strip():
            ctx.log('NOTHING TO COMMIT: every named path is already committed at this content. '
                    'The inputs of record are in the tree, which is what this commit exists to '
                    'ensure; no empty commit is manufactured to say so.')
            return None
    rc, out = ctx.run(['git', 'commit', '-m', message, '--'] + rel_paths)
    if rc != 0:
        raise StepError('git commit failed: %s' % out)
    rc, head = ctx.run(['git', 'rev-parse', 'HEAD'])
    if rc != 0:
        raise StepError('cannot read HEAD after the commit')
    sha = head.strip()
    ctx.commits_made.append(sha)
    ctx.log('committed %s' % sha[:12])
    return sha


# ============================================================== ROUND STEP — THE SHEET / DATA COMMIT
def _sheet_facts(ctx, rel):
    """The three facts the ORDER 41 / ORDER 42 guards assert, measured THE ENGINE'S OWN WAY.

    md5 of the raw bytes; rows = `csv.DictReader` over the utf-8 decode of the file's own lines;
    injured=Y = rows whose `injured` cell strips-and-uppers to 'Y'. Character for character what
    `_merged_recover.py`'s ORDER 41 block does (and ORDER 42 after it), because a gate that measured
    the sheet a NEARLY identical way would pass a file the build then halts on — which is the whole
    failure mode ERRATUM E1b records for a hand-rolled decode.
    """
    import csv
    raw = open(_p(ctx, rel), 'rb').read()
    rows = list(csv.DictReader(raw.decode('utf-8').splitlines()))
    ys = [r for r in rows if (r.get('injured') or '').strip().upper() == 'Y']
    return hashlib.md5(raw).hexdigest(), len(rows), len(ys)


SHEET_PIN_REL = 'data/sheet_pins.json'

#: The owner's identity rulings on export display names. It is an INPUT OF RECORD, written by the
#: SEAT on the owner's word and committed by `catchup_preflight` beside the score file — so it is
#: named ONCE, here, and read by both the commit and `txn.Ctx.declared_dirt` (the R24 rehearsal's
#: input-commit pincer, §3.1: what the lander commits is what the lander must expect uncommitted).
CATCHUP_OVERRIDES_REL = 'engine/rl_after/ingestion/catchup_identity_overrides.json'


def _replace_json_scalar(raw, key, old, new, where):
    """Replace ONE `"key": <old>` with `"key": <new>`, textually, or refuse.

    KEY-ANCHORED, NOT VALUE-ANCHORED. `pins` can replace a bare old value in `expected_boot.json`
    because it asserts that value occurs exactly once. In the sheet declaration it does not: the
    `provenance` prose quotes the md5 and the row count in its own sentence ("rows unchanged at 219,
    md5 b26798c3... -> 21361291f26d..."). A bare-value replacement would either refuse a legitimate
    re-cut for non-uniqueness or, worse, rewrite the history sentence.

    BOTH JSON ESCAPINGS ARE TRIED, and that is a defect measured out of this function rather than
    reasoned about. `json.dumps` escapes non-ASCII by default, so the em dash in the declaration's
    own provenance sentence serialises as `\\u2014` while the file on disk carries the literal
    character. The first draft matched zero times and halted a legitimate re-cut. Trying
    `ensure_ascii=False` first and the escaped form second matches the file whichever convention
    wrote it, and REFUSES unless exactly one match exists either way.
    """
    for enc in (False, True):
        pat = re.compile(r'("%s"\s*:\s*)%s'
                         % (re.escape(key), re.escape(json.dumps(old, ensure_ascii=enc))))
        hits = pat.findall(raw)
        if len(hits) == 1:
            return pat.sub(lambda m: m.group(1) + json.dumps(new, ensure_ascii=enc), raw, count=1)
        if len(hits) > 1:
            raise StepError('the "%s" declaration occurs %d times in %s; refusing a non-unique '
                            'replacement' % (key, len(hits), where))
    raise StepError('the "%s" declaration is not locatable in %s under either JSON escaping. The '
                    'lander will not reformat a file it cannot edit surgically.' % (key, where))


def sheet(ctx):
    """THE SHEET / DATA COMMIT, in PACKAGE 3a's form — and `land round` is the pin file's SOLE WRITER.

    PLAN_v6 3a put the sheet md5 + row/injured-Y counts into ONE data file, `data/sheet_pins.json`,
    with "the round lander as sole writer once 2b lands". This step is that sole writer. Until it
    existed the writer was the amended R23 runbook's manual path (ERRATUM E7); that path is now the
    documented fallback, retired for this act type on the owner's word (2a.4 — an unexercised
    fallback is fake safety).

    WHAT IT DOES WHEN NO RE-CUT IS DECLARED, WHICH IS MOST WEEKS: it MEASURES the sheet and asserts
    the declaration already describes it, and writes nothing. That is not a formality. A drifted
    sheet halts the board regen INSIDE the staged transaction (ORDER 41 first, ORDER 42 after it),
    and the whole point of a preflighting lander is that a halt which is knowable before anything is
    armed happens before anything is armed.

    WHAT IT DOES WHEN A RE-CUT IS DECLARED: the seat re-cuts the owner's sheet on the owner's word —
    the lander never authors owner data — and this step
      * asserts the prereg-lite exists (3a's review-forcing step: predicted md5 + row/injured-Y
        counts + disclosed movers, committed WITH the data change);
      * MEASURES the sheet and asserts every measured fact equals the PREDICTED one. Predicted
        first, measured after: "a re-cut whose measured facts are not the disclosed ones is a halt
        and a report, not a note";
      * writes the three MEASURED values into the declaration textually — the same surgical
        replacement `pins` uses, so every note field, key order and byte of whitespace survives;
      * commits sheet + declaration + prereg-lite as ONE explicit-path commit;
      * and asserts `engine_head` DID NOT MOVE across that commit. That assertion is the entire
        effect 3a bought: engine_head moves if and only if code changed. "ENGINE_HEAD MOVING ON A
        SHEET UPDATE IS A RED, NOT A CHORE."
    """
    ctx.fault_point('sheet')
    pins_raw = open(_p(ctx, SHEET_PIN_REL), encoding='utf-8').read()
    pins = json.loads(pins_raw)
    sheet_rel = pins.get('sheet_path')
    if not sheet_rel:
        raise StepError('%s names no sheet_path. A pin declaration with a hole in it pins nothing.'
                        % SHEET_PIN_REL)
    md5_now, rows_now, y_now = _sheet_facts(ctx, sheet_rel)
    ctx.log('sheet         %s' % sheet_rel)
    ctx.log('  MEASURED (never typed): md5=%s rows=%d injured_y=%d' % (md5_now, rows_now, y_now))
    ctx.log('  PINNED                : md5=%s rows=%s injured_y=%s'
            % (pins.get('sheet_md5'), pins.get('sheet_rows'), pins.get('sheet_injured_y')))

    declared = ctx.spec.get('sheet')
    engine_head_before = PIN_MEASURERS['engine_head'](ctx)

    if not declared:
        bad = [k for k, v in (('sheet_md5', md5_now), ('sheet_rows', rows_now),
                              ('sheet_injured_y', y_now)) if str(pins.get(k)) != str(v)]
        if bad:
            raise StepError(
                'THE SHEET AND ITS DECLARATION DISAGREE ON %s, and this act declares no re-cut.\n'
                'A drifted sheet HALTS the board regen inside the staged transaction — ORDER 41 '
                'first, then ORDER 42 — so it halts HERE instead, before anything is armed. Either '
                'declare the re-cut (spec.sheet, with its prereg-lite) or find out who moved the '
                'sheet without moving its pins.' % bad)
        ctx.log('the declaration describes the sheet on disk. NO RE-CUT DECLARED — this step writes '
                'nothing, and `land round` remains the pin file\'s sole writer by not writing.')
        return {'recut': False, 'sheet_md5': md5_now, 'sheet_rows': rows_now,
                'sheet_injured_y': y_now, 'commit': None}

    prereg_lite = declared['prereg_lite']
    if not os.path.isfile(_p(ctx, prereg_lite)):
        raise StepError('the prereg-lite %s does not exist. PLAN_v6 3a: a data change keeps a '
                        'review-forcing step, and it is committed WITH the data change.' % prereg_lite)
    pred = declared['predicted']
    ctx.log('  PREDICTED (prereg-lite %s): md5=%s rows=%s injured_y=%s'
            % (prereg_lite, pred.get('sheet_md5'), pred.get('sheet_rows'),
               pred.get('sheet_injured_y')))
    ctx.log('  owner word: %s' % declared.get('owner_word'))
    ctx.log('  disclosed movers: %s' % declared.get('disclosed_movers'))
    mismatch = [(k, pred.get(k), v) for k, v in (('sheet_md5', md5_now), ('sheet_rows', rows_now),
                                                 ('sheet_injured_y', y_now))
                if str(pred.get(k)) != str(v)]
    if mismatch:
        raise StepError(
            'THE RE-CUT IS NOT THE RE-CUT THAT WAS PREDICTED:\n    %s\nThe prereg-lite is corrected '
            'against the tree, never the tree against the prereg-lite, and a re-cut whose measured '
            'facts are not the disclosed ones is a HALT AND A REPORT.'
            % '\n    '.join('%s: predicted %s, measured %s' % m for m in mismatch))

    new_raw = pins_raw
    moved = []
    for k, v in (('sheet_md5', md5_now), ('sheet_rows', rows_now), ('sheet_injured_y', y_now)):
        old = pins.get(k)
        if str(old) == str(v):
            continue
        new_raw = _replace_json_scalar(new_raw, k, old, v, SHEET_PIN_REL)
        moved.append(k)
        ctx.log('  %-16s %s -> %s' % (k, old, v))
    if not moved:
        raise StepError('a sheet re-cut is DECLARED and the declaration already describes the sheet. '
                        'A re-cut that moves no pin is a re-cut nobody needed to authorise.')
    for k, v in (('pinned_at', ctx.spec.get('date')),
                 ('provenance', declared.get('provenance'))):
        if v and pins.get(k) is not None and str(pins.get(k)) != str(v):
            new_raw = _replace_json_scalar(new_raw, k, pins[k], v, SHEET_PIN_REL)
            moved.append(k)
    after = json.loads(new_raw)
    unexpected = sorted(k for k in set(pins) | set(after)
                        if pins.get(k) != after.get(k) and k not in moved)
    if unexpected:
        raise StepError('bytes beyond the declared pin values changed in %s: %s'
                        % (SHEET_PIN_REL, unexpected))
    ctx.log('  fields that moved in %s: %s' % (SHEET_PIN_REL, moved))

    if not ctx.opts.dry_run:
        tmp = _p(ctx, SHEET_PIN_REL) + '.landing_tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            fh.write(new_raw)
        os.replace(tmp, _p(ctx, SHEET_PIN_REL))
        back = json.load(open(_p(ctx, SHEET_PIN_REL), encoding='utf-8'))
        if (str(back.get('sheet_md5')), int(back['sheet_rows']), int(back['sheet_injured_y'])) != \
                (md5_now, rows_now, y_now):
            raise StepError('the sheet pins did not take')
        ctx.log('WRITTEN and re-read.')

    sha = _git_commit(ctx, [sheet_rel, SHEET_PIN_REL, prereg_lite],
                      ctx.spec.get('sheet_commit_message')
                      or ('%s — THE SHEET RE-CUT: the owner input and its ONE pin declaration, '
                          'one commit, no engine file touched' % ctx.spec['act']))
    head_after = PIN_MEASURERS['engine_head'](ctx)
    if head_after != engine_head_before:
        raise StepError(
            'ENGINE_HEAD MOVED ON A SHEET UPDATE (%s -> %s). That is a RED, NOT A CHORE: the whole '
            'effect PACKAGE 3a bought is that engine_head moves if and only if CODE changed. This '
            'commit touched the engine and the act is not the data act it claims to be. Stop and '
            'find out why; do not restamp it forward.' % (engine_head_before, head_after))
    ctx.log('engine_head UNMOVED across the sheet commit: %s  (the 3a property, asserted)'
            % head_after)
    return {'recut': True, 'sheet_md5': md5_now, 'sheet_rows': rows_now, 'sheet_injured_y': y_now,
            'moved': moved, 'commit': sha, 'engine_head': head_after,
            'prereg_lite': prereg_lite}


# ============================================================== ROUND STEP — THE OWNER'S SCORE FILE
def scores(ctx):
    """The owner's file of record, asserted — never placed, never edited, never cleaned up.

    The runbook's step 0 is "place the owner's file, byte-unmodified -> scores/R<N>.csv (record its
    md5 + sha256 before anything else)". The placing is the seat's; the RECORDING is this step's,
    and it is an assertion rather than a note: the spec declares the md5 and sha256 of the file the
    act was written against, and a file on disk that is not that file halts here.

    "Send the file exactly as your league site gives it — do not clean it up." The lander cannot
    clean it up: it opens it 'rb', hashes it, and never writes to it.

    THE IDENTITY OVERRIDES ARE ASSERTED, NEVER AUTHORED. An owner ruling on a name lives in
    `catchup_identity_overrides.json` (the R22 Bailey ruling, the R23 WBD binding), and it is the
    SEAT that records the owner's verbatim word there. This step checks that every override the act
    declares is actually present and reads back the reason each carries — so a landing can never
    quietly invent a binding, and an act that says it needs one cannot proceed without it.
    """
    ctx.fault_point('scores')
    rnd = ctx.spec['round']
    sc = rnd.get('scores')
    if not sc:
        ctx.log('no scores file declared — this act is a REHEARSAL and applies nothing.')
        return {'scores': None, 'rehearsal': True}

    path = _p(ctx, sc['path'])
    if not os.path.isfile(path):
        raise StepError('the owner\'s score file is ABSENT at %s. The lander does not create it, '
                        'guess at it, or proceed without it.' % sc['path'])
    raw = open(path, 'rb').read()
    got_md5 = hashlib.md5(raw).hexdigest()
    got_sha = hashlib.sha256(raw).hexdigest()
    ctx.log('scores file   %s  (%d bytes)' % (sc['path'], len(raw)))
    ctx.log('  md5    %s   %s' % (got_md5, 'OK' if got_md5 == sc['md5'] else '*** != declared %s'
                                  % sc['md5']))
    ctx.log('  sha256 %s   %s' % (got_sha, 'OK' if got_sha == sc['sha256'] else
                                  '*** != declared %s' % sc['sha256']))
    if got_md5 != sc['md5'] or got_sha != sc['sha256']:
        raise StepError('THE SCORE FILE ON DISK IS NOT THE FILE THIS ACT DECLARES (md5 %s vs %s). '
                        'The owner\'s input is an INPUT OF RECORD; the act is written against a '
                        'specific file and the lander refuses a different one.' % (got_md5, sc['md5']))

    ov_rel = CATCHUP_OVERRIDES_REL
    ov = json.load(open(_p(ctx, ov_rel), encoding='utf-8'))
    entries = ov if isinstance(ov, list) else (ov.get('overrides') or [])
    by_name = {e.get('name'): e for e in entries if isinstance(e, dict)}
    declared_ov = list(rnd.get('identity_overrides') or ())
    for name in declared_ov:
        e = by_name.get(name)
        if not e:
            raise StepError('the act declares an identity override for %r and '
                            '%s carries none. IdentityOverrides._by_name is keyed by the EXACT '
                            'display string (ERRATUM E2): a rule under a different name is never '
                            'consulted. The lander asserts bindings; it never authors one.'
                            % (name, ov_rel))
        ctx.log('  override %-24s -> %-22s rule=%-9s rounds=%s'
                % (name, e.get('stable_key'), e.get('rule'), e.get('applies_to_rounds')))
        ctx.log('      reason: %s' % str(e.get('reason'))[:150])
    ctx.log('%d declared override(s), all present; %d in the file overall'
            % (len(declared_ov), len(by_name)))
    return {'scores': sc['path'], 'md5': got_md5, 'sha256': got_sha, 'bytes': len(raw),
            'overrides_declared': declared_ov, 'overrides_in_file': sorted(by_name)}


# ==================================================================== ROUND STEP — CATCH-UP PREFLIGHT
def catchup_preflight(ctx):
    """The read-only preflight, run for real, plus the ONE check the runbook says to run before it.

    `round_entry catchup --file N=<file>` without `--approve` is read-only by contract ("PREFLIGHT —
    read-only, writes nothing. Run this first, always") and stops at "NOT APPROVED — nothing
    applied." This step runs it, and requires FOUR things of the result rather than one:

      1. `PREFLIGHT CLEAN` — every name resolves to a stable identity, nothing ambiguous or
         duplicate. Anything else and the advance never arms.
      2. the round is NOT already applied. The preflight prints "(already applied — will be SKIPPED
         on resume)" and still reports CLEAN, which is correct for a resume and wrong for an act
         that claims to be advancing the season.
      3. the counts match the prereg's round_expected — listed, resolved, absent/DNP and the score
         file's own sha256, asserted against what the parser of record actually read.
      4. THE H2 CHECK: no `injured=Y` player on the pinned owner sheet appears in the score file.
         ORDER 42 requires every injured-marked row's `games_2026` to equal the store's, and an
         advance increments `games` for every listed player — so an injured-marked player who
         played desynchronises the sheet and HALTS THE BOARD REGEN INSIDE THE TRANSACTION. The
         runbook rated it "a coin flip on the owner's file"; at R23 it landed. It is cheap, it is
         read-only, and it turns a mid-transaction halt into a pre-arming one.

    THE PARSER OF RECORD READS THE SCORE FILE, never a hand-rolled decode. ERRATUM E1b deleted the
    snippet that used `.decode("utf-8", errors="replace")` and mangled 16 of 411 names on exactly the
    file it was written to check — "a check that silently mis-reads 16 of 411 rows is worse than no
    check". `footywire_parser.decode_bytes` handles BOM / utf-8 / cp1252 by spec.

    THEN IT COMMITS THE INPUTS — the score file and the override record — as their own explicit-path
    commit, so the owner's input of record enters the tree BEFORE anything is armed and the advance's
    own commit carries outputs only. That is the R23 shape (ACT 2, commit `27458ad`).
    """
    ctx.fault_point('catchup_preflight')
    rnd = ctx.spec['round']
    sc = rnd.get('scores')
    if not sc:
        ctx.log('no scores file — nothing to preflight. (REHEARSAL.)')
        return {'ran': False, 'rehearsal': True}
    n = int(rnd['number'])

    # ---- 4. THE H2 CHECK, before the tool is even asked -------------------------------------------
    hits = _injured_listed(ctx, sc['path'])
    ctx.log('injured=Y players listed in R%d: %d %s' % (n, len(hits), hits))
    if hits:
        raise StepError(
            'ORDER 42 WILL HALT THE ADVANCE. %d player(s) marked injured=Y on the pinned owner '
            'sheet appear in the score file: %s. The advance increments games_2026 for every listed '
            'player, so the sheet and the store would disagree and the board regen halts INSIDE the '
            'staged transaction. The remedy is the owner-worded re-cut (R23 runbook §4 H2 / ERRATUM '
            'E7), declared as spec.sheet with its prereg-lite — not a weakened guard.'
            % (len(hits), hits))

    rc, out = ctx.run(['python3', 'tools/round_entry/round_entry.py', 'catchup',
                       '--file', '%d=%s' % (n, sc['path'])], timeout=1800)
    ctx.write_evidence('08_preflight_r%d.txt' % n, out)
    for ln in out.strip().splitlines():
        ctx.log('  %s' % ln)
    if rc != 0:
        raise StepError('the catch-up preflight did not complete (exit %s):\n%s' % (rc, out[-2000:]))
    if 'PREFLIGHT CLEAN' not in out:
        raise StepError('THE PREFLIGHT IS NOT CLEAN, so nothing arms. Resolve the identity issues '
                        'it names — with the owner\'s word, recorded in '
                        'catchup_identity_overrides.json, never by editing the score file:\n%s'
                        % out[-2000:])
    if 'already applied' in out:
        raise StepError('ROUND %d IS ALREADY APPLIED. The preflight reports it and still says CLEAN, '
                        'which is right for a RESUME and wrong for an act that claims to be '
                        'advancing the season. The dedup ledger would skip it and this landing would '
                        'certify a round it did not apply.' % n)

    exp = (ctx.spec['prereg'].get('round_expected') or {})
    got = _parse_preflight(out, n)
    ctx.log('preflight counts, MEASURED: %s' % json.dumps(got, sort_keys=True))
    bad = []
    for k, ek in (('listed', 'listed'), ('resolved', 'resolved'), ('absent_dnp', 'absent_dnp')):
        if got.get(k) is not None and int(exp.get(ek)) != int(got[k]):
            bad.append('%s: prereg %s, preflight %s' % (k, exp.get(ek), got[k]))
    if str(exp.get('scores_sha256'))[:12] != str(got.get('sha256'))[:12]:
        bad.append('scores_sha256: prereg %s, preflight %s' % (exp.get('scores_sha256'),
                                                               got.get('sha256')))
    if int(exp.get('round')) != n:
        bad.append('round: prereg %s, act %s' % (exp.get('round'), n))
    if bad:
        raise StepError('THE PREFLIGHT DOES NOT MATCH THE PREREG:\n    %s\nThe prediction is an '
                        'INPUT to this lander; a landing that accepted its own preflight as the '
                        'answer would assert nothing at all.' % '\n    '.join(bad))
    ctx.log('PREREG MET: listed/resolved/absent-DNP and the score file sha256 all as predicted.')

    # THE INPUT COMMIT. Both paths are DECLARED DIRT at step 0 (`txn.Ctx.declared_dirt`), so the
    # ordinary shape is: the seat places the owner's file, the lander finds it uncommitted, and this
    # commit is where it enters the tree. `skip_if_unchanged` covers the OTHER lawful shape — a seat
    # who pre-committed the inputs, which is the rehearsal's documented interim path — where there
    # is legitimately nothing to commit and a halt would be the machine punishing the seat for
    # having already done the thing the machine wanted done.
    sha = _git_commit(ctx, [sc['path'], CATCHUP_OVERRIDES_REL],
                      ctx.spec.get('scores_commit_message')
                      or ('%s — THE OWNER\'S SCORES AND THE BINDINGS: preflight CLEAN %s/%s, '
                          'nothing applied' % (ctx.spec['act'], got.get('listed'),
                                               got.get('resolved'))),
                      skip_if_unchanged=True)
    return {'ran': True, 'clean': True, 'counts': got, 'commit': sha,
            'injured_listed': hits}


def _injured_listed(ctx, scores_rel):
    """The H2 intersection: injured=Y on the pinned sheet ∩ listed in the score file. Parser of record."""
    import csv
    import re as _re
    fp = _load(ctx, 'footywire_parser', 'engine/rl_after/ingestion/footywire_parser.py')
    norm = lambda s: _re.sub(r'[^a-z0-9]+', '-', str(s).strip().lower().replace('’', "'")).strip('-')
    pins = json.load(open(_p(ctx, SHEET_PIN_REL), encoding='utf-8'))
    with open(_p(ctx, pins['sheet_path']), encoding='utf-8') as fh:
        inj = {norm(r['player']) for r in csv.DictReader(fh)
               if (r.get('injured') or '').strip().upper() == 'Y'}
    parsed = fp.parse_round_file(_p(ctx, scores_rel))
    rows = parsed['rows'] if isinstance(parsed, dict) else parsed
    names = {norm(r[0] if isinstance(r, (list, tuple)) else r.get('name')) for r in rows}
    return sorted(names & inj)


def _parse_preflight(out, n):
    """Read the preflight's own verdict line. The tool's numbers, not a recount of the file."""
    got = {}
    m = re.search(r'^\s*R%d\s+enc=(\S+)\s+listed/played=(\d+)\s+resolved=(\d+)\s+listed-zero=(\d+)'
                  r'\s+absent/DNP=(\d+)\s+sha256\s+(\S+)' % n, out, re.M)
    if m:
        got = {'encoding': m.group(1), 'listed': int(m.group(2)), 'resolved': int(m.group(3)),
               'listed_zero': int(m.group(4)), 'absent_dnp': int(m.group(5)), 'sha256': m.group(6)}
    return got


# ======================================================================== ROUND STEP — THE ADVANCE
def advance(ctx):
    """THE ARMED CATCH-UP: one sequential staged transaction, and ADVANCE-REPIN inside it.

    THE LANDER WRAPS THE STAGED MACHINERY; IT DOES NOT REIMPLEMENT ANY OF IT. `staged_apply` runs
    STAGE -> VALIDATE -> ATOMIC SWAP with rollback and crash recovery, and `_stage_sibling` (step c3)
    runs the repin INSIDE the same transaction — so the balanced board and the FV reference vector
    move in the SAME COMMIT as the store, built and compared, never pinned to an expectation. That
    is ADVANCE-REPIN, it is proven, and a lander that re-implemented it would own a second copy of
    the one thing in this estate that must not have two.

    ARMING IS AN OWNER WORD (LAW 10c). Both halves of the gate are armed for this run only, from the
    act spec, which carries the owner's verbatim word beside the token. The lander composes neither
    and there is no code edit: `INGEST_SCORE_APPLY_ARMED=1 INGEST_SCORE_APPLY=<token>`.

    EVERY POSTCONDITION IS READ OFF THE TOOL'S OWN APPLIED LINE and asserted against the prereg or
    the tree: the store and board moved, the round is the declared one, Guard 5 is green, the
    histories reach round N, finalization is FINALIZED (not INCOMPLETE — exit 6 is a halt here, not
    a note), the movers went to the UI, and the dedup ledger grew by exactly the predicted number of
    triples with no duplicate.

    ON A DECLARED REHEARSAL IT ARMS NOTHING AND ASSERTS THE TREE HELD STILL. That is what makes the
    no-op dry run a real proof rather than a skipped step: the whole sequence runs, and the one step
    that could move the board proves it did not.
    """
    ctx.fault_point('advance')
    rnd = ctx.spec['round']
    n = int(rnd['number'])
    # THE CEILING, ASSERTED AT THE DOOR OF THE ADVANCE AND NOT ONLY IN THE VALIDATOR. The calendar
    # hold reads every feed round above 24 as a finals week and prices the tree at 24 — which is
    # right for FW1..GF and nonsense for round 99, and round 99 is precisely what the self-test's
    # `round_mismatch` fault injects INTO A VALIDATED SPEC, mid-flight. Without this the fault is
    # no longer a mismatch at all: min(99, 24) is 24, the tree is at 24, and the postcondition
    # below happily agrees. The step that owns the round asserts the round.
    # The floor is 1 for a round that APPLIES scores; a REHEARSAL (no scores) holds the round the tree stands on,
    # and after a rollover that is round 0 — refused here until 2026-12-07, which failed the self-test's round
    # rehearsal on every 2027 tree.
    if n > FINALS_FEED_CEILING or n < (1 if rnd.get('scores') else 0):
        raise StepError('the act declares round %d. The season runs to feed round %d (the Grand '
                        'Final); there is no week past it, and the calendar hold must never be '
                        'read as licence for any number above %d to name a tree standing at %d.'
                        % (n, FINALS_FEED_CEILING, HOME_AND_AWAY_ROUNDS, HOME_AND_AWAY_ROUNDS))
    boot_before = ctx.facts['base']['expected_boot']
    sc = rnd.get('scores')

    if not sc:
        boot = json.load(open(_p(ctx, 'data', 'expected_boot.json'), encoding='utf-8'))
        held = {'board': md5(_p(ctx, 'data', 'rl_build', 'rl_app_data.json')),
                'store': md5(_p(ctx, 'engine', 'rl_after', 'rl_model_data.json')),
                'as_of_round': boot.get('as_of_round')}
        ctx.log('REHEARSAL — nothing is armed and nothing is applied.')
        for k, v in sorted(held.items()):
            was = boot_before.get(k)
            ctx.log('  %-12s %-34s %s' % (k, v, 'HELD' if str(was) == str(v) else
                                          '*** MOVED from %s ***' % was))
        moved = [k for k, v in held.items() if str(boot_before.get(k)) != str(v)]
        if moved:
            raise StepError('a REHEARSAL moved %s. A no-op that moves the board is not a no-op.'
                            % moved)
        # A REHEARSAL holds the round it stands on, and for a finals rehearsal that is the CALENDAR
        # round — the tree sits at 24 while the act declares feed round 25, and demanding they match
        # would make a finals rehearsal impossible to run at all.
        if int(held['as_of_round']) != min(n, HOME_AND_AWAY_ROUNDS):
            raise StepError('the act declares feed round %d (calendar %d) and the tree is at round '
                            '%s. A rehearsal holds the round it is standing on.'
                            % (n, min(n, HOME_AND_AWAY_ROUNDS), held['as_of_round']))
        return {'applied': False, 'rehearsal': True, 'round': n, **held}

    arming = rnd['arming']
    ctx.log('ARMED BY OWNER WORD (law 10c): %s' % arming['owner_word'])
    ctx.log('  arming both halves for this run only, no code edit: %s'
            % ' '.join('%s=%s' % (k, '<token>' if 'APPLY' == k[-5:] else v)
                       for k, v in sorted(arming['env'].items())))
    if ctx.opts.dry_run:
        ctx.log('--dry-run: THE ADVANCE IS NOT ARMED AND NOT RUN.')
        return {'applied': False, 'dry_run': True, 'round': n}

    ledger_rel = 'engine/rl_after/ingestion/applied_rounds_ledger.json'
    led_before = _ledger_triples(ctx, ledger_rel)
    env = dict(arming['env'])
    argv = ['python3', 'tools/round_entry/round_entry.py', 'catchup',
            '--file', '%d=%s' % (n, sc['path']), '--approve']
    t0 = time.time()
    rc, out = ctx.run(argv, timeout=ctx.spec.get('advance_timeout_s', 7200), env_overrides=env)
    el = time.time() - t0
    ctx.write_evidence('09_armed_r%d.txt' % n, '$ %s\n\n%s\n[exit %s]' % (' '.join(argv), out, rc))
    for ln in out.strip().splitlines():
        ctx.log('  %s' % ln)
    ctx.log('armed run     exit=%s  (%.1fs)' % (rc, el))
    if rc != 0:
        raise StepError('THE ARMED ADVANCE DID NOT COMPLETE (exit %s). Exit 3 = the store-write gate '
                        'was not armed; 4 = an incomplete transaction is open (round_entry recover); '
                        '6 = finalization incomplete (round_entry finalize --round %d). The staged '
                        'transaction rolls itself back; this lander then restores every carrier.\n%s'
                        % (rc, n, out[-2500:]))

    m = re.search(r'^\s*R%d\s+store\s+(\w+)->(\w+)\s+board\s+(\w+)->(\w+)\s+players=(\d+)\s+'
                  r'guard5=(\w+)\s+hist=\[([^\]]*)\]\s+final=(\w+)\s+movers->UI=(\d+)' % n, out, re.M)
    if not m:
        raise StepError('the applied line for R%d is not in the tool\'s output. A landing does not '
                        'infer a verdict it cannot read:\n%s' % (n, out[-2000:]))
    facts = {'applied': True, 'round': n, 'store_before': m.group(1), 'store_after': m.group(2),
             'board_before': m.group(3), 'board_after': m.group(4),
             'players_applied': int(m.group(5)), 'guard5': m.group(6),
             'history_rounds': [int(x) for x in m.group(7).replace(' ', '').split(',') if x],
             'finalization': m.group(8), 'movers_ui_rows': int(m.group(9)),
             'elapsed_s': round(el, 1)}
    if facts['guard5'] != 'True':
        raise StepError('Guard 5 is not green on the applied round (guard5=%s). NEVER BOOT ON AN '
                        'UNVERIFIED STORE (process law P2).' % facts['guard5'])
    if facts['finalization'] != 'FINALIZED':
        raise StepError('finalization is %r, not FINALIZED. A re-derivable output failed or was '
                        'blocked; nothing was rolled back. Finish it (round_entry finalize --round '
                        '%d) — an unfinalized round is not a landed round.'
                        % (facts['finalization'], n))
    if n not in facts['history_rounds']:
        raise StepError('the histories do not reach round %d: %s' % (n, facts['history_rounds']))

    # ---- the tree, re-measured, against the tool's own line and against the prereg ---------------
    boot = json.load(open(_p(ctx, 'data', 'expected_boot.json'), encoding='utf-8'))
    board_now = md5(_p(ctx, 'data', 'rl_build', 'rl_app_data.json'))
    store_now = md5(_p(ctx, 'engine', 'rl_after', 'rl_model_data.json'))
    if not board_now.startswith(facts['board_after']):
        raise StepError('the published board %s is not the board the advance reports (%s)'
                        % (board_now, facts['board_after']))
    if not store_now.startswith(facts['store_after']):
        raise StepError('the store %s is not the store the advance reports (%s)'
                        % (store_now, facts['store_after']))
    if str(boot.get('board')) != board_now or str(boot.get('store')) != store_now:
        raise StepError('expected_boot does not name the tree the advance produced (board %s/%s, '
                        'store %s/%s)' % (boot.get('board'), board_now, boot.get('store'), store_now))
    # THE CALENDAR ROUND, which equals the feed round for every home-and-away advance and does NOT
    # for a finals week. Feed rounds 25-29 are ledger keys; `as_of_round` holds at 24 so a
    # non-finalist's completed season is untouched. Asserting `== n` here would demand the advance
    # the hold exists to prevent — and, worse, would pass silently if the hold ever stopped working,
    # because the two numbers agree on every ordinary round.
    _cal = min(n, HOME_AND_AWAY_ROUNDS)
    if int(boot.get('as_of_round')) != _cal:
        raise StepError('expected_boot.as_of_round is %s after an advance to feed round %d '
                        '(the calendar round for this act is %d)'
                        % (boot.get('as_of_round'), n, _cal))
    if n > HOME_AND_AWAY_ROUNDS and int(boot.get('as_of_round')) != HOME_AND_AWAY_ROUNDS:
        raise StepError('a FINALS week must HOLD the calendar round at %d; expected_boot says %s'
                        % (HOME_AND_AWAY_ROUNDS, boot.get('as_of_round')))
    season = json.load(open(_p(ctx, 'data', 'season_state.json'), encoding='utf-8'))
    if int(season.get('as_of_round')) != _cal:
        raise StepError('season_state.as_of_round is %s after an advance to feed round %d '
                        '(the calendar round for this act is %d)'
                        % (season.get('as_of_round'), n, _cal))
    if str(ctx.spec['prereg'].get('board_before')) != facts['board_before'] and \
            not str(ctx.spec['prereg'].get('board_before')).startswith(facts['board_before']):
        raise StepError('the advance started from board %s; the prereg says it starts from %s'
                        % (facts['board_before'], ctx.spec['prereg'].get('board_before')))

    exp = ctx.spec['prereg']['round_expected']
    led_after = _ledger_triples(ctx, ledger_rel)
    delta = led_after['total'] - led_before['total']
    ctx.log('ledger        %d -> %d (+%d), %d triple(s) for R%d, duplicates %d'
            % (led_before['total'], led_after['total'], delta, led_after['for_round'].get(n, 0), n,
               led_after['duplicates']))
    if led_after['duplicates']:
        raise StepError('the dedup ledger holds %d duplicate triple(s) — a round has been '
                        'double-counted' % led_after['duplicates'])
    if int(exp['ledger_before']) != led_before['total'] or int(exp['ledger_delta']) != delta:
        raise StepError('THE LEDGER DOES NOT MATCH THE PREREG: predicted %s + %s, measured %s + %s'
                        % (exp['ledger_before'], exp['ledger_delta'], led_before['total'], delta))
    if delta != facts['players_applied'] or led_after['for_round'].get(n) != facts['players_applied']:
        raise StepError('the ledger grew by %d and %d players were applied' % (delta, facts['players_applied']))
    facts.update({'ledger_before': led_before['total'], 'ledger_after': led_after['total'],
                  'ledger_delta': delta, 'board': board_now, 'store': store_now})
    ctx.log('ROUND %d IS APPLIED. store %s -> %s · board %s -> %s · %d played / %d DNP'
            % (n, facts['store_before'], facts['store_after'], facts['board_before'],
               facts['board_after'], facts['players_applied'],
               int(exp.get('absent_dnp') or 0)))
    return facts


def _ledger_triples(ctx, rel):
    """The dedup ledger, counted: total triples, per-round counts, and duplicates."""
    doc = json.load(open(_p(ctx, rel), encoding='utf-8'))
    trips = doc if isinstance(doc, list) else (doc.get('applied') or doc.get('triples') or
                                               doc.get('entries') or [])
    if isinstance(trips, dict):
        trips = sorted(trips)
    flat = [t if isinstance(t, str) else '|'.join(str(x) for x in t) for t in trips]
    per = {}
    for t in flat:
        parts = t.split('|')
        if len(parts) >= 3 and parts[-1].isdigit():
            per[int(parts[-1])] = per.get(int(parts[-1]), 0) + 1
    return {'total': len(flat), 'for_round': per, 'duplicates': len(flat) - len(set(flat))}


# ============================================================ ROUND STEP — THE GENERATOR-SIDE COPY
def generator_sync(ctx):
    """The generator-side board copy, synced — and DISCLOSED, which is the whole of the ruling.

    `ERRATUM E5`: "engine/rl_after/rl_app_data.json (+ .srcmd5) is the GENERATOR-side copy and the
    transaction does NOT publish to it — round_apply.py:139-141 publishes only to data/rl_build/. R22
    left it stale with every gate green. R23 synced it by hand AND DISCLOSED THE SYNC, because THE
    BAKE and THE D8 ADOPTION both moved the pair in lockstep. Either choice is defensible; the one
    thing that is not is moving it silently."

    So the lander syncs it, in lockstep with its sidecar, and prints both identities before and
    after. The `pins` step's own precondition — published copy, generator copy and BOTH sidecars
    coherent — is the thing this keeps true after an advance, which is why it runs before `contract`
    reads them.

    ON A REHEARSAL IT REFUSES TO WRITE. If the two copies already disagree in an act that moves
    nothing, that is a pre-existing incoherence the act did not create and must not paper over.
    """
    ctx.fault_point('generator_sync')
    pub = _p(ctx, 'data', 'rl_build', 'rl_app_data.json')
    gen = _p(ctx, 'engine', 'rl_after', 'rl_app_data.json')
    pm, gm = md5(pub), md5(gen)
    ps, gs = md5(pub + '.srcmd5'), md5(gen + '.srcmd5')
    ctx.log('published board  %s   sidecar %s' % (pm, ps))
    ctx.log('generator board  %s   sidecar %s' % (gm, gs))
    if pm == gm and ps == gs:
        ctx.log('the generator-side copy is already the published board. Nothing to sync.')
        return {'synced': False, 'board': pm}
    if is_no_op(ctx.spec):
        raise StepError('the generator-side copy (%s) is not the published board (%s) and this act '
                        'is a declared no-op. A rehearsal does not repair a tree it did not break; '
                        'this incoherence pre-dates the act and is reported, not absorbed.' % (gm, pm))
    if ctx.opts.dry_run:
        ctx.log('--dry-run: would sync the generator copy %s -> %s (DISCLOSED).' % (gm, pm))
        return {'synced': 'dry-run', 'board': pm}
    for src, dst in ((pub, gen), (pub + '.srcmd5', gen + '.srcmd5')):
        with open(src, 'rb') as s, open(dst, 'wb') as d:
            d.write(s.read())
    if md5(gen) != pm or md5(gen + '.srcmd5') != ps:
        raise StepError('the generator-side sync did not take')
    ctx.log('SYNCED, byte-identical, and DISCLOSED: generator board %s -> %s, sidecar %s -> %s'
            % (gm, pm, gs, ps))
    return {'synced': True, 'board': pm, 'was': gm}


# ================================================================= ROUND STEP — THE DAY-0 REFERENCE
def day0(ctx):
    """The day-0 print reference, regenerated AT THE ADVANCE — its natural home, and only here.

    REGISTER v810, ITEM 1, verbatim on the point: "THE DAY-0 REFERENCE IS STALE FOR R23 ... 63 of 89
    printed prices moved at the R23 clock advance while derived_v0 moved on 0 — the standing
    DAY0_CP.json wants regeneration AT THE R24 ADVANCE (its natural home; the round lander 2b
    inherits it as a step or the advance does it once by hand — DO NOT re-base mid-round)."

    THIS STEP IS HOW "DO NOT RE-BASE MID-ROUND" BECOMES STRUCTURAL rather than remembered: the day-0
    re-base exists in `ROUND_SEQUENCE` and nowhere else. `land lever` has no such step, so a
    mid-round act cannot activate one even if its spec asked.

    IT IS STILL EXPLICIT AND STILL OFF BY DEFAULT — the M1b ruling is not relaxed by giving the
    capability a home: "Day-0 re-basing becomes an explicit, owner-visible, off-by-default input with
    a mandatory printed diff of every moved row — a suite inheriting the capability without the
    judgement re-bases itself green on the first halt."

    AND THE LANDER STILL DOES NOT COMPUTE DAY-0. It runs the GENERATOR — the emitter of record,
    which is where the day-0 law is carried (the R23-era chain: ORDER K's `ok_day0.py` ->
    `fcrb_day0.py` -> `cprb_day0.py` -> `sfx_day0.py`) — then prints the mandatory row diff between
    the standing reference and what the generator produced, and installs. Computing the law here
    would create a second implementation of it beside the emitter, which is the mirrored-pair hazard
    M1b itself warns about.

    THE GENERATOR OF RECORD IS NOW A CARRIED ONE AND IT IS THE DEFAULT — `tools/landing/day0_emit.py`
    (DAY0_GENERATOR), which regenerates the reference from THIS TREE'S board and store, prints the
    full row diff, refuses to write when day-0 is not activated, and is byte-stable across two runs.
    Every emitter before it was ACT-PINNED, and the R24 rehearsal §5 measured the cost: *"there is no
    runnable day-0 emitter for R24 … it reads its board from a named scratch directory that no longer
    exists … and hard-asserts SIX named movers with their exact old and new printed integers. It
    cannot run for R24 as it stands."* An advance that has to author a new emitter before it can fly
    is an advance whose day-0 step is theatre.

    THE SPEC MAY STILL NAME ITS OWN GENERATOR (`day0_rebase.generator`), and an act that supplies the
    regenerated file by other means declares `"generator": []` — an EMPTY list, which is the explicit
    "this act brings its own new_reference" and is distinct from an absent key (= the carried
    emitter). Absent is the default because a defaulted-to-nothing generator is how a day-0 step ends
    up installing whatever happened to be lying at `new_reference`.
    """
    ctx.fault_point('day0')
    d0 = ctx.spec.get('day0_rebase') or {'state': 'off'}
    if str(d0.get('state', 'off')).lower() != 'on':
        ctx.log('day-0 re-base : OFF (default). The standing reference is NOT regenerated by this '
                'advance, and the M1b ruling is why: automation never re-bases itself green.')
        ctx.log('  (register v810 item 1: the reference wants regeneration AT an advance. Activating '
                'it is an owner-visible input, not a default.)')
        return 'off'
    gen = d0.get('generator')
    if gen is None:
        gen = _carried_day0_generator(ctx)
        ctx.log('day-0 generator: none declared — THE CARRIED EMITTER (%s) is the default.'
                % DAY0_GENERATOR)
    elif not gen:
        ctx.log('day-0 generator: DECLARED EMPTY — this act supplies %s by its own means and the '
                'lander runs no emitter. The diff below is still mandatory.'
                % d0.get('new_reference'))
    if gen:
        ctx.log('day-0 generator (the emitter of record, run as a child): %s' % ' '.join(gen))
        if ctx.opts.dry_run:
            ctx.log('--dry-run: the generator is not run.')
        else:
            rc, out = ctx.run(list(gen), timeout=d0.get('generator_timeout_s', 5400))
            ctx.write_evidence('day0_generator.txt', out)
            for ln in out.strip().splitlines()[-40:]:
                ctx.log('  %s' % ln)
            if rc != 0:
                raise StepError('the day-0 generator failed (exit %s). The lander does not compute '
                                'day-0 and will not stand in for its emitter:\n%s' % (rc, out[-2000:]))
    return _day0(ctx)


#: THE CARRIED EMITTER OF RECORD. Named once, here, so the step, the spec template and the self-test
#: all point at the same file and a rename cannot leave one of them behind.
DAY0_GENERATOR = 'tools/landing/day0_emit.py'


def _carried_day0_generator(ctx):
    """The default generator argv: the carried emitter, pointed at THIS act's spec and THIS tree.

    It is handed the act spec rather than a set of flags on purpose. The emitter's first refusal is
    the M1b activation check, and a check that reads its own activation off the same document the
    owner's word is recorded in cannot be talked out of it by a caller's argv.
    """
    spec_rel = ctx.spec.get('_spec_rel')
    if not spec_rel:
        raise StepError('the act spec\'s own path is not recorded on this run, so the carried day-0 '
                        'emitter cannot be handed the document that activates it. Declare '
                        'day0_rebase.generator explicitly, or run through `tools/land`.')
    spec_abs = os.path.normpath(os.path.join(ctx.root, spec_rel))
    return [sys.executable, _p(ctx, DAY0_GENERATOR), '--spec', spec_abs, '--root', ctx.root]


# ==================================================================== ROUND STEP — THE MOVERS PAGE
def movers_page(ctx):
    """The owner-facing movers page for this round, rendered through the frozen template.

    PLAN_v6 1d, a free habit needing no ruling: "rendered board/movers page delivered to the owner at
    every round". This is that delivery, and it is a step of the transaction rather than an errand
    afterwards, because a page rendered later is a page rendered from a tree that has moved.

    A SEAT INJECTS DATA. A SEAT NEVER INJECTS LAYOUT. Every value comes out of the movers report of
    record, written INSIDE the advance transaction by round_finalize/round_movers; nothing is
    recomputed here and no markup is authored here. `slots.render` fills the frozen skeleton
    `ui/templates/movers.html` and REFUSES an absent slot, a None, an empty string or a dash
    sentinel — and `score` is passed as `slots.ABSENT` for the players who did not play, which is
    the honest use of the sentinel the slot contract exists to force.

    THE FENCES ARE THE POINT, and they are the ones the R23 renderer carried: the report must name
    the board and store the manifest names, its baseline must be the stored point IMMEDIATELY BEFORE
    this round (rule M0, asserted through `round_movers.previous_point`, never assumed), and that
    baseline must sit at as_of_round N-1. A page that fails any of them is describing a different
    tree than the one that produced it.
    """
    ctx.fault_point('movers_page')
    n = int(ctx.spec['round']['number'])
    rep_rel = 'engine/rl_after/ingestion/movers/movers_R%d.json' % n
    rep_path = _p(ctx, rep_rel)
    # ROUND 0 HAS NO PAGE (2026-12-07). After a rollover the tree stands on round 0 of the new season: no round
    # has been applied, so no report of record exists (the previous season's reports are archived with it). A
    # REHEARSAL (no scores) standing there renders nothing and says so; a round that applies scores never
    # reaches this, because the advance step refuses round 0 for it.
    if n == 0 and not ctx.spec['round'].get('scores'):
        ctx.log('round 0 REHEARSAL: no round of this season has been applied, so there is no movers report '
                'of record and no page to render.')
        return {'rendered': False, 'round': 0, 'reason': 'season opening: no report before round 1'}
    if not os.path.isfile(rep_path):
        raise StepError('there is no movers report of record at %s. The page is RENDERED FROM the '
                        'report the advance transaction wrote; it is never composed from the board.'
                        % rep_rel)
    rep = json.load(open(rep_path, encoding='utf-8'))
    boot = json.load(open(_p(ctx, 'data', 'expected_boot.json'), encoding='utf-8'))
    vh = json.load(open(_p(ctx, 'engine/rl_after/ingestion/value_history.json'), encoding='utf-8'))
    col = {c['id']: c for c in vh['columns']}

    # ---- the fences ------------------------------------------------------------------------------
    #
    # THE BOARD FENCE HAS TWO FORMS AND THE DIFFERENCE IS NOT A LOOPHOLE, IT IS THE TRUTH.
    #
    # Immediately after an advance the report of record names the live board, and the strict form
    # asserts exactly that. But the report is FROZEN ERA HISTORY: out-of-round acts land after it,
    # and every one of them moves the live board while the round's own report stays where it was.
    # On this tree today the R23 report names 7a3f4fe2 and the live board is b3e8da99, three
    # registered out-of-round columns later, and BOTH FACTS ARE CORRECT. A fence that demanded
    # equality unconditionally would be the estate's fifth hand-typed instrument: true the day it was
    # written, a false red the day the tree legitimately moved (process law P4).
    #
    # So the strict form binds when THIS transaction applied the round, and the standing form — which
    # binds always — is a CROSS-ARTIFACT EQUALITY that catches a tampered report either way: the
    # shipped movers bundle's own copy of the round-N report must agree with the report of record on
    # all four identities. Plus the drift, when there is drift, must be EXPLAINED by stored
    # out-of-round points at this round; an unexplained live board still halts.
    fails = []
    if int(rep.get('submitted_round')) != n:
        fails.append('the report is for round %s, not %d' % (rep.get('submitted_round'), n))

    shipped = (_js_obj(_p(ctx, 'ui', 'data', 'movers.js')).get('reports') or {}).get(str(n))
    if not shipped:
        fails.append('the shipped movers bundle carries no report for round %d' % n)
    else:
        for k in ('board_md5_before', 'board_md5_after', 'source_store_md5_before',
                  'source_store_md5_after', 'previous_round'):
            if str(shipped.get(k)) != str(rep.get(k)):
                fails.append('the shipped bundle and the report of record disagree on %s (%s vs %s)'
                             % (k, shipped.get(k), rep.get(k)))

    applied = bool((ctx.facts.get('advance') or {}).get('applied'))
    if applied:
        if rep.get('board_md5_after') != boot['board']:
            fails.append('report board_md5_after %s != manifest board %s'
                         % (rep.get('board_md5_after'), boot['board']))
        if rep.get('source_store_md5_after') != boot['store']:
            fails.append('report store %s != manifest store %s'
                         % (rep.get('source_store_md5_after'), boot['store']))
    elif rep.get('board_md5_after') != boot['board']:
        later = [c for c in vh['columns']
                 if int(c.get('after_round') or -1) == n and c.get('kind') == 'out_of_round']
        ctx.log('THE LIVE BOARD HAS MOVED SINCE THIS REPORT, OUT OF ROUND — and that is a fact about '
                'the tree, not a defect in the report:')
        ctx.log('  report board  %s   (what round %d\'s scores produced)' % (rep['board_md5_after'], n))
        ctx.log('  live board    %s   (%d out-of-round point(s) registered at round %d since)'
                % (boot['board'], len(later), n))
        for c in later:
            ctx.log('      %-30s %s' % (c.get('id'), c.get('board')))
        if boot['board'] not in {c.get('board') for c in later}:
            fails.append('the live board %s is neither this report\'s board nor any stored '
                         'out-of-round point at round %d. The drift is UNEXPLAINED.'
                         % (boot['board'], n))
    prev = rep.get('previous_round')
    rm = _load(ctx, 'round_movers', 'engine/rl_after/ingestion/round_movers.py')
    # RULE M0 IN A FINALS WEEK, hoisted out of the branch below because the page's LABELS need it
    # too and a value that exists only on the happy path is a value that goes missing later.
    # A home-and-away advance to round N compares against N-1 and is unchanged. A finals week holds
    # the calendar at 24 and earns an out-of-round column, so its baseline is the last point at
    # that held round: 24 for FW1 (which n-1 gets right by accident) and 24 for FW2 (which n-1
    # gets wrong, naming a round 25 that will never exist).
    _want_base = (n - 1) if n <= HOME_AND_AWAY_ROUNDS else HOME_AND_AWAY_ROUNDS
    _label = rm.round_label(n)                       # 'round 24' / 'FINALS WEEK 1'
    _label_short = ('R%d' % n) if n <= HOME_AND_AWAY_ROUNDS else _label
    pp = rm.previous_point(ctx.root, n)
    pp_id = pp.get('id') if isinstance(pp, dict) else pp
    if str(prev) != str(pp_id):
        fails.append('the report compared FROM %r; previous_point(%d) is %r (rule M0)'
                     % (prev, n, pp_id))
    base_col = col.get(str(prev))
    if base_col is None:
        fails.append('the baseline point %r is not a stored column' % prev)
    else:
        if base_col.get('board') != rep.get('board_md5_before'):
            fails.append('baseline column board %s != report board_md5_before %s'
                         % (base_col.get('board'), rep.get('board_md5_before')))
        if int(base_col.get('after_round')) != _want_base:
            fails.append('RULE M0: the baseline sits at as_of_round %s, not %d'
                         % (base_col.get('after_round'), _want_base))
    if not (rep.get('integrity') or {}).get('coverage_full'):
        fails.append('the report does not claim full coverage')
    if int(rep.get('player_count') or 0) != len(rep.get('players') or []):
        fails.append('player_count %s != %d rows' % (rep.get('player_count'), len(rep.get('players') or [])))
    if fails:
        raise StepError('THE MOVERS PAGE WOULD NOT DESCRIBE THE TREE IT WAS BUILT FROM:\n    %s'
                        % '\n    '.join(fails))
    ctx.log('fences OK: report R%d, board %s, baseline %r at round %d (rule M0, via previous_point)'
            % (n, rep['board_md5_after'][:12], prev, _want_base))

    sys.path.insert(0, _p(ctx, 'ui', 'templates'))
    try:
        import importlib
        slots = importlib.import_module('slots')
        importlib.reload(slots)
    finally:
        if sys.path and sys.path[0] == _p(ctx, 'ui', 'templates'):
            sys.path.pop(0)

    order = sorted(rep['players'], key=lambda p: (-p['value_change'], p['name']))
    #: THREE STATES IN THE `played` CELL, because there are three. `'yes' if played else 'no'`
    #: reads an unrecorded player — one whose club was not scheduled this week — as a player who
    #: DID NOT PLAY, and the owner's ruling is the opposite: a DNP is a real fact about a listed
    #: player whose club took the field, and it must not be invented for the 619 who had no game
    #: to miss. `played` is a non-nullable slot, so the third state is a word, not slots.ABSENT.
    #: The score cell is unchanged: no score is no score, in both of the not-played states.
    def _played_cell(p):
        if p['played']:
            return 'yes'
        return 'no' if p['dnp'] else 'not scheduled'
    players = [{
        'name': p['name'], 'pos': p['pos'], 'club': p['club'],
        'played': _played_cell(p),
        'score': ('%g' % p['score']) if p['played'] else slots.ABSENT,
        'prev_value': p['prev_value'], 'cur_value': p['cur_value'],
        'value_change': '%+d' % p['value_change'],
        'value_change_pct': '%+.1f%%' % p['value_change_pct'],
        'prev_rank': p['prev_rank'], 'cur_rank': p['cur_rank'],
        'rank_change': '%+d' % p['rank_change'],
        'prev_pos_rank': p['prev_pos_rank'], 'cur_pos_rank': p['cur_pos_rank'],
        'pos_rank_change': '%+d' % p['pos_rank_change'],
    } for p in order]
    up = sum(1 for p in rep['players'] if p['value_change'] > 0)
    dn = sum(1 for p in rep['players'] if p['value_change'] < 0)
    tb = sum(p['prev_value'] for p in rep['players'])
    ta = sum(p['cur_value'] for p in rep['players'])
    mp = ctx.spec.get('movers_page') or {}
    note = mp.get('boundary_note') or (
        'THE BASELINE IS THE STORED POINT IMMEDIATELY BEFORE THIS ROUND, not the previous round\'s '
        'report: the point compared FROM is %r (board %s, as_of_round %d), chosen by '
        'round_movers.previous_point and asserted by the lander. That is rule M0 — a diff baseline '
        'must share as_of_round with the candidate — so any board move that landed between the last '
        'round report and this round sits on the ROUND-%d side of this boundary and appears nowhere '
        'in the numbers below. EVERY DELTA ON THIS PAGE IS WHAT %s\'S SCORES DID.'
        % (prev, rep['board_md5_before'][:8], _want_base, _want_base, _label.upper()))
    #: THE PARTICIPATION LINE IS THREE-STATE IN A FINALS WEEK. In the season proper every priced
    #: player either played or did not, so `played + dnp == len(players)` and a two-term line adds
    #: up. In a finals week most clubs are not playing at all: 92 played, 93 did not, and 619 were
    #: never scheduled. Printing only the first two under a header that says 804 players is a page
    #: that visibly does not add up, so the third term appears exactly when it is non-zero.
    _views = rep.get('views') or {}
    _unrec = int(_views.get('unrecorded_count') or 0)
    _parts = ['%d played' % int(_views.get('played_count') or 0),
              '%d did not' % int(_views.get('dnp_count') or 0)]
    if _unrec:
        _parts.append('%d not scheduled' % _unrec)
    data = {
        'page_title': 'THE MOVERS — %s, %s' % (_label, rep.get('season', 2026)),
        'subtitle': ('%d players · %s · %d moved (%d up, %d down) · '
                     'board total %s -> %s (%+d)'
                     % (len(players), ', '.join(_parts), up + dn, up, dn,
                        format(tb, ','), format(ta, ','), ta - tb)),
        'boundary_note': note,
        'from_label': '%s (%s, %s)' % (prev, rep['board_md5_before'][:8],
                                       rm.round_label(_want_base)),
        'to_label': '%s board %s' % (_label_short, rep['board_md5_after'][:8]),
        'board_md5_before': rep['board_md5_before'], 'board_md5': rep['board_md5_after'],
        'store_md5_before': rep['source_store_md5_before'], 'store_md5': rep['source_store_md5_after'],
        'engine_head': rep['release_identity']['engine_head'],
        'config': rep['release_identity']['config'][:12],
        'as_of_round': rep['submitted_round'],
        'previous_round': prev,
        'generated_at': rep['generated_at'],
        'players': players,
    }
    probs = slots.validate('movers', data)
    ctx.log('slots.validate("movers", <the R%d payload>) -> %s'
            % (n, 'NO PROBLEMS — the template fits.' if not probs else probs[:5]))
    if probs:
        raise StepError('the movers payload does not satisfy the slot contract: %d problem(s): %s'
                        % (len(probs), probs[:5]))
    html = slots.render('movers', data)
    out_rel = mp.get('output') or os.path.join(ctx.spec.get('evidence_dir') or 'docs/evidence',
                                               'MOVERS_R%d.html' % n)
    if ctx.opts.dry_run:
        ctx.log('--dry-run: the page RENDERS and validates (%d bytes, %d rows) and is NOT written '
                'to %s.' % (len(html.encode()), len(players), out_rel))
        return {'rendered': True, 'written': False, 'rows': len(players),
                'bytes': len(html.encode())}
    os.makedirs(os.path.dirname(_p(ctx, out_rel)), exist_ok=True)
    with open(_p(ctx, out_rel), 'w', encoding='utf-8') as fh:
        fh.write(html)
    ctx.log('wrote %s  (%d bytes, %d rows, md5 %s)'
            % (out_rel, len(html.encode()), len(players), md5(_p(ctx, out_rel))))
    return {'rendered': True, 'written': True, 'path': out_rel, 'rows': len(players),
            'md5': md5(_p(ctx, out_rel)), 'up': up, 'down': dn,
            'board_total_before': tb, 'board_total_after': ta}


# ================================================================================= STEP — STATE
def state(ctx):
    """docs/STATE.md — the machine-written state file, regenerated (PLAN_v6 3c, process law P6).

    A LATE STEP OF BOTH SEQUENCES, AND ITS POSITION IS THE DESIGN. It runs AFTER every writer that
    can move an identity (pins, lineage, contract, ui — and the advance, in a round) and
    BEFORE `gates`, so the state file that the gate set then reads is the one this landing produced.
    Put it after `gates` and the landing's own `acceptance::state_file` row would be measuring the
    PREVIOUS landing's file; put it after `commit` and it would never be committed at all.

    IT WRITES NO VALUE OF ITS OWN. Everything in the file is computed by `tools/landing/state.py`
    from the carriers — that module is the sole writer, this step is one of its three callers, and
    the postcondition asserted here is the same one the acceptance check asserts: what is on disk IS
    a regeneration of this tree. A file that cannot be regenerated does not get written half-way.

    THE PREDECESSOR IS WHY THE STEP EXISTS. `docs/CURRENT_STATE.md` was hand-maintained behind an
    authority banner and sat 156 register versions stale; it is retired to a tombstone at its own
    path in the 3c act. Nothing about this file is hand-maintained, and the moment that stops being
    true the freshness gate says so.
    """
    ctx.fault_point('state')
    from tools.landing import state as STATE

    try:
        if ctx.opts.dry_run:
            text = STATE.render(ctx.root, STATE.head_commit(ctx.root))
            ctx.log('DRY RUN: docs/STATE.md would be %d bytes; not written.' % len(text.encode()))
            return {'written': False, 'dry_run': True, 'bytes': len(text.encode())}
        rel, md5_after, changed = STATE.write(ctx.root)
    except STATE.StateError as e:
        # P6 IN ITS LITERAL FORM: a derived surface that cannot be generated does not exist. The step
        # does not write a partial file and does not carry the previous landing's copy forward as
        # though it were current — it halts the landing and names the carrier it could not read.
        raise StepError('the state file CANNOT be generated from this tree: %s' % e)
    problems = STATE.check(ctx.root)
    if problems:
        raise StepError('the state file was written and does not verify as a regeneration of this '
                        'tree:\n    %s' % '\n    '.join(problems))
    ctx.log('state: %s md5 %s (%s); regeneration verified'
            % (rel, md5_after, 'moved' if changed else 'byte-unmoved'))
    return {'written': True, 'path': rel, 'md5': md5_after, 'changed': changed,
            'stamp_commit': STATE.recorded_commit(ctx.root)}


# ================================================================================ STEP 9 — COMMIT
def commit(ctx):
    """ONE commit, EXPLICIT PATHS ONLY. Never `git add -A`, never `git commit -a`.

    PLAN_v6 2a.1 requires explicit-path commits, asserted in self-test. The assertion is here and it
    is two-sided: every path staged must be inside the declared carrier set (plus the act's own
    evidence and claims files), and every modified path in the tree must be one this landing meant
    to write. A landing that swept up another seat's in-flight edit would be indistinguishable from
    one that did not, right up until someone bisected it.
    """
    ctx.fault_point('commit')
    from tools.landing import carriers as CA

    # THE LATE PAPERWORK IS FILED NOW, INSIDE THE COMMIT WINDOW (see txn.Ctx.before_commit): the
    # evidence dir is admitted below, so what these write is staged with everything else and the
    # tree reads clean after the landing instead of carrying the landing's own record untracked.
    for fn in getattr(ctx, 'before_commit', None) or ():
        fn(ctx)

    # FILES, NOT COLLAPSED DIRECTORIES: without --untracked-files=all git folds a wholly untracked
    # directory into one `dir/` line, and a directory line can neither be matched against the
    # admitted paths by component nor named precisely in a refusal.
    rc, out = ctx.run(['git', 'status', '--porcelain', '--untracked-files=all'])
    if rc != 0:
        raise StepError('git status failed')
    changed = []
    for ln in out.splitlines():
        if not ln.strip():
            continue
        rel = ln[3:].strip().strip('"')
        if ' -> ' in rel:
            rel = rel.split(' -> ')[-1]
        changed.append(rel)

    allowed_extra = tuple(p for p in (ctx.spec.get('evidence_dir'), ctx.rel_claims_path,
                                      ctx.spec.get('_spec_rel')) if p)
    staged, foreign = [], []
    for rel in changed:
        if CA.in_scope(rel, ctx.carriers) or any(_under(rel, a) for a in allowed_extra):
            staged.append(rel)
        else:
            foreign.append(rel)
    if foreign:
        raise StepError(
            'THE TREE CARRIES CHANGES THIS LANDING DID NOT MAKE, and an explicit-path commit will '
            'not sweep them up:\n    %s\nDeclare them as carriers or take them out of the tree.'
            % '\n    '.join(sorted(foreign)))
    if not staged:
        ctx.log('nothing to commit — this landing wrote no file (a declared no-op).')
        return {'commit': None, 'paths': []}

    verb = {'round-advance': 'land round', 'store-edit': 'land edit'}.get(ctx.spec['act_kind'],
                                                                         'land lever')
    msg = ctx.spec.get('commit_message') or ('%s — the landing transaction (%s)'
                                             % (ctx.spec['act'], verb))
    sha = _git_commit(ctx, staged, msg)
    return {'commit': sha, 'paths': sorted(staged), 'committed': sha is not None}


def _under(rel, allowed):
    """Is `rel` the allowed path itself, or inside it as a DIRECTORY? A path-component match
    (Phase 0.5, 2026-10-13): the string prefix it replaced admitted `docs/evidence/xy/anything`
    under an evidence dir of `docs/evidence/x`, which is another act's paperwork, not this one's."""
    rel = rel.rstrip('/')
    allowed = allowed.rstrip('/')
    return rel == allowed or rel.startswith(allowed + '/')


#: THE LAST STEP THAT NEEDS THE SINGLE-WRITER LOCK. Steps 0-6 build, or depend on something just
#: built, so they run behind the lock. `gates`, `claims` and `commit` write nothing to the shared
#: workspace, and the one gate that DOES build (`build_twice_determinism`) takes the lock itself —
#: so the lander releases here. Holding it further deadlocks the landing against its own gate, and
#: the variable that would make that gate's acquisition reentrant cannot be exported safely (it
#: drifts a ruled-red probe; see txn.Ctx.child_env).
LOCK_HELD_THROUGH = 'ui'

#: THE SEQUENCE. The day's proven order, and the single place it is stated.
LEVER_SEQUENCE = (
    ('preflight',    'clean tree, build lock, the restore point',            preflight),
    ('build_proofs', 'bare build, predicted identity, switch leg, day-0',    build_proofs),
    ('pins',         'expected_boot + both sidecars + the generator copy',   pins),
    ('lineage',      'the out-of-round column and the append-only entry',    lineage),
    ('contract',     'restamp_dynamic + the bake-lane repin + check',        contract),
    ('ui',           'ALL SEVEN UI writers, and the identity read back out', ui),
    ('state',        'docs/STATE.md regenerated from the carriers (3c)',     state),
    ('gates',        'the landing gate set, verdicts off exit codes',        gates),
    ('claims',       'emit the claims file and verify it against the tree',  claims),
    ('commit',       'ONE commit, explicit paths only',                      commit),
)

#: THE ROUND-ADVANCE SEQUENCE (PLAN_v6 2b) — the R23 hand-walk's proven order, as a program.
#:
#: SEVEN OF THESE FOURTEEN STEPS ARE THE LEVER LANDER'S OWN FUNCTIONS, registered again here rather
#: than copied: `preflight`, `contract`, `ui`, `state`, `gates`, `claims`, `commit`. That is the S7
#: law made structural — two commands, one library, and no way for the shared half to drift apart,
#: because there is only one of it. What 2b adds is the seven steps a round genuinely has and a lever
#: landing genuinely does not.
#:
#: THE ORDER IS THE HAND-WALK'S, and the hand-walk is `docs/evidence/r23_advance_2026-08-20/`:
#:
#:   sheet             ACT 1 — the sheet re-cut and its ONE pin declaration, own commit (3a form)
#:   scores            ACT 2 — the owner's file of record, asserted
#:   catchup_preflight ACT 2 — 08_preflight_r23.txt: read-only, CLEAN, then the inputs commit
#:   advance           ACT 3 — 09_armed_r23.txt: the armed catch-up; ADVANCE-REPIN runs inside it
#:   generator_sync    09b_generator_board_sync.txt: the disclosed generator-side sync (ERRATUM E5)
#:   day0              register v810 item 1: the day-0 reference's natural home, and only here
#:   contract          05_landing_c_contract.txt: restamp + the bake-lane repin + check
#:   (sibling          05b/13 — RETIRED 2026-10-14; the verify-only step is gone)
#:   ui                10_ui_writers_r23.txt, now ALL FIVE writers (F-9, F-10 and the ownership mirror)
#:   movers_page       ACT 4 — MOVERS_R23.html through the frozen template
#:   state             PLAN_v6 3c: docs/STATE.md regenerated from the carriers, before the gates
#:   gates             13_gates.txt: the standard landing gate set
#:   claims            PLAN_v6 1c
#:   commit            ONE commit, explicit paths — the advance's OUTPUTS only
#:
#: THERE IS NO `build_proofs` STEP AND NO `lineage` STEP, and both absences are load-bearing. A round
#: advance does not build a candidate board and assert a predicted md5 — `staged_apply` regenerates
#: the board inside its own transaction from the staged store, which is a stronger arrangement than
#: any board a lander could hand it. And a round advance earns no lineage entry and no out-of-round
#: column (ERRATUM E5); the spec validator refuses a spec that declares either.
ROUND_SEQUENCE = (
    ('preflight',         'clean tree, build lock, the restore point',              preflight),
    ('sheet',             'the sheet re-cut + its ONE pin declaration, own commit', sheet),
    ('scores',            "the owner's score file and the bindings, asserted",      scores),
    ('catchup_preflight', 'read-only preflight, CLEAN, then the inputs commit',     catchup_preflight),
    ('advance',           'THE ARMED CATCH-UP — ADVANCE-REPIN runs inside it',      advance),
    ('generator_sync',    'the generator-side board copy, synced and DISCLOSED',    generator_sync),
    ('day0',              'the day-0 reference — regenerated AT the advance, only', day0),
    ('contract',          'restamp_dynamic + the bake-lane repin + check',          contract),
    ('ui',                'ALL SEVEN UI writers, and the identity read back out',   ui),
    ('movers_page',       "the owner's movers page, through the frozen template",   movers_page),
    ('state',             'docs/STATE.md regenerated from the carriers (3c)',       state),
    ('gates',             'the landing gate set, verdicts off exit codes',          gates),
    ('claims',            'emit the claims file and verify it against the tree',    claims),
    ('commit',            'ONE commit, explicit paths only',                        commit),
)

#: THE STORE-EDIT SEQUENCE (THE EDIT VERB, directive 2026-08-24) — the LEVER sequence with ONE step
#: inserted, and it is composed FROM `LEVER_SEQUENCE` rather than written out, so the two can never
#: drift apart by a step. Ten of its eleven steps are literally the lever lander's own functions
#: (S7: one library, steps REGISTERED, never copied); the twelfth is `store_edit`.
#:
#: WHY THE POSITION IS THE WHOLE DESIGN. `store_edit` runs AFTER `preflight` — so the clean-tree
#: assertion, the build lock and the RESTORE POINT all precede the only file this verb adds to the
#: write set — and BEFORE `build_proofs`, so the board is built from the edited store and the
#: `lineage` step's source (measured at the base commit, pre-edit) and destination (measured live,
#: post-edit) STRADDLE the edit. That is the arrangement register v836's three refusals demanded and
#: no pre-committed store flip can produce.
EDIT_SEQUENCE = (
    LEVER_SEQUENCE[:1]
    + (('store_edit', 'THE SURGICAL STORE EDIT, applied in the work dir', store_edit),)
    + LEVER_SEQUENCE[1:]
)

#: act_kind -> (sequence, carrier set). The ONE place a verb is bound to what it runs and what it may
#: write, so a new act kind cannot half-exist.
SEQUENCES = {'lever-landing': 'LEVER_SEQUENCE', 'round-advance': 'ROUND_SEQUENCE',
             'store-edit': 'EDIT_SEQUENCE'}
