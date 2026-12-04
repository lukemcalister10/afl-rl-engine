/* Matchday UI — MOVERS view (native section of the existing engine; no new framework, no new shell).
   Pure view: consumes the generated movers bundle (window.__MATCHDAY_MOVERS__), never re-valuing or
   re-ranking. All deltas come from the two committed consecutive-round boards (via the report). Reuses
   the existing masthead/nav/tier shell, CSS variables, cards, tables, pills, filters and the player-
   card link (MD.go("card", key)). Fail-closes (existing .failclosed style) on an invalid/incomplete/
   mismatched report. Dual-target: the browser view + pure helpers unit-tested under node. */
(function (root) {
  "use strict";

  /* #139 item 5 — the canonical AFFL club key, resolved DUAL-TARGET.
     In the browser this defers to MD.canonClub, which derives the canonical spelling from the board
     bundle (see ui/app/format.js) — that is the shipping path. Under node the pure-logic tests load
     this file with `require` and there is no MD global and no board, so a local fallback applies the
     same fold the extractor applies (`ui/tools/extract_board_view.py` norm_club): trim, collapse
     internal whitespace, and treat the Free-Agents pool's two authored spellings as one. Both paths
     agree on the case this item is about; neither ever renames one club into a different one. */
  function canonTeam(name) {
    var g = (typeof window !== "undefined" && window.MD && window.MD.canonClub) || null;
    if (g) return g(name);
    if (name == null) return null;
    var raw = String(name).trim().replace(/\s+/g, " ");
    if (!raw) return null;
    return /^free agents$/i.test(raw) ? "Free Agents" : raw;
  }

  /* #232 — a mover row's AFFL club, resolved DUAL-TARGET on the same pattern as canonTeam above.
     In the browser this defers to MD.ownership, so the row shows the LIVE sidecar's club with the
     board's stored affl_team as the fallback. Under node the pure-logic tests load this file with
     `require`: there is no MD, no board and no sidecar, so the row's own affl_team is all there is and
     is exactly what those filter tests mean by "his club".
     Why override at all on a historical view: the movers bundle's ownership is NOT a record of who owned
     him at the time. round_movers.py:279 builds it by copying the store's CURRENT affl_team at bake
     time, with no round dimension — so keeping it preserves a stale copy, not history. */
  function ownClub(p) {
    var o = (typeof window !== "undefined" && window.MD && window.MD.ownership) || null;
    return o ? o.clubOf(p) : (p ? p.affl_team : null);
  }

  /* ---- pure, dual-target logic (unit-tested under node) ------------------------------------ */
  /* THE OWNER OVERRIDE REACHES THIS PAGE TOO (owner ruling 2026-09-01: "Display 58 for Brodie").
   This module read `byPoint` values straight out of the bundle, so it was the ONLY surface not going
   through the override — board, card, draft day and v0 all substitute via MD.dispVal, and Brodie read
   117 here against 58 everywhere else, at every point, stored and retro alike.

   APPLIED IN compare(), NOT AT RENDER, because the owner's seam ruling says "ordering follows the
   display": scaling at render would leave every sort and filter on the engine value while the printed
   figure moved. Doing it here means the report object IS the displayed report and everything
   downstream — views, sorts, the CSV, the card link — follows with no further edit.

   THE BOOK IS UNTOUCHED. `byPoint` still stores the engine value at every point; this scales on the
   way out, exactly as the board stores `v` and displays `ov.dispv`. That keeps faith with the other
   half of the override's own scope note: "NEVER touches ... the walk-forward book".

   PERCENTAGES AND SHAPE DO NOT MOVE. Both ends scale by the same constant, so value_change_pct is
   arithmetically identical and only the absolute figures change. */
function ovFactor(key) {
  var f = (typeof window !== "undefined" && window.MD && window.MD.ovFactor) || null;
  try { return f ? f(key) : 1; } catch (e) { return 1; }
}
function ovScale(v, f) {
  if (v == null) return null;
  if (!f || f === 1) return v;
  var r = (typeof window !== "undefined" && window.MD && window.MD.ovRound) || null;
  return r ? r(v * f) : Math.round(v * f);
}
/* A STORED ROUND REPORT is returned as-is by compare() because it carries played/score facts a bare
   value diff cannot know. It also carries raw values, so it gets the same treatment — copied, never
   mutated: the bundle is shared and a report scaled in place would compound on the next call. */
function ovApply(report) {
  var rows = (report && report.players) || null;
  if (!rows || !rows.length) return report;
  var touched = false;
  var out = rows.map(function (r) {
    var f = ovFactor(r.key);
    if (!f || f === 1) return r;
    touched = true;
    var pv = ovScale(r.prev_value, f), cv = ovScale(r.cur_value, f);
    var dv = (pv != null && cv != null) ? (cv - pv) : r.value_change;
    var o = {};
    for (var k in r) { if (Object.prototype.hasOwnProperty.call(r, k)) o[k] = r[k]; }
    o.prev_value = pv; o.cur_value = cv; o.value_change = dv;
    o.value_change_pct = (dv != null && pv) ? Math.round(dv / pv * 10000) / 100 : r.value_change_pct;
    return o;
  });
  if (!touched) return report;
  var copy = {};
  for (var k2 in report) { if (Object.prototype.hasOwnProperty.call(report, k2)) copy[k2] = report[k2]; }
  copy.players = out;
  return copy;
}

  var core = {
    /* Fail-closed integrity of ONE report: it must carry a committed board identity, a unique + full
       active-player set, and a release identity.

       NO CHAIN. The board-identity chain check was REMOVED here on the owner's word, 2026-07-28. It
       assumed the board only moves by applying a round; the D1/D2 restructure moved it without one,
       and the re-derivation and ITEM 412 will each do so again. The tab is a from/to comparison now
       and a comparison that names its own endpoints needs no chain. Removed, not loosened. */
    integrity: function (report, bundle) {
      if (!report || report.kind !== "weekly_movers_report") return { ok: false, why: "no movers report" };
      var players = report.players || [];
      if (!players.length) return { ok: false, why: "movers report has no players" };
      var keys = {}; for (var i = 0; i < players.length; i++) keys[players[i].key] = 1;
      if (Object.keys(keys).length !== players.length) return { ok: false, why: "duplicate player rows" };
      if (report.integrity && report.integrity.players_unique === false) return { ok: false, why: "player set not unique" };
      if (report.integrity && report.integrity.coverage_full === false) return { ok: false, why: "player coverage incomplete" };
      if (report.integrity && report.integrity.board_after_matches_committed === false)
        return { ok: false, why: "board identity does not match the committed board" };
      if (!report.board_md5_after) return { ok: false, why: "missing committed board id" };
      if (!report.release_identity) return { ok: false, why: "missing release identity" };
      return { ok: true };
    },

    /* The FIXED release-baseline identity fields — immutable across weekly rounds (owner ruling
       2026-07-20). balanced_board_md5 is the fixed PRESENT-LENS baseline anchor (not the final
       full-board hash); the model pins + release_version move only at a separately-approved
       valuation-changing release. They must be identical between every report and the loaded release.
       (board / store / as_of_round are the DYNAMIC weekly fields; `board` is the current artifact.) */
    RELEASE_FIXED: ["release_version", "balanced_board_md5", "engine_head", "rl_model", "fv", "config", "register"],

    sameFixed: function (a, b) {
      a = a || {}; b = b || {};
      for (var i = 0; i < core.RELEASE_FIXED.length; i++) {
        var k = core.RELEASE_FIXED[i];
        if (a[k] == null || b[k] == null || a[k] !== b[k]) return { ok: false, field: k, a: a[k], b: b[k] };
      }
      return { ok: true };
    },

    /* ---- owner-approved release-transition bridge (ITEM 408 Items 6-7, Option A) ---------------
       The R15-R19 production reports were generated under an EARLIER accepted release. When the loaded
       application has since advanced to a DIFFERENT current release, the bundle's terminal identity no
       longer equals the loaded release, so the generic lineage check fails closed. A historical bundle
       may still be displayed under the current release ONLY via a SEPARATELY-DECLARED, owner-approved
       provenance transition (window.__MATCHDAY_TRANSITION__ / data/release_lineage.json
       `release_transition`) whose SOURCE matches the reports EXACTLY, whose DESTINATION matches the
       loaded application EXACTLY, whose covered rounds == the bundle's rounds, and whose content digest
       matches the reports byte-for-byte. Absent / partial / wrong / reversed / tampered -> fail closed.
       This never weakens generic lineage validation, adds no wildcard, and treats no matching-board-alone
       as sufficient — the full owner-approved record is required. */

    /* The identity fields a transition must bind end-to-end (fixed pins + the dynamic board/store). */
    TRANSITION_ID_FIELDS: ["release_version", "balanced_board_md5", "engine_head", "rl_model", "fv",
                           "config", "register", "board", "store"],

    /* Exact equality over a field set (transition SOURCE vs the reports' terminal identity). */
    sameId: function (a, b, fields) {
      a = a || {}; b = b || {};
      for (var i = 0; i < fields.length; i++) {
        var k = fields[i];
        if (a[k] == null || b[k] == null || a[k] !== b[k]) return { ok: false, field: k, a: a[k], b: b[k] };
      }
      return { ok: true };
    },

    /* Deterministic canonical JSON: recursively key-sorted, arrays in order, compact. Mirrors the
       Python emitter round_movers.canonical_reports_digest so both compute the identical digest. */
    canonJSON: function (v) {
      if (v === null || typeof v !== "object") return JSON.stringify(v);
      if (Array.isArray(v)) { var a = []; for (var i = 0; i < v.length; i++) a.push(core.canonJSON(v[i])); return "[" + a.join(",") + "]"; }
      var ks = Object.keys(v).sort(), p = [];
      for (var j = 0; j < ks.length; j++) p.push(JSON.stringify(ks[j]) + ":" + core.canonJSON(v[ks[j]]));
      return "{" + p.join(",") + "}";
    },

    /* Synchronous pure-JS SHA-256 (identical in browser + node; verified against node crypto and the
       standard test vectors). Returns lowercase hex. */
    sha256hex: function (ascii) {
      function rotr(n, x) { return (x >>> n) | (x << (32 - n)); }
      var K = [0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
        0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
        0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
        0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
        0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
        0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
        0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
        0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
      var H = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];
      var bytes = [], i, c;
      for (i = 0; i < ascii.length; i++) {
        c = ascii.charCodeAt(i);
        if (c < 0x80) bytes.push(c);
        else if (c < 0x800) bytes.push(0xc0 | (c >> 6), 0x80 | (c & 0x3f));
        else if (c < 0xd800 || c >= 0xe000) bytes.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 0x3f), 0x80 | (c & 0x3f));
        else { i++; var c2 = ascii.charCodeAt(i); var cp = 0x10000 + (((c & 0x3ff) << 10) | (c2 & 0x3ff));
          bytes.push(0xf0 | (cp >> 18), 0x80 | ((cp >> 12) & 0x3f), 0x80 | ((cp >> 6) & 0x3f), 0x80 | (cp & 0x3f)); }
      }
      var bitLen = bytes.length * 8;
      bytes.push(0x80);
      while (bytes.length % 64 !== 56) bytes.push(0);
      var hi = Math.floor(bitLen / 0x100000000), lo = bitLen >>> 0;
      bytes.push((hi >>> 24) & 0xff, (hi >>> 16) & 0xff, (hi >>> 8) & 0xff, hi & 0xff);
      bytes.push((lo >>> 24) & 0xff, (lo >>> 16) & 0xff, (lo >>> 8) & 0xff, lo & 0xff);
      var w = new Array(64), off, t;
      for (off = 0; off < bytes.length; off += 64) {
        for (t = 0; t < 16; t++)
          w[t] = (bytes[off+t*4] << 24) | (bytes[off+t*4+1] << 16) | (bytes[off+t*4+2] << 8) | (bytes[off+t*4+3]);
        for (t = 16; t < 64; t++) {
          var s0 = rotr(7, w[t-15]) ^ rotr(18, w[t-15]) ^ (w[t-15] >>> 3);
          var s1 = rotr(17, w[t-2]) ^ rotr(19, w[t-2]) ^ (w[t-2] >>> 10);
          w[t] = (w[t-16] + s0 + w[t-7] + s1) | 0;
        }
        var a=H[0],b=H[1],cc=H[2],d=H[3],e=H[4],f=H[5],g=H[6],h=H[7];
        for (t = 0; t < 64; t++) {
          var S1 = rotr(6,e) ^ rotr(11,e) ^ rotr(25,e);
          var ch = (e & f) ^ (~e & g);
          var temp1 = (h + S1 + ch + K[t] + w[t]) | 0;
          var S0 = rotr(2,a) ^ rotr(13,a) ^ rotr(22,a);
          var maj = (a & b) ^ (a & cc) ^ (b & cc);
          var temp2 = (S0 + maj) | 0;
          h=g; g=f; f=e; e=(d + temp1)|0; d=cc; cc=b; b=a; a=(temp1 + temp2)|0;
        }
        H[0]=(H[0]+a)|0; H[1]=(H[1]+b)|0; H[2]=(H[2]+cc)|0; H[3]=(H[3]+d)|0;
        H[4]=(H[4]+e)|0; H[5]=(H[5]+f)|0; H[6]=(H[6]+g)|0; H[7]=(H[7]+h)|0;
      }
      var hex = "";
      for (i = 0; i < 8; i++) hex += ("00000000" + (H[i] >>> 0).toString(16)).slice(-8);
      return hex;
    },

    /* `sha256:<hex>` over the canonical form of exactly {String(round): report} for `rounds` — the
       content anchor that makes ANY report modification (identity OR player movement) fail closed. */
    reportsDigest: function (bundle, rounds) {
      var reports = (bundle || {}).reports || {}, sub = {}, rs = rounds || (bundle || {}).rounds || [];
      for (var i = 0; i < rs.length; i++) { var k = String(rs[i]); sub[k] = reports[k]; }
      return "sha256:" + core.sha256hex(core.canonJSON(sub));
    },

    /* The loaded application must EQUAL the transition DESTINATION. The app stamp exposes some ids in
       full (board, store, balanced_board_md5, release_version) and some truncated (engine_head,
       register); every field the app exposes must equal (full) or be a prefix of (truncated) the
       declared destination. When the full release contract is present, all fixed pins must match. */
    matchAppToDest: function (dest, appId) {
      dest = dest || {}; appId = appId || {};
      if (appId.board && dest.board !== appId.board) return { ok: false, field: "board" };
      if (appId.store && dest.store !== appId.store) return { ok: false, field: "store" };
      if (appId.balanced_board_md5 && dest.balanced_board_md5 !== appId.balanced_board_md5) return { ok: false, field: "balanced_board_md5" };
      if (appId.release_version && dest.release_version !== appId.release_version) return { ok: false, field: "release_version" };
      if (appId.engine_head && String(dest.engine_head || "").indexOf(appId.engine_head) !== 0) return { ok: false, field: "engine_head" };
      if (appId.register && String(dest.register || "").indexOf(appId.register) !== 0) return { ok: false, field: "register" };
      if (appId.release) { var sf = core.sameFixed(dest, appId.release); if (!sf.ok) return { ok: false, field: sf.field }; }
      return { ok: true };
    },

    /* `bridge()` WAS HERE and was REMOVED on the owner's word, 2026-07-28.

       It enforced the owner-approved provenance transition as a GATE: a historical bundle could only
       be displayed under a different current release if the transition's source matched the reports
       exactly, its destination matched the loaded app exactly, its covered rounds equalled the
       bundle's rounds, and a sha256 over the reports matched. Every one of those clauses assumes a
       fixed consecutive series that never gains a point — so it fails the moment the board moves
       outside a round, which is now expected rather than exceptional.

       `ui/data/movers_transition.js` IS NOT DELETED. It remains owner-approved and is now READ, not
       enforced: `round_movers.model_changes()` consults it to mark which boundaries between stored
       points are model changes, so the tab can LABEL a from/to range that spans one. It becomes the
       register of those moments. Future out-of-round board moves add an entry to it. A label never
       blocks a comparison. */

    /* Fail-closed LINEAGE anchoring of the WHOLE bundle against the CURRENT loaded application
       (corrective 2026-07-20, review directives D + E; owner ruling on balanced_board_md5). The bundle
       must sit on the SAME release lineage the working app is loaded at — validated against the FULL
       release contract (window.__MATCHDAY_WORKING__.stamp.release), never abbreviated / self-declared
       stamp fields. For a POPULATED bundle:
         - FIXED identity: every report + the loaded release carry the same balanced_board_md5, and the
           latest report's release_version + engine/rl_model/fv/config/register equal the loaded release;
         - baseline board + store anchor the first report;
         - board AND store continuity between every consecutive report; previous_round == round - 1;
         - the LATEST report board_md5_after == the loaded CURRENT board, and source_store_md5_after ==
           the loaded CURRENT store; as_of_round is coherent (latest report == latest round == loaded).
       For an EMPTY bundle the baseline identity (board, store, fixed pins) is validated against the
       loaded application BEFORE returning the honest empty state — an empty bundle on the wrong lineage
       (e.g. an empty 270a2c5f bundle loaded against a DIFFERENT present-lens baseline board) fails
       closed, it is not "empty". This is generic board/store/release lineage checking: balanced_board_md5
       is the fixed present-lens baseline anchor and the moving `board` field is the complete current
       artifact; it makes no assumption about final switch values or a final full-board hash.
       `app` = {board, store, release, ...} from the loaded working stamp. Absent app.release -> best-effort
       "unanchored" (board/store/chain only); the browser always supplies the full contract. `transition`
       is the owner-approved provenance transition (window.__MATCHDAY_TRANSITION__): required, and validated
       fail-closed, ONLY when a populated bundle's terminal identity differs from the loaded release. */
    lineage: function (bundle, app, transition) {
      if (!bundle || bundle.kind !== "matchday_movers_bundle") return { ok: false, state: "nobundle", why: "no movers bundle" };
      app = app || {};
      var appRel = app.release || null;
      var rounds = (bundle.rounds || []).slice();
      var reports = bundle.reports || {};
      var baseline = bundle.baseline || {};

      // ---- EMPTY bundle: validate the baseline identity vs the loaded app before the empty state ----
      if (!rounds.length) {
        if (app.board && baseline.board && baseline.board !== app.board)
          return { ok: false, state: "mismatch", why: "empty bundle baseline board " + String(baseline.board).slice(0, 8) +
                   " does not match the loaded app board " + String(app.board).slice(0, 8) };
        if (app.store && baseline.store && baseline.store !== app.store)
          return { ok: false, state: "mismatch", why: "empty bundle baseline store " + String(baseline.store).slice(0, 8) +
                   " does not match the loaded app store " + String(app.store).slice(0, 8) };
        if (appRel) {
          var sfE = core.sameFixed(baseline.release_identity, appRel);
          if (!sfE.ok) return { ok: false, state: "mismatch", why: "empty bundle baseline release identity differs at " + sfE.field };
        }
        /* A SEASON OPENED AT ROUND 0 (2026-12-04, the 2027 rollover; owner word "Archive."): the bundle
           has no reports yet but DOES carry stored points — the rollover's own out-of-round column, and
           any act before round 1. THE ONE ASSERT applies to them exactly as it does below: the newest
           stored point must be the board the app serves. Before this a reportless bundle never carried
           a point, so the empty branch had nothing to assert; with one it would otherwise pass a stale
           column silently. Retro points are excluded for the reason given at the populated assert. */
        var ptsE = core.allPoints(bundle).filter(function (p) { return p.kind !== "retro"; });
        if (app.board && ptsE.length && ptsE[ptsE.length - 1].board !== app.board)
          return { ok: false, state: "mismatch", why: "newest stored point is board " +
                   String(ptsE[ptsE.length - 1].board).slice(0, 8) + " but the loaded board is " + String(app.board).slice(0, 8) };
        return { ok: true, state: "empty", why: bundle.season != null
          ? "no finalized round reports yet for the " + bundle.season + " season" : "no finalized round reports yet" };
      }

      // ---- POPULATED bundle ----
      var first = reports[String(rounds[0])];
      if (!first) return { ok: false, state: "mismatch", why: "bundle lists round " + rounds[0] + " but has no report for it" };
      if (baseline.board && first.board_md5_before && first.board_md5_before !== baseline.board)
        return { ok: false, state: "mismatch", why: "first report baseline board " + String(first.board_md5_before).slice(0, 8) +
                 " does not match the release baseline board " + String(baseline.board).slice(0, 8) };
      if (baseline.store && first.source_store_md5_before && first.source_store_md5_before !== baseline.store)
        return { ok: false, state: "mismatch", why: "first report baseline store does not match the release baseline store" };
      // fixed balanced_board_md5 identical across EVERY report
      for (var b = 0; b < rounds.length; b++) {
        var rb = reports[String(rounds[b])], rel = (rb || {}).release_identity || {};
        if (baseline.release_identity && baseline.release_identity.balanced_board_md5 &&
            rel.balanced_board_md5 !== baseline.release_identity.balanced_board_md5)
          return { ok: false, state: "mismatch", why: "R" + rounds[b] + " carries a different balanced_board_md5 than the baseline" };
      }
      // NO CONTINUITY LOOP. The consecutive board/store chain and the `previous_round == round - 1`
      // rule were REMOVED here on the owner's word, 2026-07-28, along with the two `integrity` flags.
      // They policed a fixed consecutive series. The board moves outside a round (the D1/D2
      // restructure did; the re-derivation and ITEM 412 will), so a chain can only be true until the
      // next such move. What replaces them is a single assert enforced at finalisation — the newest
      // stored comparison point is the live board — plus the fact that a from/to comparison states
      // its own two endpoints. Every report below is still checked for its own integrity.

      // REMOVED with the chain (2026-07-28), and NOT in the directive's enumerated list — recorded in
      // the hand-back. This required every report to carry an IDENTICAL fixed release identity to the
      // first. That is the same "one unchanging release across a fixed consecutive series" assumption
      // the chain made, and it is false for the same reason: the engine changed at D2, so R15's
      // engine_head (dc7e34b0) legitimately differs from R20's (7c452715). Left in place it fail-closes
      // the whole tab forever — it was survivable before ONLY because bridge() existed to work around
      // it, and bridge() is gone. A report keeping its OWN governing identity is deliberate
      // (round_movers.py:23); requiring them all to match contradicts that and contradicts labelling
      // model changes at all. Per-report integrity is still checked by core.integrity, and currency is
      // covered by the one assert below.

      var last = reports[String(rounds[rounds.length - 1])];
      var lastRel = last.release_identity || {};
      // as_of_round coherence (within the latest report)
      if (lastRel.as_of_round != null && lastRel.as_of_round !== last.submitted_round)
        return { ok: false, state: "mismatch", why: "latest report as_of_round " + lastRel.as_of_round + " != submitted round " + last.submitted_round };

      // The bundle's historical TERMINAL identity (the SOURCE side of any release transition): the
      // latest report's governing release + its committed terminal board/store.
      var histId = {
        release_version: lastRel.release_version, balanced_board_md5: lastRel.balanced_board_md5,
        engine_head: lastRel.engine_head, rl_model: lastRel.rl_model, fv: lastRel.fv,
        config: lastRel.config, register: lastRel.register,
        board: last.board_md5_after, store: last.source_store_md5_after, as_of_round: last.submitted_round,
      };

      // DIRECT lineage: the terminal identity already equals the loaded release (SAME lineage; no
      // transition needed). board/store must equal the loaded current; fixed pins + version + balanced
      // must equal whatever the loaded app exposes.
      var directBoard = !app.board || histId.board === app.board;
      var directStore = !app.store || histId.store === app.store;
      var directFixed = !appRel || core.sameFixed(lastRel, appRel).ok;
      var directBalanced = !app.balanced_board_md5 || histId.balanced_board_md5 === app.balanced_board_md5;
      var directVersion = !app.release_version || histId.release_version === app.release_version;
      if (directBoard && directStore && directFixed && directBalanced && directVersion) {
        /* THE CALENDAR HOLD, BROWSER SIDE — the same law staged_apply enforces on the engine side.
           A FEED round above the home-and-away season is a finals week: it is a real week of
           football and a real (player, season, round) ledger key, but it advances no ladder, so
           the loaded release contract HOLDS its as_of_round at 24 while the report that produced
           the board names the feed round it applied. The two are then legitimately different
           numbers describing the same tree, and a bare `!==` reads that as a stale bundle and
           fail-closes the whole tab. What must hold is the RELATIONSHIP: the loaded contract sits
           at the calendar round of the newest report. For every ordinary round min() is the
           identity and this is the check it always was. */
        var wantLoaded = lastRel.as_of_round == null ? null
          : Math.min(Number(lastRel.as_of_round), core.HOME_AND_AWAY_ROUNDS);
        if (appRel && appRel.as_of_round != null && wantLoaded != null && Number(appRel.as_of_round) !== wantLoaded)
          return { ok: false, state: "mismatch", why: "loaded as_of_round " + appRel.as_of_round + " != the calendar round " + wantLoaded + " of the latest report (as_of_round " + lastRel.as_of_round + ")" };
        return appRel ? { ok: true, state: "ok" } : { ok: true, state: "unanchored" };
      }

      // NOT the same lineage as the loaded release. That is now EXPECTED, not exceptional: historical
      // reports were generated under earlier releases and the board moves outside rounds. The
      // owner-approved transition is no longer consulted as a gate (see the note where `bridge()`
      // used to be) — it is read by the producer to LABEL model-change ranges.
      //
      // THE ONE ASSERT, browser side, mirroring round_finalize._newest_point_vs_live_board: the
      // NEWEST stored point must be the board the application is actually serving. Everything older
      // is history and needs no continuity. This is what keeps the removal from being a blanket
      // "always ok" — an out-of-date or foreign bundle still fails closed here.
      if (app.board) {
        // STORED points only. A retro point is the CURRENT model's re-pricing of an old round —
        // it is not a board the application ever served, and it carries no board identity of the
        // committed chain (its `board` names the in-process pricing, not a committed export). The
        // assert is about the newest point of the RECORD, so retro points are excluded; including
        // them would make the newest point a re-pricing and fail-close the tab the moment the
        // retrospective was emitted, which is the opposite of what the assert is for.
        var pts = core.allPoints(bundle).filter(function (p) { return p.kind !== "retro"; });
        var newestBoard = null;
        if (pts.length) {
          var np = pts[pts.length - 1];
          newestBoard = np.board || ((reports[String(np.id)] || {}).board_md5_after) || null;
        } else {
          newestBoard = histId.board;
        }
        if (newestBoard !== app.board)
          return { ok: false, state: "mismatch", why: "newest stored point is board " +
                   String(newestBoard).slice(0, 8) + " but the loaded board is " + String(app.board).slice(0, 8) };
      }
      return { ok: true, state: "bridged" };
    },

    /* ---- FROM/TO comparison (owner word 2026-07-28) -------------------------------------------
       Every stored point — numbered rounds plus out-of-round columns — is selectable as either end.
       Deltas are computed here from `bundle.values`, never stored, so adding a point can never
       invalidate an existing comparison and there is nothing to keep continuous. */

    /* The home-and-away season. A report round above it is a finals week, which holds the calendar
       rather than advancing it — the engine-side constant is round_movers.HOME_AND_AWAY_ROUNDS and
       staged_apply's RL_CALENDAR_ROUNDS, and this is the browser's copy of the same number. */
    HOME_AND_AWAY_ROUNDS: 24,

  /* THE SELECTOR OFFERS THE ACTIVE UNIVERSE (owner ruling 2026-08-31). `MD.universe` owns which
       points are on screen so this tab and the player card cannot disagree about what world the
       reader is in. In node — where the tests load this file with require and there is no MD — the
       whole point list is returned, which is what every existing assertion was written against, so
       the universe switch adds behaviour in the browser without moving the suite's ground. */
    points: function (bundle) {
      var U = (typeof window !== "undefined" && window.MD && window.MD.universe) || null;
      if (U) return U.points(bundle || (window.__MATCHDAY_MOVERS__ || null)).slice();
      return ((bundle || {}).points || []).slice();
    },

    /* The RAW list, universe-blind. The integrity asserts below must always see every stored point:
       "the newest stored point is the board the app serves" is a fact about the bundle, not about
       what this viewer chose to look at. */
    allPoints: function (bundle) { return ((bundle || {}).points || []).slice(); },

    /* ---- THE FINALS WEEKS, BY NAME — the browser's ONE copy of round_movers.FINALS_COLUMN_PREFIXES.
       A finals week lands as a store edit, so it arrives here as an out-of-round column, and every
       out-of-round column used to fall through to the literal string "Model change". The owner
       opened the tab after FW1 landed and reported that FW1 "doesn't even appear in the movers
       list": it did, as "Model change (MC-17)", which is unfindable and wrong twice over — it is a
       week of football, and it is not a change to the model. Keyed on the id, which the act declares
       and the validator checks, not on the label, which is prose.
       ONE TABLE (2026-10-13). This lived here AND in card.js, two literals that a test held equal to
       the engine's. card.js and history.js now read it from here, so the two cannot drift. */
    FINALS_COLUMNS: {"fw1-": "Finals Week 1", "fw2-": "Finals Week 2",
                     "fw3-": "Finals Week 3", "fw4-": "Finals Week 4", "gf-": "Grand Final"},
    finalsName: function (id) {
      var s = String(id || ""), tbl = core.FINALS_COLUMNS, keys = Object.keys(tbl);
      for (var i = 0; i < keys.length; i++) if (s.indexOf(keys[i]) === 0) return tbl[keys[i]];
      return null;
    },

    /* ---- A FINALS REPORT IS KEYED BY ITS FEED ROUND, BUT ITS POINT IS A COLUMN (2026-10-13) -----
       reports['29'] is the Grand Final; the point it produced is gf-grand-final-30-9, an out-of-round
       column with after_round 24, because the calendar holds while finals are played. "29" is a
       point id nowhere. Everything that joins a report to a point goes through these two, so the
       join is by the BOARD the report says it produced (board_md5_after == point.board), never by
       guessing that a report key is a point id. An in-season report ('24') still resolves to the
       round point '24' first, so nothing about the season proper moves. */
    reportByBoard: function (bundle, board) {
      if (!board) return null;
      var reps = (bundle || {}).reports || {}, keys = Object.keys(reps);
      for (var i = 0; i < keys.length; i++) {
        if (reps[keys[i]] && String(reps[keys[i]].board_md5_after) === String(board)) return reps[keys[i]];
      }
      return null;
    },
    /* the stored report whose terminal board IS this point: by id for a round, by board for a column. */
    storedReport: function (bundle, toId) {
      var reps = (bundle || {}).reports || {};
      if (reps[String(toId)]) return reps[String(toId)];
      var pts = core.allPoints(bundle);
      for (var i = 0; i < pts.length; i++) {
        if (String(pts[i].id) === String(toId)) return pts[i].kind === "retro" ? null : core.reportByBoard(bundle, pts[i].board);
      }
      return null;
    },
    /* the point behind an id: its own point, or — for a report key with no point of its own — the
       stored point whose board that report produced. null when neither exists. */
    pointFor: function (bundle, id) {
      var pts = core.allPoints(bundle);
      for (var i = 0; i < pts.length; i++) if (String(pts[i].id) === String(id)) return pts[i];
      var rep = ((bundle || {}).reports || {})[String(id)];
      if (rep && rep.board_md5_after) {
        for (var j = 0; j < pts.length; j++) {
          if (pts[j].kind !== "retro" && pts[j].board && String(pts[j].board) === String(rep.board_md5_after)) return pts[j];
        }
      }
      return null;
    },
    /* Is this stored point a week of FOOTBALL? A round is; a re-priced round is; a column whose board
       a weekly report produced is (that is what a finals week looks like in the record); a column the
       act NAMED as a finals week is, even in the window before its report lands. A model change is not. */
    isFootball: function (bundle, pt) {
      if (!pt) return false;
      if (pt.kind === "round" || pt.kind === "retro" || /^\d+$/.test(String(pt.id))) return true;
      if (core.finalsName(pt.id)) return true;
      return !!core.reportByBoard(bundle, pt.board);
    },
    /* A POINT'S NAME IN FOOTBALL TERMS. Short ("R24") for the strip, long ("Round 24") for a title.
       A finals column reads its week name — never "R24 · post-model", which is what a column that
       followed a model change reads and the opposite of what a week of scores is. A retro finals
       point takes its name from the point, as history.js's retroLabel does. null when the id is
       neither a point nor a report, so the caller chooses its own fallback. */
    pointName: function (bundle, id, long) {
      var pre = long ? "Round " : "R";
      var pt = core.pointFor(bundle, id);
      if (!pt) return /^\d+$/.test(String(id)) ? pre + id : null;
      var fin = core.finalsName(pt.id);
      if (fin) return fin;
      if (pt.kind === "retro") {
        var nm = String(pt.label || "").split(" · ")[0];
        var base = (nm && !/^R\d+$/.test(nm)) ? nm : (pre + pt.after_round);
        return base + (long ? " (current model)" : " · current model");
      }
      if (pt.kind === "round" || /^\d+$/.test(String(pt.id))) return pre + pt.id;
      if (pt.after_round != null) return pre + pt.after_round + " · post-model";
      return null;
    },
    /* THE PAIR A REPORT'S DELTA NAMES, in football terms: the point the report produced, and the
       previous FOOTBALL point of the stored record — the model changes between them are their own
       history lines, never named by the Round Δ pill. For the Grand Final that is "Grand Final vs
       Finals Week 4"; for R24 it is still "Round 24 vs Round 23". The pill used to print
       "Round 29 vs Round 28" by taking max(rounds < 29), two numbers that are on no fixture. */
    footballPair: function (bundle, report) {
      if (!report) return null;
      var curId = report.submitted_round != null ? report.submitted_round : report.current_round;
      var toPt = core.pointFor(bundle, curId);
      var toId = toPt ? String(toPt.id) : String(curId);
      var stored = core.allPoints(bundle).filter(function (p) { return p.kind !== "retro"; });
      var fromId = String(report.previous_round), i = -1;
      for (var k = 0; k < stored.length; k++) if (String(stored[k].id) === fromId) { i = k; break; }
      for (; i >= 0; i--) {
        if (core.isFootball(bundle, stored[i])) { fromId = String(stored[i].id); break; }
      }
      return {
        to: toId, toLabel: core.pointName(bundle, toId, true) || ("Round " + curId),
        from: fromId, fromLabel: core.pointName(bundle, fromId, true) || String(fromId),
      };
    },

    /* ---- THE SCOPE, LIFTED (owner word 2026-08-28) --------------------------------------------
       The 2026-08-21 scope pinned the tab to R22 → R23 "while the model is under ruling". The owner
       has now ruled the opposite way: the tab must NOT feature a cross-model pair, and must default
       to the LATEST round. So the default pair is the newest stored ROUND REPORT's own pair — the
       round board vs the board immediately before it (after any model changes) — which is football
       only, single-model, and carries the played/DNP facts. The full from/to selector is open again
       over every stored point; a user-chosen span that crosses model changes still gets the banner.

       THE RETROSPECTIVE HAS NOW LANDED (2026-08-29), and it changes what the honest default is.
       A stored round report measures its round under the model that was live THAT WEEK: the R24
       report was finalised before ORDER 45/46/47/48 and before the ORDER 49 blend, so its numbers
       are a superseded model's answer, and its `previous_round` is the last out-of-round column
       rather than R23 itself. The owner asked for "round 23 to 24, under the current model", and
       the newest consecutive RETRO pair is exactly that: one model on both ends, one round of
       football between them, and — because R24 re-priced reproduces the live board exactly — the
       `to` end IS the board the app is serving. So the default is the newest consecutive retro
       pair when the series is present, and the newest stored report's own pair when it is not.
       Every stored point remains selectable; a user-chosen mixed pair still gets the banner. */
    defaultPair: function (bundle) {
      var pts = core.allPoints(bundle);
      /* AND THE RETRO DEFAULT EXPIRES THE MOMENT NEW FOOTBALL LANDS. The paragraph above chose the
         retro pair on a stated condition — "because R24 re-priced reproduces the live board
         exactly, the `to` end IS the board the app is serving". Land a finals week and that
         condition is false: the newest point of the record is the finals column, the retro series
         ends one board move behind it, and defaulting there shows the owner last week's football
         under the heading of a tab he opened to see this week's. So the newest STORED round report
         wins whenever its own terminal board is the newest stored point — which is exactly the
         condition the retro default was claiming for itself. NEWEST means newest STORED point, the
         same filter the integrity assert below uses and for the same reason: the retro block is
         appended after the stored series and stays there, so `points[last]` is a fixed tail, not
         the newest thing that happened. Read that way, today's tree is unmoved — the newest stored
         point is the 30/8 store correction, which no round report produced, so the retro pair
         still wins — and it moves the day a week of football lands on top. */
      var newest = null;
      for (var z = pts.length - 1; z >= 0; z--) {
        if (pts[z].kind !== "retro") { newest = pts[z]; break; }
      }
      if (newest && newest.board) {
        var rpts = (bundle || {}).reports || {}, rnds = ((bundle || {}).rounds || []).slice();
        for (var y = rnds.length - 1; y >= 0; y--) {
          var cand = rpts[String(rnds[y])];
          /* `to` IS THE POINT, NOT THE REPORT KEY (2026-10-13). A finals report is keyed by its feed
             round ('29') but the point it produced is the column (gf-grand-final-30-9); "29" is an
             id on no point, so the To <select> fell back to its first option and the strip read
             "To R29". `newest` is the point whose board the report produced, so its id is the answer
             — and for an in-season round the point id and the report key are the same string. */
          if (cand && cand.board_md5_after === newest.board)
            return { from: String(cand.previous_round), to: String(newest.id) };
        }
      }
      var retro = [];
      for (var r = 0; r < pts.length; r++) {
        if (pts[r].kind === "retro" && pts[r].after_round != null) retro.push(pts[r]);
      }
      retro.sort(function (x, y) { return Number(x.after_round) - Number(y.after_round); });
      for (var q = retro.length - 1; q >= 1; q--) {
        if (Number(retro[q].after_round) - Number(retro[q - 1].after_round) === 1)
          return { from: String(retro[q - 1].id), to: String(retro[q].id) };
      }
      var reports = (bundle || {}).reports || {};
      var rounds = ((bundle || {}).rounds || []).slice();
      for (var i = rounds.length - 1; i >= 0; i--) {
        var rep = reports[String(rounds[i])];
        if (rep) return { from: String(rep.previous_round), to: String(rounds[i]) };
      }
      return null;
    },

    /* Is exactly ONE end of the range a current-model re-pricing? Then the difference carries the
       whole model gap between then and now, and the tab must SAY so. Retro-to-retro is a clean
       football read (one model, two dates); stored-to-stored is the historical record. A label,
       never a gate — every pair stays selectable. */
    crossesWorlds: function (bundle, fromId, toId) {
      var pts = core.points(bundle), by = {};
      for (var i = 0; i < pts.length; i++) by[String(pts[i].id)] = pts[i];
      var a = by[String(fromId)], b2 = by[String(toId)];
      if (!a || !b2) return false;
      return (a.kind === "retro") !== (b2.kind === "retro");
    },

    /* Does the selected range cross a board move that happened outside a round? If so the tab must
       SAY so — part of the difference is the model, not the players. A label, never a gate. */
    spansModelChange: function (bundle, fromId, toId) {
      var pts = core.points(bundle), ids = pts.map(function (p) { return p.id; });
      var a = ids.indexOf(String(fromId)), b = ids.indexOf(String(toId));
      if (a < 0 || b < 0) return [];
      var lo = Math.min(a, b), hi = Math.max(a, b), out = [];
      var changes = (bundle || {}).model_changes || [];
      for (var i = 0; i < changes.length; i++) {
        var bd = changes[i].between || [];
        var x = ids.indexOf(String(bd[0])), y = ids.indexOf(String(bd[1]));
        if (x >= lo && y <= hi && x >= 0 && y >= 0) out.push(changes[i]);
      }
      return out;
    },

    /* A report-shaped object for any two stored points, so every view/sort/filter below works
       unchanged. When the range exactly reproduces a STORED round report, that report is returned
       as-is — it carries the played/score facts, which a bare value diff cannot know. */
    compare: function (bundle, fromId, toId) {
      bundle = bundle || {};
      // by id for a round, by BOARD for a finals column — the stored report is the one whose terminal
      // board is the `to` point (core.storedReport), so a column id reaches its own report.
      var stored = core.storedReport(bundle, toId);
      if (stored && String(stored.previous_round) === String(fromId)) return ovApply(stored);

      var values = bundle.values || {}, players = [];
      for (var key in values) {
        if (!Object.prototype.hasOwnProperty.call(values, key)) continue;
        var rec = values[key], bp = rec.byPoint || {};
        var a = bp[String(fromId)], b = bp[String(toId)];
        if (!a || !b) continue;
        var _f = ovFactor(key);
        var av = ovScale(a.v, _f), bvv = ovScale(b.v, _f);
        var dv = (av != null && bvv != null) ? (bvv - av) : null;
        players.push({
          key: key, name: rec.name, club: rec.club, affl_team: rec.affl_team,
          pos: rec.pos, posCode: rec.posCode,
          /* PARTICIPATION IS UNKNOWN ON THIS PATH, AND SAYS SO. A from/to range is not a round: it may
             span several rounds and any number of out-of-round board moves, so there is no single
             played/DNP fact to state. All three fields are null — the ABSENT sentinel, not `false` —
             and core.participation() resolves them to "not recorded". `dnp: false` used to sit here and
             the renderer's two-branch truthiness test printed DNP for every row on this path (the blind
             review's Phase-0 bug, located at UI_PARKED_2026-08-21 item 6). This repo already wrote the
             rule against itself in ui/app/history.js:49 — "it fails SAFE — an unrecognised shape yields
             'not recorded', never a DNP." */
          played: null, dnp: null, score: null,
          prev_value: av, cur_value: bvv, value_change: dv,
          value_change_pct: (dv != null && av) ? Math.round(dv / av * 10000) / 100 : null,
          prev_rank: a.rank, cur_rank: b.rank,
          rank_change: (a.rank != null && b.rank != null) ? (a.rank - b.rank) : null,
          prev_pos_rank: a.pos_rank, cur_pos_rank: b.pos_rank,
          pos_rank_change: (a.pos_rank != null && b.pos_rank != null) ? (a.pos_rank - b.pos_rank) : null,
        });
      }
      players.sort(function (x, y) { return x.key < y.key ? -1 : x.key > y.key ? 1 : 0; });

      /* ONE ROUND OF FOOTBALL, RE-PRICED. When both ends are retro points exactly one round apart,
         the range IS round `to.after_round` — so the participation facts are known after all, and
         they are football, not model: whether a man played that round and what he scored does not
         depend on which engine priced him. They are read from that round's own stored report, so the
         default view keeps the played/DNP chips, the scores and the two filters it would otherwise
         lose to the generic "not recorded". Any other range (multi-round, mixed-world, spanning an
         out-of-round column) is left as it was — genuinely unknown, and saying so. */
      var pts = core.points(bundle), byId = {};
      for (var pi = 0; pi < pts.length; pi++) byId[String(pts[pi].id)] = pts[pi];
      var pf = byId[String(fromId)], pt = byId[String(toId)];
      var oneRound = pf && pt && pf.kind === "retro" && pt.kind === "retro" &&
                     pf.after_round != null && pt.after_round != null &&
                     Number(pt.after_round) - Number(pf.after_round) === 1;
      var facts = null, played_count = null, dnp_count = null;
      if (oneRound) {
        var rr = (bundle.reports || {})[String(pt.after_round)];
        if (rr && Number(rr.submitted_round) === Number(pt.after_round)) {
          facts = {};
          for (var ri = 0; ri < (rr.players || []).length; ri++) {
            var rp = rr.players[ri];
            facts[rp.key] = { played: rp.played, dnp: rp.dnp, score: rp.score };
          }
          played_count = (rr.views || {}).played_count;
          dnp_count = (rr.views || {}).dnp_count;
        }
      }
      if (facts) {
        for (var fi = 0; fi < players.length; fi++) {
          var fx = facts[players[fi].key];
          if (fx) { players[fi].played = fx.played; players[fi].dnp = fx.dnp; players[fi].score = fx.score; }
        }
      }

      function rankView(field, desc) {
        var e = players.filter(function (p) { return p[field] != null; });
        e.sort(function (x, y) {
          var d = desc ? y[field] - x[field] : x[field] - y[field];
          if (d) return d;
          var cv = (y.cur_value || 0) - (x.cur_value || 0);
          return cv || (x.key < y.key ? -1 : 1);
        });
        return e.slice(0, 50).map(function (p) { return p.key; });
      }
      return {
        kind: "weekly_movers_report", synthetic: true,
        submitted_round: toId, previous_round: fromId,
        players: players, player_count: players.length,
        views: {
          value_risers: rankView("value_change", true), value_fallers: rankView("value_change", false),
          rank_risers: rankView("rank_change", true), rank_fallers: rankView("rank_change", false),
          played_count: played_count, dnp_count: dnp_count,
        },
      };
    },

    /* Deterministic comparator: primary movement field (dir), then current value desc, then key asc. */
    cmp: function (field, dir) {
      var sgn = dir === "asc" ? 1 : -1;
      return function (a, b) {
        var av = a[field], bv = b[field];
        var an = (av === null || av === undefined), bn = (bv === null || bv === undefined);
        if (an && bn) { /* both null */ }
        else if (an) return 1;   // nulls sort last regardless of dir
        else if (bn) return -1;
        else if (av !== bv) return sgn * (av < bv ? -1 : 1);
        var acv = a.cur_value == null ? -Infinity : a.cur_value;
        var bcv = b.cur_value == null ? -Infinity : b.cur_value;
        if (acv !== bcv) return bcv - acv;              // current value descending
        return a.key < b.key ? -1 : (a.key > b.key ? 1 : 0);  // stable key ascending
      };
    },

    filter: function (players, f) {
      f = f || {};
      return players.filter(function (p) {
        // #139 item 5: match on the CANONICAL club key. The stored reports carry both authored
        // spellings of the Free-Agents pool, so an exact-string match selected only part of it.
        // #232: ownership comes from the live sidecar, not the row's baked affl_team. The movers
        // bundle's ownership is NOT history — round_movers.py:279 builds it by copying the store's
        // CURRENT affl_team at bake time, with no round dimension, so it was never "his club as at
        // R15". Keeping it would preserve a stale copy, not a record. Every mover row is keyed, so
        // this resolves without the name bridge.
        if (f.club && (canonTeam(ownClub(p)) || "—") !== (canonTeam(f.club) || "—")) return false;
        if (f.pos && p.pos !== f.pos) return false;
        /* PARTICIPATION IS TRI-STATE, NOT A TRUTHINESS TEST (Phase-0 bug, UI review 2026-08-10).
           `played === true` is played; `played === false` is a proven DNP; `played == null` is NOT
           RECORDED — the from/to path (core.compare) cannot know a participation fact for a range
           that is not a single stored round, so it emits null and must not be read as "did not play".
           The old `f.status === "dnp" && p.played` swept every null row into the DNP bucket, which is
           the filter-side twin of the renderer bug at :~700. See core.participation() below and the
           law this repo already wrote for itself in ui/app/history.js:49. */
        if (f.status === "played" && p.played !== true) return false;
        if (f.status === "dnp" && p.played !== false) return false;
        if (f.status === "unrecorded" && p.played != null) return false;
        return true;
      });
    },

    /* THE TRI-STATE, in one place so the renderer, the filter and the counts cannot drift apart.
       Returns "played" | "dnp" | "unrecorded". A stored round report carries the real participation
       facts; a synthetic from/to comparison carries none and says so. */
    participation: function (p) {
      if (!p) return "unrecorded";
      if (p.played === true) return "played";
      if (p.played === false || p.dnp === true) return "dnp";
      return "unrecorded";
    },

    /* The rows for a named view (value/rank risers/fallers, or all), filtered + deterministically sorted. */
    viewRows: function (report, view, f) {
      var players = core.filter(report.players || [], f);
      var spec = {
        value_risers: ["value_change", "desc"], value_fallers: ["value_change", "asc"],
        rank_risers: ["rank_change", "desc"], rank_fallers: ["rank_change", "asc"],
        all: ["cur_value", "desc"],
      }[view] || ["cur_value", "desc"];
      return players.slice().sort(core.cmp(spec[0], spec[1]));
    },

    /* The four summary headline movers (largest value inc/dec, largest overall-rank imp/decline). */
    summary: function (report) {
      var P = report.players || [];
      function top(field, dir) {
        var s = P.slice().sort(core.cmp(field, dir));
        return s.length ? s[0] : null;
      }
      return {
        value_increase: top("value_change", "desc"),
        value_decrease: top("value_change", "asc"),
        rank_improve: top("rank_change", "desc"),
        rank_decline: top("rank_change", "asc"),
      };
    },
  };

  /* ---- browser view ------------------------------------------------------------------------ */
  function makeView(MD) {
    var fmt = MD.fmt;
    var state = { round: null, from: null, to: null, view: "value_risers", club: null, pos: null, status: null, sort: null, dir: "desc" };

    function bundle() { return (typeof window !== "undefined" && window.__MATCHDAY_MOVERS__) || null; }

    /* The identity of the working board the app is CURRENTLY loaded at — the lineage anchor. Prefers
       the FULL release contract (stamp.release: full-length board/store + fixed pins) so lineage is
       validated against verified identity, not the abbreviated stamp fields. */
    function appIdentity() {
      var w = (typeof window !== "undefined") && window.__MATCHDAY_WORKING__;
      var st = w && w.stamp;
      if (!st) return null;
      var rel = st.release || null;
      // board/store/balanced/release_version are exposed in FULL by the stamp; engine_head/register may
      // be truncated (the transition destination check tolerates a prefix). Prefer the full release
      // contract (stamp.release) when present.
      return {
        board: (rel && rel.board) || st.srcmd5 || st.board,
        store: (rel && rel.store) || st.store_md5 || st.store,
        balanced_board_md5: (rel && rel.balanced_board_md5) || st.balanced_board_md5,
        release_version: (rel && rel.release_version) || st.releaseVersion || st.tag,
        engine_head: (rel && rel.engine_head) || st.engine,
        register: (rel && rel.register) || st.register,
        as_of_round: (rel && rel.as_of_round != null) ? rel.as_of_round : st.asOfRound,
        release: rel,
      };
    }

    /* The owner-approved provenance transition the browser loads alongside the working board + bundle. */
    function transitionRecord() { return (typeof window !== "undefined" && window.__MATCHDAY_TRANSITION__) || null; }

    function availableRounds(b) { return (b && b.rounds) ? b.rounds.slice() : []; }

    function reportFor(b, rnd) { return b && b.reports ? b.reports[String(rnd)] : null; }

    /* HONEST empty state — no finalized round reports yet. This is NOT an integrity alarm and NOT
       scratch data; a fresh baseline (e.g. Round 14) app renders exactly this. */
    function emptyState(holder, why) {
      var box = fmt.el("div", "moversempty");
      box.innerHTML = "<h1>Movers — no finalized round reports yet</h1>" +
        "<p>Weekly movers appear here once a round's scores are applied and <b>finalized</b>. There are " +
        "no finalized round reports on this build, so the view is intentionally empty rather than " +
        "showing placeholder or scratch data.</p>" +
        '<p class="mono">' + fmt.esc(why || "no finalized round reports") + "</p>" +
        // a season opened at round 0 says where the closed season went (owner word 2026-12-04, "Archive.")
        ((bundle() || {}).season != null
          ? "<p>Earlier seasons' weekly movers and player histories are kept as read-only archives " +
            '(<span class="mono">data/archive/movers_' + fmt.esc(String(Number(bundle().season) - 1)) + ".js</span>).</p>"
          : "");
      holder.appendChild(box);
    }

    function failState(holder, why) {
      var box = fmt.el("div", "failclosed");
      box.innerHTML = "<h1>■ Movers unavailable — integrity check failed</h1>" +
        "<p>The Movers view renders only a movers report whose transaction committed and whose board " +
        "identities sit on the SAME lineage as the loaded application. This bundle did not pass the " +
        "lineage / integrity check, so nothing is shown rather than showing stale, out-of-lineage or " +
        "partial data.</p>" +
        '<p class="mono">reason: ' + fmt.esc(why) + "</p>";
      holder.appendChild(box);
    }

    function metaStrip(report) {
      var s = fmt.el("div", "strip moversmeta");
      var rel = report.release_identity || {};
      // tri-state participation, counted off the report's own rows (see the table footer note).
      var tal = { played: 0, dnp: 0, unrecorded: 0 };
      (report.players || []).forEach(function (p) { tal[core.participation(p)] += 1; });
      var hasPart = !!(tal.played || tal.dnp);
      // point display in FOOTBALL terms (core.pointName): a round number as itself; a finals column
      // as its week name; a retro point as "R23 · current model"; a model-change point as the round
      // whose board it updated ("R23 · post-model") — the MC ids live on the selector. A stored
      // finals report names its round as the feed round ('29'), which pointName resolves to the
      // column that report produced, so the strip reads "To Grand Final · baseline Finals Week 4"
      // rather than "To R29 · baseline R24 · post-model".
      var _pt = function (id) { return core.pointName(bundle(), id, false) || "prior board"; };
      s.innerHTML =
        '<span class="lbl">To</span><b class="num">' + _pt(report.submitted_round) + "</b>" +
        '<span class="lbl">baseline</span><b class="num">' + _pt(report.previous_round) + "</b>" +
        '<span class="lbl">players</span><b class="num">' + fmt.n(report.player_count) + "</b>" +
        (hasPart
          ? '<span class="lbl">played</span><b class="num">' + fmt.n(tal.played) + "</b>" +
            '<span class="lbl">DNP</span><b class="num">' + fmt.n(tal.dnp) + "</b>"
          : '<span class="lbl">participation</span><b class="num">not recorded</b>');
      return s;
    }

    /* Display name for a stored point: rounds as themselves, finals weeks by name (the ONE table,
       core.FINALS_COLUMNS), out-of-round boards as their MC-N id (the ledger behind each ID is
       ui/MAINTAINER.md — the verbose labels render nowhere). Model changes keep the de-bloated label
       they were given: the finals name is a name for football, it does not put process back on the
       page. */
    function pointLabel(b, p) {
      if (p.kind === "retro") return p.label || ("R" + p.after_round + " · current model");
      if (p.kind === "round" || /^\d+$/.test(String(p.id))) return "Round " + p.id;
      const fin = core.finalsName(p.id);
      if (fin) return fin;
      const list = (b || {}).model_changes || [];
      for (let i = 0; i < list.length; i++) {
        if (String((list[i].between || [])[1]) === String(p.id)) return "Model change (MC-" + (i + 1) + ")";
      }
      return "Model change";
    }

    function roundSelect(b, report) {
      const wrap = fmt.el("div", "strip moversbar");
      const pts = core.points(b);

      // TWO dropdowns — compare any two stored points. Rounds and out-of-round columns (e.g. the
      // post-restructure board) are equally selectable; the tab no longer assumes a fixed series.
      function pointSel(which, selected) {
        const sel = fmt.el("select", "boardsel");
        let found = false;
        pts.forEach(function (p) {
          const o = fmt.el("option", "", pointLabel(b, p));
          o.value = String(p.id); if (String(p.id) === String(selected)) { o.selected = true; found = true; }
          sel.appendChild(o);
        });
        // THE SELECT NEVER LIES (2026-10-13): the pair on screen is the pair in the selects. In the
        // window after a model change the default is a retro pair, which the all-in universe does
        // not list — the select then showed its first option while the table showed r28 -> r29. The
        // selected point is always an option, whatever universe the reader chose.
        if (!found && selected != null) {
          const extra = core.allPoints(b).filter(function (p) { return String(p.id) === String(selected); })[0];
          if (extra) {
            const o = fmt.el("option", "", pointLabel(b, extra));
            o.value = String(extra.id); o.selected = true; sel.appendChild(o);
          }
        }
        sel.addEventListener("change", function () {
          state[which] = sel.value; state.sort = null; render(MD.__moversHolder);
        });
        return sel;
      }
      wrap.appendChild(fmt.el("span", "lbl", "From"));
      wrap.appendChild(pointSel("from", state.from));
      wrap.appendChild(fmt.el("span", "lbl", "To"));
      wrap.appendChild(pointSel("to", state.to));
      // view toggle (value risers/fallers, rank risers/fallers, all)
      const seg = fmt.el("div", "seg");
      [["value_risers", "Value risers"], ["value_fallers", "Value fallers"], ["rank_risers", "Rank risers"],
       ["rank_fallers", "Rank fallers"], ["all", "All players"]].forEach(function (d) {
        const btn = fmt.el("button", state.view === d[0] ? "on" : "", d[1]);
        btn.addEventListener("click", function () { state.view = d[0]; state.sort = null; render(MD.__moversHolder); });
        seg.appendChild(btn);
      });
      wrap.appendChild(seg);
      return wrap;
    }

    function filterBar(report) {
      const row = fmt.el("div", "strip moversfilters");
      row.appendChild(fmt.el("span", "lbl", "Filter"));
      // club
      // #139 item 5: key the dropdown by the CANONICAL club name so the two authored spellings of the
      // Free-Agents pool collapse to one entry that selects the whole pool.
      const clubs = {}; (report.players || []).forEach(function (p) {
        const c = canonTeam(ownClub(p)); if (c) clubs[c] = 1;   // #232: live ownership
      });
      const csel = fmt.el("select", "boardsel");
      csel.appendChild(new Option("All clubs", ""));
      Object.keys(clubs).sort().forEach(function (c) { const o = new Option(fmt.club(c), c); if (c === state.club) o.selected = true; csel.appendChild(o); });
      csel.addEventListener("change", function () { state.club = csel.value || null; render(MD.__moversHolder); });
      row.appendChild(csel);
      // position
      const poss = {}; (report.players || []).forEach(function (p) { if (p.pos) poss[p.pos] = 1; });
      const psel = fmt.el("select", "boardsel");
      psel.appendChild(new Option("All positions", ""));
      Object.keys(poss).sort().forEach(function (c) { const o = new Option(c, c); if (c === state.pos) o.selected = true; psel.appendChild(o); });
      psel.addEventListener("change", function () { state.pos = psel.value || null; render(MD.__moversHolder); });
      row.appendChild(psel);
      // played / DNP / not recorded — the same tri-state the cells render.
      const stseg = fmt.el("div", "seg");
      const anyPart = (report.players || []).some(function (p) { return p.played != null; });
      [["", "All"], ["played", "Played"], ["dnp", "DNP"], ["unrecorded", "Not recorded"]].forEach(function (d) {
        const btn = fmt.el("button", (state.status || "") === d[0] ? "on" : "", d[1]);
        if (d[0] && d[0] !== "unrecorded" && !anyPart) {
          // no participation facts in this comparison -> the two football buttons are inert and say so
          btn.disabled = true; btn.classList.add("lensoff");
          btn.style.opacity = ".3"; btn.style.cursor = "not-allowed"; btn.style.textDecoration = "line-through";
          btn.title = "This comparison carries no played/DNP facts, so there is nothing to filter on.";
        } else {
          btn.addEventListener("click", function () { state.status = d[0] || null; render(MD.__moversHolder); });
        }
        stseg.appendChild(btn);
      });
      row.appendChild(stseg);
      return row;
    }

    function card(label, p, kind) {
      const c = fmt.el("div", "movercard");
      if (!p) { c.innerHTML = '<div class="mcl">' + label + '</div><div class="mcv">—</div>'; return c; }
      const isVal = kind === "value";
      const d = isVal ? p.value_change : p.rank_change;
      c.innerHTML = '<div class="mcl">' + label + "</div>" +
        '<div class="mcn">' + fmt.esc(p.name) + "</div>" +
        '<div class="mcv ' + fmt.cls(d) + '">' + (isVal ? fmt.signed(d) : (fmt.signed(d) + " places")) + "</div>" +
        '<div class="mcs num">' + (isVal ? (fmt.n(p.prev_value) + " → " + fmt.n(p.cur_value))
                                          : ("rank " + fmt.n(p.prev_rank) + " → " + fmt.n(p.cur_rank))) + "</div>";
      c.addEventListener("click", function () { MD.go("card", p.key); });
      c.style.cursor = "pointer";
      return c;
    }

    function summaryCards(report) {
      const s = core.summary(report);
      const grid = fmt.el("div", "movercards");
      grid.appendChild(card("Largest value increase", s.value_increase, "value"));
      grid.appendChild(card("Largest value decrease", s.value_decrease, "value"));
      grid.appendChild(card("Largest rank improvement", s.rank_improve, "rank"));
      grid.appendChild(card("Largest rank decline", s.rank_decline, "rank"));
      return grid;
    }

    function table(report) {
      let rows = core.viewRows(report, state.view, { club: state.club, pos: state.pos, status: state.status });
      var total = rows.length;
      // the focused views show the headline movers (not the whole ~800 board); "All players" is the
      // complete sortable/filterable table. Keeps the default view from overwhelming, per the spec.
      if (state.view !== "all" && !state.sort) rows = rows.slice(0, 60);
      if (state.sort) rows = rows.slice().sort(core.cmp(state.sort, state.dir));
      const wrap = fmt.el("div", "movertable");
      const head = fmt.el("div", "moverhead");
      const cols = [["cur_rank", "Rank"], ["name", "Player"], ["played", "P/DNP"], ["cur_value", "Value"],
                    ["value_change", "Δ value"], ["value_change_pct", "Δ%"], ["rank_change", "Δ rank"],
                    ["pos_rank_change", "Δ pos"]];
      cols.forEach(function (c) {
        const h = fmt.el("div", "mh" + (c[0] === "name" ? " l" : " r"), c[1]);
        h.setAttribute("data-sort", c[0]);
        h.addEventListener("click", function () {
          if (state.sort === c[0]) state.dir = state.dir === "desc" ? "asc" : "desc";
          else { state.sort = c[0]; state.dir = "desc"; }
          render(MD.__moversHolder);
        });
        head.appendChild(h);
      });
      wrap.appendChild(head);
      const body = fmt.el("div", "moverrows");
      rows.forEach(function (p) {
        /* TRI-STATE PARTICIPATION CELL. played / DNP / not recorded — never a two-branch truthiness
           test, which is what printed DNP on every synthetic from/to row. The "not recorded" cell
           carries its reason on hover and is styled as the neutral `na` pill, not the DNP one. */
        const part = core.participation(p);
        const pcell = part === "played"
          ? '<span class="pill up">PLAYED ' + fmt.n(p.score) + "</span>"
          : part === "dnp"
            ? '<span class="pill na">DNP</span>'
            : '<span class="pill na">—</span>';
        const r = fmt.el("div", "moverrow" + (part === "dnp" ? " dnp" : ""));
        r.setAttribute("data-key", p.key);
        r.setAttribute("data-participation", part);
        r.innerHTML =
          '<div class="mr rank num">' + fmt.n(p.cur_rank) + "</div>" +
          '<div class="mr who"><span class="nm">' + fmt.esc(p.name) + "</span>" +
            '<span class="sub">' + fmt.esc(p.pos || "—") + " · " +
              fmt.esc(ownClub(p) ? MD.ownership.labelOf(p) : fmt.club(p.club || "—")) + "</span></div>" +
          '<div class="mr pdn">' + pcell + "</div>" +
          '<div class="mr val num">' + fmt.n(p.cur_value) + "</div>" +
          '<div class="mr dv"><span class="pill ' + fmt.cls(p.value_change) + '">' + fmt.signed(p.value_change) + "</span></div>" +
          '<div class="mr dvp num ' + fmt.cls(p.value_change) + '">' + (p.value_change_pct == null ? "—" : (p.value_change_pct > 0 ? "+" : "") + p.value_change_pct.toFixed(1) + "%") + "</div>" +
          '<div class="mr dr"><span class="pill ' + fmt.cls(p.rank_change) + '">' + fmt.signed(p.rank_change) + "</span></div>" +
          '<div class="mr dpr num ' + fmt.cls(p.pos_rank_change) + '">' + fmt.signed(p.pos_rank_change) + "</div>";
        r.addEventListener("click", function () { MD.go("card", p.key); });
        body.appendChild(r);
      });
      wrap.appendChild(body);
      /* Participation tally counted over the report's OWN rows, tri-state. The stored views'
         played_count/dnp_count are null on a synthetic comparison, so reading them printed "— played
         · — DNP" beside a table of rows that all said DNP. Counting here keeps the footer and the
         cells the same three states, and a comparison with no participation facts says so in words. */
      const tally = { played: 0, dnp: 0, unrecorded: 0 };
      (report.players || []).forEach(function (p) { tally[core.participation(p)] += 1; });
      const partTxt = (tally.played || tally.dnp)
        ? '<span class="num">' + fmt.n(tally.played) + "</span> played · " +
          '<span class="num">' + fmt.n(tally.dnp) + "</span> DNP" +
          (tally.unrecorded ? " · <span class=\"num\">" + fmt.n(tally.unrecorded) + "</span> not recorded" : "")
        : "participation not recorded for this comparison";
      const count = fmt.el("div", "movercount", fmt.n(rows.length) + " of " + fmt.n(total) +
        " shown · " + partTxt +
        (state.view !== "all" && !state.sort && total > rows.length ? " · switch to <b>All players</b> for the complete table" : ""));
      wrap.appendChild(count);
      return wrap;
    }

    function render(holder) {
      MD.__moversHolder = holder;
      holder.innerHTML = "";
      const b = bundle();
      // LINEAGE first: anchor the whole bundle to the loaded application before touching a report. A
      // populated historical bundle on a DIFFERENT current release is bridged only by the owner-approved
      // provenance transition (fail-closed inside core.lineage).
      const lin = core.lineage(b, appIdentity(), transitionRecord());
      if (lin.state === "empty") { emptyState(holder, lin.why); return; }   // honest empty, not an alarm
      if (!lin.ok) { failState(holder, lin.why); return; }                  // out-of-lineage -> fail closed
      // FROM/TO default (owner word 2026-08-28): the LATEST round's stored report — the round board
      // vs the board immediately before it, single-model, football only. User selections stick.
      const pts = core.points(b);
      // the no-report fallback picks from STORED points only — defaulting to a retro pair would open
      // the tab on a re-pricing rather than on the record.
      const stored = pts.filter(function (p) { return p.kind !== "retro"; });
      if (state.to == null || state.from == null) {
        const dp = core.defaultPair(b);
        if (dp) { state.from = dp.from; state.to = dp.to; }
        else if (stored.length >= 2) { state.to = stored[stored.length - 1].id; state.from = stored[stored.length - 2].id; }
        else if (stored.length === 1) { state.to = stored[0].id; state.from = stored[0].id; }
      }
      const report = core.compare(b, state.from, state.to);
      // A synthetic comparison carries no committed-report identity; only a STORED report is checked.
      if (!report.synthetic) {
        const intg = core.integrity(report, b);
        if (!intg.ok) { failState(holder, intg.why); return; }
      } else if (!report.players.length) {
        failState(holder, "no players are recorded at both selected points"); return;
      }
      holder.appendChild(roundSelect(b, report));
      if (core.crossesWorlds(b, state.from, state.to)) {
        holder.appendChild(fmt.el("div", "note modelchange",
          "One end is priced under the current model and the other is the board as it stood — " +
          "this difference carries the model gap, not just football."));
      }
      const spans = core.spansModelChange(b, state.from, state.to);
      if (spans.length) {
        holder.appendChild(fmt.el("div", "note modelchange",
          "Includes " + spans.length + " model change" + (spans.length === 1 ? "" : "s") +
          " — part of the movement is the model, not football."));
      }
      holder.appendChild(metaStrip(report));
      holder.appendChild(summaryCards(report));
      holder.appendChild(filterBar(report));
      holder.appendChild(table(report));
    }

    return { render: render, core: core, _state: state };
  }

  /* ---- registration: browser (window.MD) + node (module.exports for tests) ----------------- */
  if (typeof window !== "undefined") {
    window.MD = window.MD || {};
    // defer construction until MD.fmt exists (script order guarantees it, but be safe)
    window.MD.movers = (window.MD.fmt) ? makeView(window.MD) : { render: function (h) { window.MD.movers = makeView(window.MD); window.MD.movers.render(h); }, core: core };
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = { core: core, makeView: makeView };
  }
})(this);
