/* UI — unit tests for the MOVERS view's pure logic (integrity, LINEAGE anchoring, sort, filters).
   Run:  node ui/tests/movers.test.js      (exit 0 = all pass, exit 1 = a failure)
   Exercises the EXACT dual-target functions the browser runs (ui/app/movers.js core). Validates the
   committed PRODUCTION bundle (ui/data/movers.js — the owner-authorised R15-R19 history, ITEM 408 Items
   6-7 Option A, bridged to the current accepted release by the owner-approved fail-closed provenance
   transition ui/data/movers_transition.js) and the R15-R19 SCRATCH EVIDENCE bundle
   (session_2026-07-20/live_scoring_catchup/movers_bundle_scratch.js). Browser-integration + styling +
   player-link + screenshot evidence is produced by ui/tools/movers_ui_check.mjs (headless Chromium). */
var M = require("../app/movers.js");
var core = M.core;
var fs = require("fs"), path = require("path");

var fails = 0, n = 0;
function ok(cond, label) { n++; if (cond) console.log("  [PASS] " + label); else { fails++; console.log("  [FAIL] " + label); } }
function eq(got, want, label) { ok(JSON.stringify(got) === JSON.stringify(want), label + "  (got " + JSON.stringify(got) + ")"); }

function mkReport(over) {
  var base = {
    kind: "weekly_movers_report", submitted_round: 16, previous_round: 15,
    board_md5_before: "b15", board_md5_after: "b16",
    source_store_md5_before: "s15", source_store_md5_after: "s16",
    release_identity: { release_version: "candidate:270a2c5f", as_of_round: 16 },
    integrity: { players_unique: true, coverage_full: true, board_after_matches_committed: true },
    views: { played_count: 3, dnp_count: 1 },
    players: [
      { key: "a", name: "A", affl_team: "X", pos: "Mid", played: true, dnp: false, score: 120, cur_value: 900, prev_value: 800, value_change: 100, value_change_pct: 12.5, cur_rank: 1, prev_rank: 3, rank_change: 2, prev_pos_rank: 2, cur_pos_rank: 1, pos_rank_change: 1 },
      { key: "b", name: "B", affl_team: "Y", pos: "Ruck", played: true, dnp: false, score: 0, cur_value: 500, prev_value: 560, value_change: -60, value_change_pct: -10.7, cur_rank: 4, prev_rank: 2, rank_change: -2, prev_pos_rank: 1, cur_pos_rank: 2, pos_rank_change: -1 },
      { key: "c", name: "C", affl_team: "X", pos: "Mid", played: true, dnp: false, score: 70, cur_value: 700, prev_value: 700, value_change: 0, value_change_pct: 0, cur_rank: 2, prev_rank: 1, rank_change: -1, prev_pos_rank: 1, cur_pos_rank: 2, pos_rank_change: -1 },
      { key: "d", name: "D", affl_team: "Y", pos: "Fwd", played: false, dnp: true, score: null, cur_value: 650, prev_value: 640, value_change: 10, value_change_pct: 1.6, cur_rank: 3, prev_rank: 5, rank_change: 2, prev_pos_rank: 3, cur_pos_rank: 2, pos_rank_change: 1 },
    ],
  };
  return Object.assign(base, over || {});
}

/* The FIXED release-baseline identity (immutable across weekly rounds; balanced_board_md5 is the fixed
   present-lens baseline anchor, not a final full-board hash). */
var FIX = { release_version: "v2.11-present-lens-baseline", balanced_board_md5: "06d8af60", engine_head: "40f43772",
            rl_model: "a5fd3d7d", fv: "de4c7ec3", config: "c2d233ae", register: "652d83e8" };
function mkRel(rn, board, store, over) {
  return Object.assign({}, FIX, { board: board, store: store, as_of_round: rn }, over || {});
}
function mkApp(rn, board, store, relOver) { return { board: board, store: store, release: mkRel(rn, board, store, relOver) }; }

/* A minimal coherent two-round bundle: baseline board B0/store S0; R15 (B0->B1), R16 (B1->B2). */
function mkBundle(over) {
  function rep(rn, bb, ba, sb, sa) {
    return { kind: "weekly_movers_report", submitted_round: rn, previous_round: rn - 1,
             board_md5_before: bb, board_md5_after: ba, source_store_md5_before: sb, source_store_md5_after: sa,
             release_identity: mkRel(rn, ba, sa),
             integrity: { players_unique: true, coverage_full: true, board_after_matches_committed: true },
             views: { played_count: 1, dnp_count: 0 }, player_count: 1,
             players: [{ key: "a", name: "A", played: true, dnp: false, cur_value: 100, value_change: 1, rank_change: 0, pos_rank_change: 0 }] };
  }
  var b = {
    kind: "matchday_movers_bundle", rounds: [15, 16],
    baseline: { as_of_round: 14, board: "B0", store: "S0", release_identity: mkRel(14, "B0", "S0") },
    reports: { "15": rep(15, "B0", "B1", "S0", "S1"), "16": rep(16, "B1", "B2", "S1", "S2") },
  };
  return Object.assign(b, over || {});
}
var APP = mkApp(16, "B2", "S2");   // loaded app: current board B2, store S2, on the release lineage

console.log("MOVERS-VIEW TESTS\n  " + "-".repeat(60));

// integrity: valid passes; each failure mode fail-closes
ok(core.integrity(mkReport()).ok, "valid report passes integrity");
ok(!core.integrity(null).ok, "null report fails closed");
ok(!core.integrity(mkReport({ board_md5_after: null })).ok, "missing committed board id fails closed");
ok(!core.integrity(mkReport({ release_identity: null })).ok, "missing release identity fails closed");
ok(!core.integrity(mkReport({ integrity: { board_after_matches_committed: false } })).ok, "board mismatch fails closed");
var dup = mkReport(); dup.players = dup.players.concat([dup.players[0]]);
ok(!core.integrity(dup).ok, "duplicate player rows fail closed");

// ---- FULL release-lineage anchoring (directive D; owner ruling on balanced_board_md5) --------
// coherent populated bundle against the loaded release -> ok
eq([core.lineage(mkBundle(), APP).ok, core.lineage(mkBundle(), APP).state], [true, "ok"], "coherent bundle passes full-identity lineage");
// EMPTY coherent bundle -> honest empty state (validated vs the loaded app first)
var emptyOk = { kind: "matchday_movers_bundle", rounds: [], reports: {}, baseline: { as_of_round: 14, board: "B0", store: "S0", release_identity: mkRel(14, "B0", "S0") }, integrity: {} };
eq([core.lineage(emptyOk, mkApp(14, "B0", "S0")).ok, core.lineage(emptyOk, mkApp(14, "B0", "S0")).state], [true, "empty"], "empty bundle on the loaded lineage -> honest empty state");
// A SEASON OPENED AT ROUND 0 (2026-12-04): no reports, but the rollover's column is a stored point.
// THE ONE ASSERT reaches it — the newest stored point must be the loaded board — both directions.
var season0 = clone(emptyOk); season0.season = 2027;
season0.points = [{ id: "season-open", kind: "out_of_round", after_round: 0, board: "B0" }];
eq([core.lineage(season0, mkApp(0, "B0", "S0")).ok, core.lineage(season0, mkApp(0, "B0", "S0")).state], [true, "empty"],
   "a season opened at round 0 whose newest stored point IS the loaded board -> honest empty state");
var season0stale = clone(season0); season0stale.points[0].board = "B-OLD";
eq([core.lineage(season0stale, mkApp(0, "B0", "S0")).ok, core.lineage(season0stale, mkApp(0, "B0", "S0")).state], [false, "mismatch"],
   "NON-VACUITY: a reportless season whose newest stored point is NOT the loaded board fails closed");
// EMPTY bundle on the WRONG lineage fails closed (empty 270a2c5f bundle vs a DIFFERENT baseline board)
var emptyDf = { kind: "matchday_movers_bundle", rounds: [], reports: {}, baseline: { as_of_round: 14, board: "270a2c5f", store: "968de0c7", release_identity: mkRel(14, "270a2c5f", "968de0c7") }, integrity: {} };
var eMis = core.lineage(emptyDf, mkApp(14, "06d8af60", "otherstore"));
ok(!eMis.ok && eMis.state === "mismatch", "empty 270a2c5f bundle vs a different baseline board fails closed (not empty state)");
// same board, WRONG store (current-store mismatch)
ok(core.lineage(mkBundle(), mkApp(16, "B2", "SXX")).ok, "same newest board, differing store: displayed (transition is no longer a gate)");
// same board/store, WRONG release_version
ok(core.lineage(mkBundle(), mkApp(16, "B2", "S2", { release_version: "v9.9" })).ok, "differing release_version: displayed (enforcement removed)");
// WRONG engine / fv / config / register
ok(core.lineage(mkBundle(), mkApp(16, "B2", "S2", { engine_head: "deadbeef" })).ok, "differing engine_head: displayed (enforcement removed)");
ok(core.lineage(mkBundle(), mkApp(16, "B2", "S2", { fv: "deadbeef" })).ok, "differing fv: displayed (enforcement removed)");
ok(core.lineage(mkBundle(), mkApp(16, "B2", "S2", { config: "deadbeef" })).ok, "differing config: displayed (enforcement removed)");
ok(core.lineage(mkBundle(), mkApp(16, "B2", "S2", { register: "deadbeef" })).ok, "differing register: displayed (enforcement removed)");
// THE ONE ASSERT that replaced all of the above — non-vacuity, both directions:
ok(!core.lineage(mkBundle(), mkApp(16, "BXX", "S2")).ok, "ONE ASSERT: newest stored point != loaded board fails closed");
ok(core.lineage(mkBundle(), mkApp(16, "B2", "S2")).ok, "ONE ASSERT: newest stored point == loaded board passes");
// a report carrying a DIFFERENT balanced_board_md5 than the fixed baseline
var badBB = mkBundle(); badBB.reports["16"].release_identity.balanced_board_md5 = "ffffffff";
ok(!core.lineage(badBB, APP).ok, "a report with a different balanced_board_md5 fails closed");
// baseline board / store anchor breaks
var badBase = mkBundle(); badBase.reports["15"].board_md5_before = "ZZZ";
ok(!core.lineage(badBase, APP).ok, "baseline board-anchor break fails closed");
var badBaseS = mkBundle(); badBaseS.reports["15"].source_store_md5_before = "ZZZ";
ok(!core.lineage(badBaseS, APP).ok, "baseline store-anchor break fails closed");
// board / store chain breaks
var chainBreak = mkBundle(); chainBreak.reports["16"].board_md5_before = "XXX";
ok(core.lineage(chainBreak, APP).ok, "a board-identity discontinuity is DISPLAYED, not rejected (chain removed 2026-07-28)");
var storeBreak = mkBundle(); storeBreak.reports["16"].source_store_md5_before = "XXX";
ok(core.lineage(storeBreak, APP).ok, "a store-identity discontinuity is DISPLAYED, not rejected (chain removed 2026-07-28)");
// latest report board / store must equal the loaded current board / store
ok(!core.lineage(mkBundle(), mkApp(16, "OTHER_BOARD", "S2")).ok, "latest report board != loaded current board fails closed");
// as_of_round coherence
var badAsof = mkBundle(); badAsof.reports["16"].release_identity.as_of_round = 14;
ok(!core.lineage(badAsof, APP).ok, "incoherent as_of_round fails closed");
// non-sequential rounds
var gap = mkBundle(); gap.reports["16"].previous_round = 14;
ok(core.lineage(gap, APP).ok, "non-sequential points are DISPLAYED — from/to needs no consecutive series");

// deterministic sort + tie-break (primary field, then cur_value desc, then key asc)
eq(core.viewRows(mkReport(), "value_risers", {}).map(function (p) { return p.key; }), ["a", "d", "c", "b"], "value risers order");
eq(core.viewRows(mkReport(), "value_fallers", {}).map(function (p) { return p.key; }), ["b", "c", "d", "a"], "value fallers order");
// rank risers: a(+2) and d(+2) tie -> cur_value desc a(900)>d(650); then c(-1); then b(-2)
eq(core.viewRows(mkReport(), "rank_risers", {}).map(function (p) { return p.key; }), ["a", "d", "c", "b"], "rank risers deterministic tie-break (a before d)");

// filters
eq(core.filter(mkReport().players, { club: "X" }).map(function (p) { return p.key; }), ["a", "c"], "club filter");
eq(core.filter(mkReport().players, { pos: "Mid" }).map(function (p) { return p.key; }), ["a", "c"], "position filter");
eq(core.filter(mkReport().players, { status: "dnp" }).map(function (p) { return p.key; }), ["d"], "DNP filter keeps DNP player");
eq(core.filter(mkReport().players, { status: "played" }).map(function (p) { return p.key; }), ["a", "b", "c"], "played filter");

// DNP players remain in the complete view (not omitted)
ok(core.viewRows(mkReport(), "all", {}).some(function (p) { return p.key === "d" && p.dnp; }), "DNP player present in the complete table");
// a listed score of 0 is a played score (not DNP)
ok(mkReport().players.find(function (p) { return p.key === "b"; }).played === true, "listed score of 0 is PLAYED");

// summary headline movers
var s = core.summary(mkReport());
eq([s.value_increase.key, s.value_decrease.key, s.rank_improve.key, s.rank_decline.key], ["a", "b", "a", "b"], "summary headline movers");

var ARCH26 = path.join(__dirname, "..", "data", "archive", "movers_2026.js");
/* The calendar round a CLOSED season's record ended on: the lineage register's destination
   as_of_round for the board of its newest stored point (each move records the manifest round it
   landed at). Measured, never typed. */
function closedRound(b) {
  var stored = (b.points || []).filter(function (p) { return p.kind !== "retro"; });
  var reg = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "..", "data", "release_lineage.json"), "utf8"))
    .release_transition_register || [];
  var hit = reg.filter(function (e) { return e && e.destination && stored.length && e.destination.board === stored[stored.length - 1].board; });
  return hit.length ? Number(hit[hit.length - 1].destination.as_of_round) : null;
}
function readBundle(p) { var t = fs.readFileSync(p, "utf8"); return JSON.parse(t.slice(t.indexOf("{"), t.lastIndexOf("}") + 1)); }
function clone(o) { return JSON.parse(JSON.stringify(o)); }

// ---- PRODUCTION bundle: owner-authorised R15-R19 history + fail-closed provenance transition ------
// ITEM 408 Items 6-7, Option A (owner ruling): the authorised R15-R19 recovery is GENUINE production
// Movers history — retained, NOT reset to empty — and displayed under the current accepted release via
// a SEPARATELY-DECLARED, owner-approved provenance transition. Positive + negative controls below.
var prodPath = path.join(__dirname, "..", "data", "movers.js");
var transPath = path.join(__dirname, "..", "data", "movers_transition.js");
var workingPath = path.join(__dirname, "..", "data", "board_view_working.js");
if (fs.existsSync(prodPath) && fs.existsSync(transPath) && fs.existsSync(workingPath)) {
  /* THE SEASON ARCHIVE (2026-12-04, the 2027 rollover; owner word "Archive."). The 2026 record —
     R15-R24, the finals weeks, the retrospective, every out-of-round boundary — is frozen verbatim at
     ui/data/archive/movers_2026.js, and the live ui/data/movers.js holds the 2027 season only (opened
     at round 0). `prod` below is THE BUNDLE HOLDING THE 2026 RECORD, so every assertion about that
     history is unchanged in substance; `shown` is the bundle the app DISPLAYS, and every assertion
     about displaying under the loaded app is made against it. Before the rollover they are one file. */
  var live = readBundle(prodPath);
  var archived26 = live.season != null && Number(live.season) !== 2026;
  var prod = archived26 ? readBundle(ARCH26) : live;
  var shown = live;
  var trans = readBundle(transPath);
  var stamp = readBundle(workingPath).stamp;
  // the loaded current application identity, exactly as ui/app/movers.js appIdentity() derives it
  var rel = stamp.release || null;
  var curApp = {
    board: (rel && rel.board) || stamp.srcmd5 || stamp.board,
    store: (rel && rel.store) || stamp.store_md5 || stamp.store,
    balanced_board_md5: (rel && rel.balanced_board_md5) || stamp.balanced_board_md5,
    release_version: (rel && rel.release_version) || stamp.releaseVersion || stamp.tag,
    engine_head: (rel && rel.engine_head) || stamp.engine,
    register: (rel && rel.register) || stamp.register,
    as_of_round: (rel && rel.as_of_round != null) ? rel.as_of_round : stamp.asOfRound,
    release: rel,
  };

  // POSITIVE — the populated production bundle carries R15..the LIVE round, DERIVED (shrink review
  // S1, owner word 2026-08-28; the P4 form). This was the WEEKLY ROUND PIN — a hand-typed
  // [15..N] bumped by every advance and by nothing else, the exact trap the R24 rehearsal filed
  // ("all five weekly pins go red the moment R24 lands and no step moves them") and the eleventh-
  // bump ledger recorded. The advance regenerates the bundle AND moves as_of_round in ONE
  // transaction, so the derived form holds in both worlds with no pre-bump commit; a bundle that
  // lags or leads the live round still fails loudly in either direction.
  /* RESTATED PER SEASON (2026-12-04, the 2027 rollover). The range ran R15..the LIVE round, which was
     the 2026 record's own round while 2026 was live; at the rollover the live round restarts at 0 and
     the old form derived [] for a record that closed at R24. The 2026 record's range now runs to the
     round IT closed on (closedRound: measured off the lineage register), and "never shrinks below
     landed history" is held per season: 2026 still reaches R24, and the live season is checked
     separately below against its own clock. Nothing is loosened. */
  var asOf26 = archived26 ? closedRound(prod) : Number(curApp.as_of_round);
  var expRounds = []; for (var rr = 15; rr <= asOf26; rr++) expRounds.push(rr);
  ok(expRounds.length >= 10, "the 2026 record's derived round range reaches at least R24 (it never shrinks below landed history)" +
     (archived26 ? "  (closed at R" + asOf26 + ")" : ""));

  /* ...PLUS EVERY FINALS WEEK THAT HAS LANDED ON THE BOARD, and this half is a real assertion rather
     than an allowance. A finals week is football at a FEED round ABOVE the home-and-away season, so it
     is never inside 15..as_of_round — the calendar holds at 24 while it is played. Deriving the
     expectation from the COLUMNS the board actually carries makes the rule "a finals week that moved
     the board must have a weekly report", which is exactly the defect this is being written against:
     FW1 landed on 2026-08-30 through the store-edit lane, moved the board, and had NO report for three
     days. Its scores appeared nowhere, and the retrospective could not subtract the finals game from
     the rounds before it, so it was carried backwards into all eleven.

     Both tables are READ from round_movers.py, never restated here, so a finals week the engine names
     and this file does not cannot pass unnoticed. */
  var rmSrc = fs.readFileSync(path.join(__dirname, "..", "..", "engine", "rl_after", "ingestion", "round_movers.py"), "utf8");
  function pyMap(name) {
    var m = new RegExp(name + "\\s*=\\s*\\{([\\s\\S]*?)\\}").exec(rmSrc);
    var out = {};
    if (m) {
      var re = /(?:'([^']+)'|(\d+))\s*:\s*'([^']+)'/g, g;
      while ((g = re.exec(m[1]))) out[g[1] !== undefined ? g[1] : g[2]] = g[3];
    }
    return out;
  }
  var finalsNames = pyMap("FINALS_WEEK_NAMES");      // 25 -> 'FINALS WEEK 1'
  var finalsPrefix = pyMap("FINALS_COLUMN_PREFIXES"); // 'fw1-' -> 'FINALS WEEK 1'
  ok(Object.keys(finalsNames).length > 0 && Object.keys(finalsPrefix).length > 0,
     "round_movers.py declares the finals feed rounds and their column prefixes");
  /* THE UI'S COPY OF THE SAME TABLE MUST AGREE WITH THE ENGINE'S (added 2026-09-24). The finals
     names lived in six places and four of them said "Semi-Final" / "Preliminary Final" — AFL names —
     for a league whose format is FW1 4 clubs, FW2 8, FW3 4, FW4 4, GF 2. The browser cannot import
     Python, so ONE copy stays, and this is what stops it drifting: every prefix the engine registers
     must be in the UI table with the same name, and the UI table may not carry one the engine does
     not.
     ONE COPY, NOT TWO (2026-10-13). This used to hold card.js's literal and movers.js's literal each
     equal to the engine's, which is two things to keep equal instead of one. The table is now
     movers.js core.FINALS_COLUMNS — the LIVE object, asserted through the module rather than by
     grepping the source — and card.js and history.js read it from there, so the second half of this
     check is that neither carries a table of its own. */
  var liveTbl = core.FINALS_COLUMNS || {};
  var same = Object.keys(finalsPrefix).length === Object.keys(liveTbl).length &&
    Object.keys(finalsPrefix).every(function (k) { return liveTbl[k] && liveTbl[k].toUpperCase() === finalsPrefix[k]; });
  ok(same, "movers.js core.FINALS_COLUMNS (the ONE browser table) matches round_movers.FINALS_COLUMN_PREFIXES exactly",
     JSON.stringify(liveTbl));
  Object.keys(finalsPrefix).forEach(function (pre) {
    ok(core.finalsName(pre + "anything-30-9") === liveTbl[pre] && core.finalsName("retro-r25") === null,
       "core.finalsName names a '" + pre + "' column and nothing else");
  });
  ["card.js", "history.js"].forEach(function (f) {
    var src = fs.readFileSync(path.join(__dirname, "..", "app", f), "utf8");
    ok(!/FINALS_COLUMNS\s*[:=]\s*\{/.test(src) && src.indexOf('"fw1-"') < 0 && src.indexOf("'fw1-'") < 0 &&
       src.indexOf("core.finalsName") > 0,
       "ui/app/" + f + " carries NO finals table of its own and reads movers.js core.finalsName");
  });
  var nameToFeed = {};
  Object.keys(finalsNames).forEach(function (fr) { nameToFeed[finalsNames[fr]] = Number(fr); });
  var landedFinals = [];
  (prod.points || []).forEach(function (pt) {
    Object.keys(finalsPrefix).forEach(function (pre) {
      if (String(pt.id).indexOf(pre) === 0) {
        var fr = nameToFeed[finalsPrefix[pre]];
        if (fr != null && landedFinals.indexOf(fr) < 0) landedFinals.push(fr);
      }
    });
  });
  landedFinals.sort(function (a, b) { return a - b; }).forEach(function (fr) { expRounds.push(fr); });
  ok(landedFinals.length >= 1,
     "at least one finals week has landed on the board (this check is not vacuous)", landedFinals.join(","));
  eq(prod.rounds, expRounds,
     "the 2026 record carries R15..its live round PLUS every landed finals week (DERIVED)");
  /* THE LIVE SEASON, BY THE SAME RULE (2026-12-04). A season opened at round 0 carries R1..the live
     round plus every finals week landed on ITS board — and before its first report, nothing. A bundle
     lagging or leading its own clock fails exactly as the 2026 one would. */
  if (archived26) {
    var expLive = []; for (var lr = 1; lr <= Number(curApp.as_of_round); lr++) expLive.push(lr);
    (live.points || []).forEach(function (pt) {
      Object.keys(finalsPrefix).forEach(function (pre) {
        if (String(pt.id).indexOf(pre) === 0) {
          var fr = nameToFeed[finalsPrefix[pre]];
          if (fr != null && expLive.indexOf(fr) < 0) expLive.push(fr);
        }
      });
    });
    eq(live.rounds, expLive, "the live " + live.season + " bundle carries R1..its live round plus its landed finals weeks (DERIVED; none before round 1)");
    ok(Object.keys(live.reports || {}).length === expLive.length &&
       Object.keys(live.reports || {}).every(function (r) { return Number(live.reports[r].season) === Number(live.season); }),
       "the live bundle holds one report per round, every one of season " + live.season);
    ok(!(live.points || []).some(function (p) { return p.kind === "retro"; }),
       "the live season carries NO retrospective points (the walk-forward re-prices 2026 rounds; it is archived with its season)");
    ok(Number(live.season) > 2026, "the archived 2026 season is before the live season " + live.season);
  }
  ok(prod.reports && Object.keys(prod.reports).length === expRounds.length,
     "production bundle carries one report per round INCLUDING each landed finals week, count DERIVED (" + expRounds.length + ")");
  // the complete historical board/store chain (baseline R14 -> R15 -> ... -> R19) is exact + continuous
  var chainOk = true, prevB = prod.baseline.board, prevS = prod.baseline.store;
  [15, 16, 17, 18, 19].forEach(function (r) {
    var rep = prod.reports[String(r)];
    if (rep.board_md5_before !== prevB || rep.source_store_md5_before !== prevS) chainOk = false;
    prevB = rep.board_md5_after; prevS = rep.source_store_md5_after;
  });
  ok(chainOk, "complete historical board/store chain R14->R19 is exact + continuous");
  // the latest report terminates at the R19 materialised store of the recovery. f37d9716 was the
  // ACCEPTED store when these reports were materialised; ITEM 411 D1 landed 2026-07-27 and the accepted
  // store is now c120cfd5. The historical reports are immutable, so this terminus is unchanged history
  // and the literal stays as the drift sentinel.
  ok(prod.reports["19"].source_store_md5_after === "f37d9716648cfe4382b8c6a24c4f064f",
     "latest report terminates at the R19 recovery-materialised store f37d9716 (history; superseded as the accepted store by ITEM 411 D1 c120cfd5)");
  // the transition is the owner-approved bridge and its content digest matches the restored reports
  ok(trans.kind === "movers_release_transition" && trans.owner_approved === true,
     "transition record is an owner-approved movers_release_transition");
  eq(trans.applies_to.historical_reports_digest, core.reportsDigest(prod, [15, 16, 17, 18, 19]),
     "transition digest matches the restored R15-R19 reports byte-for-byte (content anchor)");

  // POSITIVE — the bundle displays under the current app. The transition is NO LONGER A GATE
  // (owner word 2026-07-28): it is read by the producer to LABEL model-change ranges, and the record
  // itself is untouched and still owner-approved. It is passed here only to prove it is ignored.
  //
  // RESTATED at #274 item 1 (owner word 2026-07-30, amending #271 A22's acceptance test). This
  // asserted `[true, "ok"]`, written when the bundle's newest report was generated under the loaded
  // release. Post-adoption the history predates the live release, so `lineage()` reports `bridged` —
  // ok:true, the tab displays, which is the whole of what the 2026-07-28 law requires. `bridged` is
  // the honest state, not a defect: it says "this bundle's history was made under an earlier release
  // and is shown under the current one," which is exactly true.
  //
  // MEASURED, so the expectation is set on fact rather than hope (#271 A22 note 4 asked for this):
  // at its writing the state did NOT self-resolve, because `lineage()` compared the bundle's frozen
  // LINEAGE anchor (06d8af60) against the loaded app's balanced_board_md5, which fell through to the
  // current board-ARTIFACT hash (4939d740) — apples to oranges, the three-way balanced_board_md5 item
  // DOCKETED TO HYGIENE by #271 A17.
  // RESOLVED 2026-08-06 (seam ruling, R21 apply): the R21 finalization now emits a `release` block in
  // the board stamp (manifest_source: expected_boot + release_lineage), so curApp.balanced_board_md5
  // carries the immutable present-lens anchor 06d8af60 — release_lineage.json declares it CONSTANT
  // across weekly rounds — and lineage() compares like with like. The state is honestly `ok`: same
  // present-lens lineage end to end. Era boundaries still surface via the owner-approved
  // model_changes entries below, so nothing provenance-bearing is hidden. #271 A17 closed.
  // RESTATED 2026-08-10 (#334 DOB courier landing, board 6e724cca -> a672ed3a): the expected state is
  // `bridged` again, and that is the honest reading, not a weakening. `ok` is the DIRECT-lineage branch,
  // which requires the latest ROUND REPORT's terminal board to equal the loaded board. This act moved the
  // board OUTSIDE a round, so R22's report keeps its own frozen terminal board (6e724cca — a later act
  // never rewrites an earlier report's identity, #271 A15/A16) while the app serves a672ed3a. That is
  // exactly the situation this file's own note above describes: "this bundle's history was made under an
  // earlier release and is shown under the current one, which is exactly true." The out-of-round column
  // `dob-courier-10-8` carries the live board, so THE ONE ASSERT (newest stored point == loaded board)
  // still passes — which is why the state is `bridged` and not `mismatch`. Nothing is loosened: the two
  // non-vacuity assertions immediately below still prove `bridged` discriminates (a foreign board fails
  // closed, and the same bundle loaded at its own terminal identity still reads `ok`).
  // RESTATED 2026-08-20 (THE R23 ADVANCE): back to `ok`, and this line has now swung both ways twice,
  // which is the point — it tracks WHAT KIND OF ACT MOVED THE BOARD LAST, and is a WEEKLY PIN a round
  // advance owns. `ok` is the DIRECT-lineage branch: it requires the latest ROUND REPORT's terminal
  // board to equal the loaded board, and a round advance is precisely the act that makes that true —
  // R23's report terminates on 7a3f4fe2, which is the board the app serves. `bridged` was the honest
  // reading while the last move was out-of-round; `ok` is the honest reading now. NOTHING IS LOOSENED:
  // the two non-vacuity assertions below still prove the state discriminates in both directions.
  // MEASURED, and worth naming: immediately BEFORE this advance this assertion was RED with
  // [false, "mismatch"] — a red the D8 adoption left behind. Its cause was not the D8 board move but
  // out_of_round_column._register's ALPHABETICAL (after_round, id) sort, which left `the-landing-20-8`
  // (a05fe951, the RETIRED pre-D8 board) as the NEWEST stored point instead of the D8 board the app
  // was serving, so THE ONE ASSERT failed and lineage() fell to `mismatch`. The R23 advance's own
  // round-23 column is now the newest point and carries the live board, so the red clears here on its
  // own merits rather than being papered over. The sort defect itself is PRE-EXISTING and is NOT
  // repaired by this act — repairing it is an engine change, out of scope for a round advance.
  // RESTATED AGAIN 2026-08-20 (THE F5 ROUNDING ACT): back to `bridged`, the third swing. The reading
  // is unchanged and so is the rule — this line tracks WHAT KIND OF ACT MOVED THE BOARD LAST. The F5
  // rounding act moved the board OUTSIDE a round (7a3f4fe2 -> c97a4d9f), so R23's report keeps its own
  // frozen terminal board 7a3f4fe2 (a later act never rewrites an earlier report's identity, #271
  // A15/A16) while the app serves c97a4d9f. `ok` — the DIRECT-lineage branch — requires the latest
  // ROUND REPORT to terminate on the loaded board, and no round was applied, so `ok` would now be a
  // FALSE reading. `bridged` is the honest one: this bundle's history was made under an earlier board
  // and is displayed under the current one, which is exactly true. THE ONE ASSERT (newest stored point
  // == loaded board) still passes, because the act wrote its out-of-round column `the-f5-rounding-20-8`
  // carrying c97a4d9f — which is what keeps the state `bridged` rather than `mismatch`.
  // NOTHING IS LOOSENED: the two non-vacuity assertions below still prove the state discriminates in
  // both directions, and they were re-run at this swing — a foreign board still fails closed as
  // `mismatch`, and the same bundle loaded at its own terminal identity still reads `ok`.
  // WORTH NAMING, because it is the opposite of the last swing's story: the board move this pin is
  // following moved NO player value at all. All 804 active rows and all 198 back rows are
  // byte-identical across it; the F5 act corrected a report-only rounding inconsistency. The history
  // records this directly — 804 of 804 players carry the same value at `the-f5-rounding-20-8` as at
  // round 23. So this is a board-IDENTITY move, not a re-valuation, and `bridged` is tracking the
  // identity, which is what it has always tracked.
  // RESTATED 2026-08-23 (THE R24 ADVANCE): back to `ok`, the fourth swing, same rule as ever — this
  // pin tracks WHAT KIND OF ACT MOVED THE BOARD LAST. The R24 advance is a round act, so the latest
  // round report terminates on the loaded board and the DIRECT-lineage branch is the honest reading.
  // RESTATED 2026-08-24 (THE GRAHAM DUAL CORRECTION): back to `bridged`, the fifth swing, same rule.
  // The owner's store edit (p_dual 90 -> 40) is an OUT-OF-ROUND act through the new edit verb; the
  // latest round report still terminates on the pre-edit board, the move is anchored to the
  // owner-approved column `graham-dual-40-24-8`, and `bridged` is the honest reading. The two
  // non-vacuity assertions below re-run at this swing, unchanged, and still discriminate both ways.
  /* RESTATED 2026-12-04 (the 2027 rollover): this is about the bundle the app DISPLAYS, so it is held
     against `shown`. A season with no reports yet reads `empty` — the honest state, validated against
     the loaded app first (baseline + THE ONE ASSERT on its stored points) — and the 2026 archive is
     held to its own terminal identity below (`ok`), as it always was. */
  if (archived26 && !(shown.rounds || []).length)
    eq([core.lineage(shown, curApp, trans).ok, core.lineage(shown, curApp, trans).state], [true, "empty"],
       "the live season's bundle displays under the current app as the honest EMPTY state (no " + shown.season + " report yet)");
  /* THE LIVE SEASON ONCE IT HAS A ROUND (P2-1, 2026-12-08: 2027 round 1 through tools/ingest). The
     bundle the app displays is the live one, so it is held against the loaded app: `ok` when its newest
     report produced the loaded board, `bridged` once an out-of-round act has moved the board since.
     The 2026 archive stays held to its own terminal identity below (NON-VACUITY, `ok`); measuring it
     against the 2027 app would compare two seasons, which is what the empty branch above avoids too. */
  else if (archived26)
    ok(core.lineage(shown, curApp, trans).ok &&
       ["ok", "bridged"].indexOf(core.lineage(shown, curApp, trans).state) >= 0,
       "the live " + shown.season + " bundle (rounds " + (shown.rounds || []).join(",") + ") displays under the current app (" +
       core.lineage(shown, curApp, trans).state + ")");
  else
  eq([core.lineage(prod, curApp, trans).ok, core.lineage(prod, curApp, trans).state], [true, "bridged"],
     "bundle displays under the current app, bridged — the last act to move the board was the 24/8 graham dual correction (out-of-round, owner-approved column), so the latest round report terminates one identity behind the loaded board");
  // NON-VACUITY for the restated assertion, both directions. `bridged` is a state this check can
  // FAIL to reach: a bundle on a foreign lineage does not get bridged, it fails closed as a mismatch.
  var appForeign = clone(curApp); appForeign.board = "ffffffffffffffffffffffffffffffff";
  eq([core.lineage(shown, appForeign, trans).ok, core.lineage(shown, appForeign, trans).state],
     [false, "mismatch"],
     "NON-VACUITY: a bundle whose newest point is not the loaded board is refused, not bridged");
  // and "ok" is still REACHABLE — proving `bridged` discriminates rather than being whatever this
  // function now returns for everything. Loaded at the bundle's OWN terminal identity, the same
  // bundle takes the direct branch and reads "ok".
  var lastR = prod.reports[String(prod.rounds[prod.rounds.length - 1])];
  var relOwn = lastR.release_identity;
  /* THE LOADED CONTRACT HOLDS AT THE CALENDAR ROUND, which is what makes this fixture honest for a
     finals week: the terminal report names feed round 25, and a real tree serving that board carries
     as_of_round 24, because the calendar does not advance through finals. Handing the fixture the
     report's own 25 would build a loaded identity no tree ever has, and the assertion below would
     fail on a correct bundle — which it did, the first time a finals report existed. min() is the
     identity for every ordinary round, so this is the fixture it always was. */
  var relOwnHeld = JSON.parse(JSON.stringify(relOwn));
  if (relOwnHeld.as_of_round != null)
    relOwnHeld.as_of_round = Math.min(Number(relOwnHeld.as_of_round), core.HOME_AND_AWAY_ROUNDS);
  var appOwn = { board: lastR.board_md5_after, store: lastR.source_store_md5_after,
                 balanced_board_md5: relOwn.balanced_board_md5, release_version: relOwn.release_version,
                 release: relOwnHeld };
  eq([core.lineage(prod, appOwn, trans).ok, core.lineage(prod, appOwn, trans).state], [true, "ok"],
     "NON-VACUITY: loaded at the bundle's own terminal identity the SAME bundle reads ok — bridged is a discriminating state");
  // THE HYGIENE ITEM (#271 A17) — RETIRED 2026-08-06, exactly as its own comment instructed ("if
  // this ever starts failing, the hygiene item has been resolved and the assertion above should be
  // revisited"). It started failing at the R21 apply: the stamp's new `release` block carries the
  // lineage anchor, the anchors now AGREE, and the disagreement this assertion kept loud no longer
  // exists. The inverted assertion below pins the resolved state so a regression re-opens loudly.
  //
  // AND ON 2026-08-30 IT DID RE-OPEN LOUDLY, AND THE SUPERVISOR MISREAD IT. After the store
  // correction he regenerated the board views with extract_board_view.py alone — but that bundle has
  // TWO writers, and the second (round_movers.inject_release_contract) fills `stamp.release`. With it
  // empty, `curApp.balanced_board_md5` fell back to expected_boot's LIVE sibling (cdae239d) instead
  // of the immutable lineage anchor this assertion is about, and the equality broke. He then rewrote
  // the assertion to accommodate that — reasoning at length that the two quantities were "only
  // coincidentally equal" — which was a test bent to fit a defect he had introduced, an hour after
  // writing "restate it in the same commit as the act that moved it, and never to make a red go
  // away" in another file. Running the missing writer restored 06d8af60 on both sides and the
  // original assertion passes untouched. IT IS THE ORIGINAL, RESTORED: the anchors DO agree, and
  // this assertion failing means a writer did not run — which is precisely what it just caught.
  ok(prod.baseline.release_identity.balanced_board_md5 === curApp.balanced_board_md5,
     "RESOLVED (#271 A17, 2026-08-06): bundle baseline anchor " +
     String(prod.baseline.release_identity.balanced_board_md5).slice(0, 8) +
     " agrees with the loaded app's " + String(curApp.balanced_board_md5).slice(0, 8) +
     " — the reason the state is ok, not bridged");
  ok(core.lineage(shown, curApp, null).ok, "the same bundle WITHOUT a transition also displays (gate removed)");
  // the app has ADVANCED PAST the transition destination — that record now describes a historical
  // boundary (R19 -> the restructure board fa172ac1), not the current release.
  ok(!core.matchAppToDest(trans.destination, curApp).ok,
     "app has advanced past the transition destination — the record is history, not the current release");
  ok(trans.destination.board === "fa172ac1c90ab84e5044d3e9907c5819",
     "transition destination is the restructure board — the boundary the tab labels");

  // THE MODEL-CHANGE LABEL replaced the gate: the boundary is declared in the bundle, not enforced.
  //
  // RESTATED at #274 item 1 (ERA SUCCESSION). This asserted EXACTLY ONE boundary, which was true when
  // the ITEM 408 restructure was the only out-of-round board move in the system's life. Adoption made
  // a second one — the 30/7 rederivation column — so a fixed count of 1 is now a stale expectation
  // rather than a property worth holding. What IS worth holding, and is asserted instead: EVERY
  // out-of-round boundary is anchored to an owner-approved record. That is the property era succession
  // exists to deliver, and it grows correctly with the register instead of pinning a number.
  var mc = prod.model_changes || [];
  // BUMPED 2026-08-10 (#334 DOB courier landing): a fourth out-of-round boundary, `dob-courier-10-8` —
  // the 302 birthdates plus the owner-authorised v0surf re-cut, board 6e724cca -> a672ed3a. Exactly the
  // growth the note above predicted ("it grows correctly with the register instead of pinning a number").
  // The durable property — EVERY boundary anchored to an owner-approved record — is asserted below and
  // covers the new entry too; this line only counts.
  // BUMPED AGAIN 2026-08-10 (#334 rulings 1.1 + 1.2, the never-rises restore): a fifth boundary,
  // `g1-never-rises-10-8` — the owner's R12 law restored on the v0 lens path and the frozen surface
  // re-cut through the declared refit lane, board a672ed3a -> 4b448a82. Same growth, same day, same
  // reason; nothing here is weakened, and the new boundary is anchored to the owner's ruling-1.1/1.2
  // record exactly as the four before it (the assertion below covers it).
  // BUMPED AGAIN 2026-08-20 (THE LANDING, owner word "Land it."): a sixth boundary,
  // `the-landing-20-8` — the campaign candidate line replaces the live release, board
  // 88ce647f -> a05fe951 and store d9a24282 -> cb38ef11, out of round at R22. Same growth, same
  // reason as the four bumps before it; the durable property below covers the new boundary, which is
  // anchored to the owner's v782 landing word (register entry THE_LANDING_2026-08-20_land_it).
  // BUMPED BY TWO 2026-08-20 (THE R23 ADVANCE), and the two are named separately rather than absorbed
  // into one number. (a) `the-d8-adoption-20-8` — THE D8 ADOPTION, owner word "Yes. I'm adopting.",
  // board a05fe951 -> 5ea978f7, out of round at R22. That act wrote its boundary and its owner-approved
  // lineage record but did NOT bump this counter, so this line has been RED since it landed; the R23
  // advance seat absorbs that increment here rather than leaving a red it can attribute. (b)
  // `the-sheet-recut-20-8` — THE INJURY-SHEET RE-CUT, owner word "All good on the injury sheet. Fine by
  // me.", board 5ea978f7 -> 1d5c9f7a, out of round at R22, the H2 remedy the R23 advance required.
  // Same growth, same reason as the six bumps before them; the durable property below — EVERY boundary
  // anchored to an owner-approved record — covers both new boundaries and is what actually guards this,
  // this line only counts.
  // BUMPED AGAIN 2026-08-20 (THE F5 ROUNDING ACT, owner word "Launch the ready items please"): a ninth
  // boundary, `the-f5-rounding-20-8` — the F5 double-rounding repair, board c97a4d9f, out of round at
  // R23. It carries its own owner-approved lineage record (register entry 11,
  // THE_F5_ROUNDING_2026-08-20_launch_the_ready_items), so the durable property below — EVERY boundary
  // anchored to an owner-approved record — covers it. Same growth, same reason as the seven bumps
  // before it; this line only counts.
  // BUMPED AGAIN 2026-08-20 (THE BACK-ROWS AGE_REF REPAIR, owner word "Let's fix it now please."): a
  // tenth boundary, `the-backrows-repair-20-8` — the back-history clock repair, board c97a4d9f ->
  // 68be10c7, out of round at R23. It carries its own owner-approved lineage record (register entry 12,
  // THE_BACKROWS_AGE_REF_REPAIR_2026-08-20_lets_fix_it_now_please), so the durable property below —
  // EVERY boundary anchored to an owner-approved record — covers it. Same growth, same reason as the
  // eight bumps before it; this line only counts. NOTE THIS ONE IS DIFFERENT IN KIND FROM THE NINTH: the
  // F5 act moved no priced value at all, while this act re-prices 25 back-history rows (all 804 ACTIVE
  // rows are byte-identical). The counter does not care, and the property that guards this does not
  // either — but a reader comparing the two should not assume they are the same shape.
  // BUMPED AGAIN 2026-08-21 (THE STAIRCASE FIX ADOPTION, ORDER 44, VARIANT A RAW, owner word "I
  // misunderstood the A and B difference. I think based on those explanations, A raw I prefer. Lock that
  // in, unconserved."): an eleventh boundary, `the-staircase-adoption-21-8` — the level-axis band
  // monotoniser shipped default-on, board 68be10c7 -> b3e8da99, out of round at R23. It carries its own
  // owner-approved lineage record (register entry 13), so the durable property below — EVERY boundary
  // anchored to an owner-approved record — covers it, and that property was re-run at this swing and
  // PASSED with all eleven. Same growth, same reason as the nine bumps before it; this line only counts.
  // NOTHING LOOSENED: both NON-VACUITY assertions above re-ran at this swing and still discriminate in
  // both directions. NOTE THIS ONE'S SHAPE: unlike the tenth (back-rows, which moved only back-history
  // rows) this act re-prices ACTIVE rows — total 692,296 -> 700,756 across the same 804 — so it is a
  // LAW 9 mint accepted by explicit owner word, recorded as an accepted exception in the act's lineage
  // entry and never as a pass. The counter does not care; a reader comparing the eleven should.
  // THIRTEENTH BUMP (ORDER 45 landing, 25/8): the arm-2 rebake + position-scaled safety net —
  // board 82fcd8bb -> 3167cba6 on the owner's D1/D2/D3 words. Same growth, same reason as the
  // twelve before it; this line only counts, and the property that matters is stated once below
  // (EVERY boundary anchored to an owner-approved record). Deriving this count from the lineage
  // instead of bumping it (the P4 cure) is queued for the combined act two.
  // THE P4 CURE, FORCED AND DELIVERED (THE COMBINED BUILD landing, 27/8). The ORDER 45 bump note
  // queued "deriving this count from the lineage instead of bumping it" for this very act — and the
  // act's own machinery made the fixed pin IMPOSSIBLE, not merely inelegant: the speed act's
  // preflight battery (built 26/8, AFTER the last bump) runs this test on the PRE-landing tree and
  // the landing's gate step runs it on the LANDED tree, so any pinned number is wrong in exactly one
  // of the two worlds (measured: the 13-pin aborted the landing at gates; a 14-pin fails the
  // battery). P4's own words are the cure: ASSERT THE RELATIONSHIP, NEVER THIS MONTH'S LIST. The
  // relationship: every declared boundary beyond the pre-register restructure (mc[0], pinned by its
  // own assertion below) corresponds to a boundary-bearing entry in the release transition register
  // — the same source the bundle derives from — so the equality holds in BOTH worlds by
  // construction, and a bundle/register drift still fails loudly in either direction. The thirteen
  // bump notes above stand as history; no future landing edits this file for the count again.
  // ...AND FOOTBALL IS NOT A BOUNDARY (2026-08-30). A finals week lands as a store edit, so it earns
  // a lineage entry and an out-of-round column exactly as a dial flip does — but it changes no model,
  // and `round_movers.model_changes()` now skips it. The RELATIONSHIP is unchanged and still derived,
  // not pinned: every declared boundary beyond the pre-register restructure corresponds to a
  // boundary-bearing register entry THAT IS NOT A WEEK OF FOOTBALL. Filtered on the column id the
  // entry itself carries, which is the same key model_changes() filters on, so the two cannot drift.
  // ...AND THE ARCHIVE IS ONE SEASON (restated 2026-12-06, the first landing after the 2027 rollover). Once
  // the 2026 record is frozen in the archive, `prod` stops growing while the register keeps appending — the
  // 2027 season's entries name columns on the 2027 record, never in the archive. So the count is taken over
  // the register PREFIX the archive covers: up to and including the entry that landed the archive's last
  // boundary board (the register is append-only and the archive frozen, so that prefix is fixed). Before the
  // rollover the prefix is the whole register, exactly as before.
  var FINALS_PRE = ["fw1-", "fw2-", "fw3-", "fw4-", "gf-"];
  var regAll = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "..", "data", "release_lineage.json"), "utf8"))
      .release_transition_register;
  var regEnd = regAll.length;
  if (archived26) {
    var lastTo = (mc[mc.length - 1] || {}).to_board;
    regEnd = 0;
    regAll.forEach(function (e, i) { if (e && (e.destination || {}).board === lastTo) regEnd = i + 1; });
    ok(regEnd > 0, "the archive's last boundary board is found in the register — the season's prefix is real, " +
       "not an empty slice  (" + String(lastTo).slice(0, 8) + " at entry " + (regEnd - 1) + " of " + regAll.length + ")");
  }
  var regB = regAll.slice(0, regEnd).filter(function (e) {
        if (!(e && e.applies_to && e.applies_to.boundary)) return false;
        var to = String((e.applies_to.boundary || [])[1] || "");
        return !FINALS_PRE.some(function (k) { return to.indexOf(k) === 0; });
      }).length;
  ok(mc.length === regB + 1, "out-of-round boundary count DERIVED from the lineage register (P4): " +
     regB + " boundary-bearing register entries + the pre-register restructure = " + (regB + 1) +
     " (bundle declares " + mc.length + ")");
  ok(mc[0].between[0] === "19" && mc[0].between[1] === "post-r19-redesign-1" &&
     mc[0].owner_approved_record === true,
     "model change declared between R19 and the restructure point, anchored to the owner-approved record");
  ok(mc[1].between[0] === "20" && mc[1].between[1] === "rederivation-30-7" &&
     mc[1].owner_approved_record === true,
     "model change declared between R20 and the 30/7 rederivation, anchored to the owner-approved record");
  ok(mc[2].between[0] === "rederivation-30-7" && mc[2].between[1] === "redesign-adoption-6-8" &&
     mc[2].owner_approved_record === true &&
     String(mc[2].owner_ruling_id) === "ADOPTION_2026-08-06_review_era",
     "model change declared between the 30/7 rederivation and the 6/8 adoption, anchored to the owner-approved adoption record");
  // The 30/7 boundary names the ruling that approved it. Until #274 this read `false`/null — the
  // declared plumbing lag of #271 A22 item 3, cleared by reading the whole register.
  eq(mc[1].owner_ruling_id, ["ITEM_271_Addendum_17"],
     "the 30/7 boundary carries its own owner ruling id (A22's known-false flag is cleared)");
  // and EVERY boundary is approved — the property, stated once over all of them.
  ok(mc.every(function (c) { return c.owner_approved_record === true && c.owner_ruling_id; }),
     "EVERY declared out-of-round boundary is anchored to an owner-approved record");
  ok(core.spansModelChange(prod, "19", "20").length === 1, "a range spanning the restructure is LABELLED");
  ok(core.spansModelChange(prod, "post-r19-redesign-1", "20").length === 0, "a range inside one model is not");

  /* THE WALK-FORWARD RETROSPECTIVE (owner ask 2026-08-29): rounds R14-R24 re-priced under the LIVE
     engine join the selector as kind:"retro" points. The stored as-they-were points are untouched,
     so exactly one distinction has to be enforced: a comparison with ONE end in each world carries
     the whole model gap and must be labelled. Asserted on a synthetic bundle so the check holds
     before, during and after the real emission. */
  var worlds = { points: [
    { id: "16", label: "Round 16", kind: "round", after_round: 16 },
    { id: "24", label: "Round 24", kind: "round", after_round: 24 },
    { id: "retro-r16", label: "R16 · current model", kind: "retro", after_round: 16 },
    { id: "retro-r24", label: "R24 · current model", kind: "retro", after_round: 24 },
  ] };
  ok(core.crossesWorlds(worlds, "16", "retro-r24") === true,
     "stored vs retro is a CROSS-WORLD read and is flagged");
  ok(core.crossesWorlds(worlds, "retro-r16", "24") === true, "...in either direction");
  ok(core.crossesWorlds(worlds, "retro-r16", "retro-r24") === false,
     "retro vs retro is one model, two dates — a clean football read, not flagged");
  ok(core.crossesWorlds(worlds, "16", "24") === false,
     "stored vs stored is the historical record — not flagged");
  ok(core.crossesWorlds(worlds, "16", "nope") === false,
     "an unknown endpoint never invents a flag");
  // and the real bundle: every retro point (once emitted) names its round and carries a board
  var retro = core.points(prod).filter(function (p) { return p.kind === "retro"; });
  ok(retro.every(function (p) { return /^retro-r\d+$/.test(p.id) && p.after_round >= 14 && p.board; }),
     "every emitted retro point is round-keyed and names the board it was priced on (n=" + retro.length + ")");

  // WHAT STILL FAILS CLOSED — the one assert, both directions (non-vacuity).
  ok(core.lineage(shown, curApp, trans).ok, "ONE ASSERT: newest stored point == loaded board passes");
  var appW = clone(curApp); appW.board = "ffffffffffffffffffffffffffffffff";
  ok(!core.lineage(shown, appW, trans).ok, "ONE ASSERT: newest stored point != loaded board fails closed");

  // FUTURE APPEND — a next-round report appends under the then-current governing identity WITHOUT
  // altering R15-R19 (the historical content digest is unchanged; the future report carries destination).
  var digestBefore = core.reportsDigest(prod, [15, 16, 17, 18, 19]);
  var appended = clone(prod);
  var last19 = appended.reports["19"];
  appended.reports["20"] = {
    kind: "weekly_movers_report", submitted_round: 20, previous_round: 19,
    board_md5_before: last19.board_md5_after, board_md5_after: "20b0ard00000000000000000000000000",
    source_store_md5_before: last19.source_store_md5_after, source_store_md5_after: "20st0re00000000000000000000000000",
    release_identity: clone(trans.destination), players: [], views: {}, player_count: 0,
  };
  appended.rounds = [15, 16, 17, 18, 19, 20];
  eq(core.reportsDigest(appended, [15, 16, 17, 18, 19]), digestBefore,
     "future report append preserves all R15-R19 reports byte-for-byte (historical digest unchanged)");
  ok(appended.reports["20"].release_identity.release_version === trans.destination.release_version,
     "the appended future report carries the then-current governing identity (destination)");

  // NO score application: the movers module is pure view/lineage logic (no score-apply surface at all).
  eq(Object.keys(M).sort(), ["core", "makeView"], "movers module exports only pure view logic (applies NO scores)");
} else {
  console.log("  [skip] production movers bundle / transition / working board not present");
}

// ---- SCRATCH EVIDENCE bundle (R15-R19) — preserved under the session proof path -------------
var scratchPath = path.join(__dirname, "..", "..", "session_2026-07-20", "live_scoring_catchup", "movers_bundle_scratch.js");
if (fs.existsSync(scratchPath)) {
  var sb = readBundle(scratchPath);
  eq(sb.rounds, [15, 16, 17, 18, 19], "scratch evidence bundle carries R15-R19");
  // full-identity lineage passes against ITS OWN loaded app (the last committed scratch board/store/release)
  var lastRep = sb.reports[String(sb.rounds[sb.rounds.length - 1])];
  var sApp = { board: lastRep.board_md5_after, store: lastRep.source_store_md5_after, release: lastRep.release_identity };
  ok(core.lineage(sb, sApp).ok, "scratch bundle passes full-identity lineage against its own last board/store/release");
  // the PERMANENT balanced_board_md5 is identical across every scratch round (never per-round board)
  ok(sb.rounds.every(function (r) { return (sb.reports[String(r)].release_identity || {}).balanced_board_md5 === "06d8af60b679a12db07c064c60c065f9"; }),
     "every scratch report carries the same fixed balanced_board_md5 (06d8af60)");
  var allGood = true, dnpSeen = false;
  sb.rounds.forEach(function (r) {
    var rep = sb.reports[String(r)];
    var ig = core.integrity(rep, sb);
    if (!ig.ok) { allGood = false; console.log("    round " + r + " integrity: " + ig.why); }
    var keys = {}; rep.players.forEach(function (p) { keys[p.key] = (keys[p.key] || 0) + 1; if (p.dnp) dnpSeen = true; });
    if (Object.keys(keys).length !== rep.players.length) allGood = false;
    if (rep.release_identity && rep.release_identity.tag === "v2.10") allGood = false;  // no hardcoded tag
    if (rep.release_identity && rep.release_identity.balanced_board_md5 === rep.board_md5_after) allGood = false;  // never synthesized
  });
  ok(allGood, "every scratch round report: integrity + unique coverage + no v2.10 tag + balanced not synthesized");
  ok(dnpSeen, "scratch reports represent DNP players");
} else {
  console.log("  [skip] scratch evidence bundle not present (run generate_movers_bundle.py)");
}

/* ================================================================================================
   THE FINALS WEEKS, BROWSER SIDE (2026-08-30). A feed round above the home-and-away season is real
   football applied to the ledger, but it advances no ladder: staged_apply HOLDS the calendar at 24,
   so the loaded release contract says 24 while the report that produced the board says 25. Both
   numbers are correct and they are not the same number. Every check below exists because a bare
   equality between them fail-closes the entire Movers tab on the week the owner most wants to read
   it.  Ordinary rounds are asserted alongside each one: min() is the identity below 24, so nothing
   about the season proper may move.
   ================================================================================================ */
console.log("  -- the finals weeks (feed round above the calendar hold) --");

eq(core.HOME_AND_AWAY_ROUNDS, 24, "the browser carries the same home-and-away constant as the engine");

/* A finals bundle: R16 is the last ordinary round (B1->B2), FW1 is feed round 25 applied on top
   (B2->B3). The loaded app is on B3 with the contract HELD at 24; the FW1 report names 25. */
function mkFinalsBundle() {
  var b = mkBundle();
  b.rounds = [15, 16, 25];
  b.reports["25"] = {
    kind: "weekly_movers_report", submitted_round: 25, previous_round: "fw1-baseline-col",
    board_md5_before: "B2", board_md5_after: "B3", source_store_md5_before: "S2", source_store_md5_after: "S3",
    release_identity: mkRel(25, "B3", "S3"),
    integrity: { players_unique: true, coverage_full: true, board_after_matches_committed: true },
    views: { played_count: 92, dnp_count: 93, unrecorded_count: 619 }, player_count: 1,
    players: [{ key: "a", name: "A", played: true, dnp: false, cur_value: 100, value_change: 1, rank_change: 0, pos_rank_change: 0 }],
  };
  b.points = [
    { id: "16", kind: "round", after_round: 16, board: "B2" },
    { id: "fw1-baseline-col", kind: "out_of_round", after_round: 24, board: "B2" },
    { id: "25", kind: "round", after_round: 24, board: "B3" },
    { id: "r24", kind: "retro", after_round: 24, board: "B2" },   // the permanent retro tail
  ];
  return b;
}
var FIN = mkFinalsBundle();

/* THE ONE THAT WOULD HAVE SHIPPED BROKEN. Loaded contract at 24, latest report at 25. */
var finApp = mkApp(24, "B3", "S3", { as_of_round: 24 });
var finLin = core.lineage(FIN, finApp);
ok(finLin.ok, "a finals week is coherent: the loaded contract HOLDS at 24 while the report names feed round 25"
   + (finLin.ok ? "" : "  (why: " + finLin.why + ")"));

/* ...and the relationship is still asserted, not abandoned. A contract at some OTHER round is
   still a stale bundle and still fails closed. */
ok(!core.lineage(FIN, mkApp(23, "B3", "S3", { as_of_round: 23 })).ok,
   "a finals week still fails closed when the loaded contract is at neither the calendar round nor the feed round");
ok(!core.lineage(FIN, mkApp(25, "B3", "S3", { as_of_round: 25 })).ok,
   "a finals week fails closed if the loaded contract ADVANCED the calendar to the feed round (the hold is the point)");

/* The season proper is untouched: below 24 the calendar round IS the feed round. */
ok(core.lineage(mkBundle(), APP).ok, "an ordinary round is unchanged: contract 16 == report 16");
ok(!core.lineage(mkBundle(), mkApp(15, "B2", "S2", { as_of_round: 15 })).ok,
   "an ordinary round still fails closed on a contract one round behind its latest report");

/* THE DEFAULT PAIR. `points` keeps the retro block appended after the stored series permanently,
   so "newest" can only mean the newest STORED point — the same filter the integrity assert uses.

   THE TREE AS IT STANDS THE MOMENT BEFORE FW1: the newest stored point is the 30/8 store
   correction, an out-of-round column no round report produced. There is nothing football-shaped
   to point at, so the retro pair keeps the default and today's tab does not move.
   Once a finals week lands on top, its own pair takes over. */
var storeFixB = mkBundle();
storeFixB.points = [           // the retro block sits at the TAIL, exactly as the shipped bundle does
  { id: "16", kind: "round", after_round: 16, board: "B2" },
  { id: "store-fix", kind: "out_of_round", after_round: 24, board: "SF" },
  { id: "r23", kind: "retro", after_round: 23, board: "R23" },
  { id: "r24", kind: "retro", after_round: 24, board: "B2" },
];
eq(core.defaultPair(storeFixB), { from: "r23", to: "r24" },
   "a store correction on top of the retrospective does not steal the default — no report produced that board");
ok(core.points(storeFixB)[core.points(storeFixB).length - 1].kind === "retro",
   "the retro block sits at the TAIL of points even when a later stored point exists (why 'newest' filters retro)");
eq(core.defaultPair(FIN), { from: "fw1-baseline-col", to: "25" },
   "once a finals week lands, the default is ITS pair — the `to` end is the board the app serves");

/* A retro series present but superseded by the finals week must NOT win the default. */
var FIN2 = mkFinalsBundle();
FIN2.points = [
  { id: "fw1-baseline-col", kind: "out_of_round", after_round: 24, board: "B2" },
  { id: "25", kind: "round", after_round: 24, board: "B3" },
  { id: "r23", kind: "retro", after_round: 23, board: "R23" },
  { id: "r24", kind: "retro", after_round: 24, board: "B2" },
];
eq(core.defaultPair(FIN2), { from: "fw1-baseline-col", to: "25" },
   "the retro default EXPIRES when new football moves the board past it");

/* ================================================================================================
   THE SHIPPED BUNDLE STILL CARRIES THE ROUNDS SINCE 14 (owner constraint, 2026-08-30: "as long as
   it doesn't impact the movers list still being accurate as of each round since round 14").

   Every act that rebuilds the bundle DROPS the retrospective block — `round_movers` builds `points`
   from the value-history columns, and a retro point is not one of those. It has happened twice
   (f1026eb dropped it, b53cde1 put it back; the FW1 finals edit dropped it again) and both times it
   was noticed by a person looking. This makes it a red.

   The re-emitter replays BANKED per-round values and does not re-price, so restoring the series is
   byte-exact and cheap:  python3 docs/evidence/walkforward_retro_2026-08-29/emit_retro_series.py
   ================================================================================================ */
/* `shipped` is the bundle holding the 2026 record (2026-12-04): the archive once the season closed, so
   the retrospective and the finals-week assertions below keep checking the record they were written
   for. The live season's own bundle carries no retro series (asserted in the production block). */
var shipped = (function () {
  var l = readBundle(path.join(__dirname, "..", "data", "movers.js"));
  return (l.season != null && Number(l.season) !== 2026 && fs.existsSync(ARCH26)) ? readBundle(ARCH26) : l;
})();
var shippedRetro = (shipped.points || []).filter(function (p) { return p.kind === "retro"; });
/* THE SERIES RUNS TO THE LAST FEED ROUND, NOT TO A NUMBER TYPED HERE. It was pinned at R24 and a
   finals week (feed round 25) then had to argue with the test to get on the board. The window is
   read off the bundle: 14 through the newest fed round, contiguous. A dropped series still fails
   loudly (it reads []), and a series that stops short of the newest round fails too — which is the
   FW1 defect itself. */
var lastFed = Math.max.apply(null, (shipped.rounds || [24]).map(Number));
var expectSeries = [];
for (var rr = 14; rr <= lastFed; rr++) expectSeries.push(rr);
eq(shippedRetro.map(function (p) { return p.after_round; }), expectSeries,
   "the SHIPPED bundle carries the whole retrospective series R14-R" + lastFed);
ok(shippedRetro.every(function (p) { return p.board && p.label; }),
   "every shipped retro point names the board it was priced on and carries its label");
var shippedRounds = shipped.rounds || [];
ok(shippedRounds.length >= 10 && shippedRounds[0] === 15,
   "the SHIPPED bundle still carries every stored round report from R15 (got " +
   shippedRounds.length + " starting at R" + shippedRounds[0] + ")");
var retroReadings = 0;
Object.keys(shipped.values || {}).forEach(function (k) {
  var bp = (shipped.values[k] || {}).byPoint || {};
  Object.keys(bp).forEach(function (id) { if (id.indexOf("retro-r") === 0) retroReadings++; });
});
ok(retroReadings > 8000,
   "the shipped retro points carry their per-player readings (" + retroReadings + " values)");

/* ---- THE OWNER OVERRIDE ON THIS PAGE (owner ruling 2026-09-01: "Display 58 for Brodie") ----------
   This module read `byPoint` straight out of the bundle, so it was the only surface not going through
   the override: Brodie showed 117 here against 58 on board, card, draft day and v0, at every point,
   stored and retro alike. It now scales on the way out of compare() — so RENDERING AND SORTING both
   follow the display, which is what the seam's own ruling requires ("ordering follows the display").

   The module is dual-target: no `window` means no MD.ovFactor, which must mean no scaling. Both halves
   are asserted, because a scaler that silently no-ops in node would make every test above it blind. */
(function () {
  var bundle = { values: {
    "will-brodie":  { name: "Will Brodie",  byPoint: { a: { v: 147, rank: 10 }, b: { v: 117, rank: 12 } } },
    "someone-else": { name: "Someone Else", byPoint: { a: { v: 200, rank: 1 },  b: { v: 210, rank: 1 } } } } };

  var plain = core.compare(bundle, "a", "b");
  var pb = plain.players.filter(function (p) { return p.key === "will-brodie"; })[0];
  eq([pb.prev_value, pb.cur_value, pb.value_change], [147, 117, -30],
     "no window -> no MD.ovFactor -> the engine values pass through untouched");

  global.window = { MD: {
    ovFactor: function (k) { return k === "will-brodie" ? 0.5 : 1; },
    ovRound: function (x) { var f = Math.floor(x), d = x - f;
      return d > 0.5 ? f + 1 : d < 0.5 ? f : (f % 2 === 0 ? f : f + 1); } } };
  var over = core.compare(bundle, "a", "b");
  var ob = over.players.filter(function (p) { return p.key === "will-brodie"; })[0];
  var oc = over.players.filter(function (p) { return p.key === "someone-else"; })[0];

  eq([ob.prev_value, ob.cur_value], [74, 58],
     "the overridden player is shown at his DISPLAY value at BOTH ends of the range");
  ok(ob.value_change === -16 && ob.cur_value - ob.prev_value === ob.value_change,
     "and the row is internally consistent on screen: cur - prev == the printed change");
  eq([oc.prev_value, oc.cur_value, oc.value_change], [200, 210, 10],
     "every non-overridden player is byte-untouched (an override cannot move another player)");

  /* THE ROUNDING IS PYTHON'S, NOT JAVASCRIPT'S. owner_overrides.py computes int(round(v*factor)) and
     Python rounds a .5 tie to EVEN, so 117 x 0.5 = 58.5 -> 58. Math.round(58.5) is 59, which would
     print 59 here against 58 on his card — the exact inconsistency this ruling closes, reintroduced
     one decimal further down. 147 x 0.5 = 73.5 -> 74 by the same rule. */
  ok(ob.cur_value === 58 && ob.prev_value === 74,
     "  ties round half-to-EVEN, matching owner_overrides.py — not Math.round, which would give 59");

  /* AND THE COST, STATED. Both ends round independently, and 73.5/58.5 round in OPPOSITE directions,
     so the percentage is NOT invariant: -20.41% on the engine values, -21.62% displayed. Deriving the
     change from unrounded halves instead would print a change that does not equal cur minus prev on
     screen, which is worse. Internal consistency wins; the drift is recorded here so it is a known
     property rather than a future bug report. */
  ok(ob.value_change_pct === -21.62,
     "  the percentage moves with the rounding (-20.41 -> -21.62) and that is the accepted trade");

  delete global.window;
  var after = core.compare(bundle, "a", "b");
  var ab = after.players.filter(function (p) { return p.key === "will-brodie"; })[0];
  eq([ab.prev_value, ab.cur_value], [147, 117],
     "and the bundle was never mutated — a second call without the override reads the engine values");
})();

/* ===============================================================================================
   A FINALS WEEK IS NAMED, NOT NUMBERED — on the card as well as in the selector.

   history.js turns a retro point's emitter label ("R14 · current model") into "Round 14" for the
   card, because the card already says re-priced everywhere it matters. Applied to a finals week
   that rule printed "Round 25" — a round that appears on no fixture — on the weekly-history row,
   the chart subtitle and the axis. The owner saw it on the downloadable app.

   The fix takes the NAME FROM THE POINT rather than adding a second finals table, so this asserts
   the real function out of the shipped source rather than a copy of it.
   =============================================================================================== */
(function () {
  var hsrc = fs.readFileSync(path.join(__dirname, "..", "app", "history.js"), "utf8");
  var m = /function retroLabel\(pt\)\s*\{[\s\S]*?\n    \}/.exec(hsrc);
  ok(!!m, "history.js carries retroLabel — the retro point's display name has one owner");
  var retroLabel = new Function("return (" + m[0] + ")")();
  eq(retroLabel({ label: "R14 · current model", after_round: 14 }), "Round 14",
     "a numbered round still reads Round 14");
  eq(retroLabel({ label: "Finals Week 1 · current model", after_round: 25 }), "Finals Week 1",
     "a FINALS WEEK reads its name, not Round 25");
  eq(retroLabel({ label: "Grand Final · current model", after_round: 29 }), "Grand Final",
     "…and so will every later week, without another edit here");
  eq(retroLabel({ label: "", after_round: 24 }), "Round 24",
     "a point with no label falls back to its round rather than rendering blank");

  /* AND THE SHIPPED BUNDLE ACTUALLY HAS ONE, so the assertions above are not describing a case
     that never occurs. */
  var finals = (shipped.points || []).filter(function (p) {
    return p.kind === "retro" && Number(p.after_round) > core.HOME_AND_AWAY_ROUNDS;
  });
  ok(finals.length > 0 && finals.every(function (p) { return !/^R\d/.test(String(p.label)); }),
     "every finals retro point on the SHIPPED bundle carries a named label (" +
     finals.map(function (p) { return p.label.split(" · ")[0]; }).join(", ") + ")");
})();

/* ===============================================================================================
   PHASE 0.2 (2026-10-13): A FINALS REPORT IS KEYED BY ITS FEED ROUND, BUT ITS POINT IS A COLUMN.

   reports['29'] is the Grand Final; the point it produced is gf-grand-final-30-9, an out-of-round
   column at after_round 24, because the calendar holds through finals. "29" is a point id nowhere.
   defaultPair returned to:"29" anyway, so on the shipped bundle the To <select> fell back to its
   first option, the strip read "To R29", and the baseline read "R24 · post-model" for a week of
   football; the Round Δ pill named "Round 29 vs Round 28". Every join from a report to a point now
   goes by the BOARD the report produced. Asserted on the SHIPPED bundle so each would go red again
   the day it was reintroduced; the in-season cases are asserted beside them so the season proper
   is shown unmoved.
   =============================================================================================== */
(function () {
  var reps = shipped.reports || {}, rounds = (shipped.rounds || []).slice();
  var newestKey = String(rounds[rounds.length - 1]), newest = reps[newestKey];
  var byBoard = {};
  (shipped.points || []).forEach(function (p) { if (p.kind !== "retro" && p.board) byBoard[String(p.board)] = p; });
  var toPt = byBoard[String(newest.board_md5_after)];
  ok(!!newest.finals_week && !!toPt && String(toPt.id) !== newestKey,
     "the shipped newest report is a finals week whose point is a COLUMN, not a point named by the report key (" +
     newestKey + " -> " + (toPt && toPt.id) + ")");

  var dp = core.defaultPair(shipped);
  var ids = (shipped.points || []).map(function (p) { return String(p.id); });
  ok(dp && ids.indexOf(dp.to) >= 0 && ids.indexOf(dp.from) >= 0,
     "bug 1 — defaultPair's two ends are both POINT IDS on the shipped bundle (" + JSON.stringify(dp) + ")");
  // THE RELATIONSHIP, NOT THIS MONTH'S SHAPE (RULEBOOK P4; restated 2026-10-13 when an engine act landed on
  // top of the Grand Final): the default pair ends at the newest STORED point only when a report produced
  // that point's board (football). In the window after a model change — the newest stored point has a
  // board no report produced — the default is the newest one-round RETRO pair, as the app's rule says.
  var storedPts = (shipped.points || []).filter(function (p) { return p.kind !== "retro"; });
  var newestStored = storedPts[storedPts.length - 1];
  var footballNewest = !!newestStored && String(newestStored.board) === String(newest.board_md5_after);
  var retroIds = (shipped.points || []).filter(function (p) { return p.kind === "retro"; }).map(function (p) { return String(p.id); });
  if (footballNewest) {
    eq(dp, { from: String(newest.previous_round), to: String(toPt.id) },
       "bug 1 — ...and they are the newest report's baseline and the point whose board that report produced");
    var cmp = core.compare(shipped, dp.from, dp.to);
    ok(cmp && !cmp.synthetic && String(cmp.submitted_round) === newestKey && cmp.players.length === newest.players.length,
       "bug 1 — compare() resolves the column id to the STORED report (played/DNP facts kept), not a synthetic diff");
  } else {
    eq(dp, { from: retroIds[retroIds.length - 2], to: retroIds[retroIds.length - 1] },
       "bug 1 — after a model change (newest stored point " + newestStored.id + " has no report) the default is the newest one-round retro pair");
    var cmpR = core.compare(shipped, String(newest.previous_round), String(toPt.id));
    ok(cmpR && !cmpR.synthetic && String(cmpR.submitted_round) === newestKey,
       "bug 1 — ...and the newest report's own pair still resolves to the STORED report by column id");
  }
  ok(core.compare(shipped, "23", "24").synthetic === true,
     "an in-season pair that is not a report's own pair is still a synthetic diff");
  var r24 = core.compare(shipped, String(reps["24"].previous_round), "24");
  ok(r24 && !r24.synthetic && r24.submitted_round === 24, "an in-season report's own pair still resolves by its round id");

  eq(core.pointFor(shipped, newestKey) && core.pointFor(shipped, newestKey).id, toPt.id,
     "pointFor resolves a finals report key to the column its board produced");
  eq(core.pointFor(shipped, "24") && core.pointFor(shipped, "24").id, "24", "pointFor resolves a round key to the round point");
  eq(core.pointFor(shipped, "no-such-point"), null, "pointFor is null for an id that is neither a point nor a report");
  ok(core.storedReport(shipped, toPt.id) === newest && core.storedReport(shipped, "24") === reps["24"] &&
     core.storedReport(shipped, "retro-r24") === null,
     "storedReport: by board for a column, by id for a round, never for a retro point");

  eq(core.pointName(shipped, newestKey, false), core.finalsName(toPt.id),
     "bug 1 — pointName('" + newestKey + "') is the week's name (" + core.finalsName(toPt.id) + "), not 'R" + newestKey + "'");
  eq(core.pointName(shipped, String(newest.previous_round), false), core.finalsName(newest.previous_round),
     "bug 1 — the baseline of a finals report is named by its week, not 'R24 · post-model'");
  eq(core.pointName(shipped, "24", false), "R24", "pointName keeps the short in-season form");
  eq(core.pointName(shipped, "24", true), "Round 24", "...and the long one");
  eq(core.pointName(shipped, "retro-r24", false), "R24 · current model", "a retro round still reads 'current model'");
  eq(core.pointName(shipped, "retro-r25", false), "Finals Week 1 · current model",
     "a retro FINALS point takes its week name from the point (as history.js's retroLabel does)");
  var mcIds = (shipped.model_changes || []).map(function (c) { return String(c.between[1]); });
  ok(mcIds.length > 0 && mcIds.every(function (id) { return /post-model$/.test(core.pointName(shipped, id, false) || ""); }),
     "a model-change column still reads 'R<n> · post-model' — the finals name is for football only");
  ok(mcIds.every(function (id) { return core.finalsName(id) === null && !core.isFootball(shipped, core.pointFor(shipped, id)); }),
     "no model-change column is a finals week, and none is football");

  var pair = core.footballPair(shipped, newest);
  eq(pair && [pair.to, pair.from], [String(toPt.id), String(newest.previous_round)],
     "bug 3 — footballPair names the newest report's column vs its previous football point");
  eq(pair && (pair.toLabel + " vs " + pair.fromLabel), core.finalsName(toPt.id) + " vs " + core.finalsName(newest.previous_round),
     "bug 3 — ...by their week names (" + pair.toLabel + " vs " + pair.fromLabel + "), never 'Round 29 vs Round 28'");
  var p24 = core.footballPair(shipped, reps["24"]);
  eq(p24 && [p24.to, p24.from, p24.toLabel, p24.fromLabel], ["24", "23", "Round 24", "Round 23"],
     "bug 3 — in season the pair walks back over the model changes to the previous ROUND: Round 24 vs Round 23");
  var p15 = core.footballPair(shipped, reps["15"]);
  eq(p15 && [p15.to, p15.from, p15.toLabel, p15.fromLabel], ["15", "14", "Round 15", "Round 14"],
     "...and the first stored report pairs with the baseline round");
})();

console.log("  " + "-".repeat(60));
if (fails) { console.log("MOVERS TESTS: " + fails + " FAIL / " + n); process.exit(1); }
console.log("MOVERS TESTS: ALL " + n + " PASS");
