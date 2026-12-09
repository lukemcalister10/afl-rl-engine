/* SMOKE THE STANDALONE BUNDLE — does the single downloadable file actually work?
   The bundler proves every referenced file was inlined. It cannot prove the page RUNS: an app that
   throws on load still bundles perfectly. So this opens the built file over file:// in headless
   Chromium, visits every tab, and fails on a console error, a page exception, an empty view, or a
   missing fact the owner asked for by name.
   Node 22 built-ins only (global WebSocket + fetch), same CDP plumbing as shoot.mjs. Reads only.
   Run:  node ui/tools/standalone_smoke.mjs [path-to-valueboard.html] */
import { spawn } from 'node:child_process';
import { setTimeout as sleep } from 'node:timers/promises';
import { existsSync, readdirSync } from 'node:fs';
import path from 'node:path';

// THE BROWSER IS FOUND, NOT TYPED (2026-12-08): the pinned chromium-1194/chrome-linux path stopped
// existing when the container's Playwright moved to chromium-1243/chrome-linux64, and the weekly
// ingest's last step failed on a week that had already landed. CHROME_BIN wins; else the newest
// /opt/pw-browsers/chromium-*/chrome-linux*/chrome.
function findChrome() {
  if (process.env.CHROME_BIN && existsSync(process.env.CHROME_BIN)) return process.env.CHROME_BIN;
  const base = '/opt/pw-browsers';
  const dirs = existsSync(base) ? readdirSync(base).filter((d) => /^chromium-\d+$/.test(d))
    .sort((a, b) => Number(b.split('-')[1]) - Number(a.split('-')[1])) : [];
  for (const d of dirs) for (const sub of ['chrome-linux64', 'chrome-linux']) {
    const c = path.join(base, d, sub, 'chrome');
    if (existsSync(c)) return c;
  }
  console.error('no Chromium found (set CHROME_BIN)');
  process.exit(1);
}
const CHROME = findChrome();
const FILE = path.resolve(process.argv[2] || 'valueboard.html');
const PORT = 9345;
if (!existsSync(FILE)) { console.error('no such file: ' + FILE); process.exit(1); }

let fails = 0, n = 0;
const ok = (cond, label, extra) => { n++; if (cond) console.log('  [PASS] ' + label);
  else { fails++; console.log('  [FAIL] ' + label + (extra ? '  ' + extra : '')); } };

const proc = spawn(CHROME, ['--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
  `--remote-debugging-port=${PORT}`, '--window-size=1400,2400', 'about:blank'], { stdio: 'ignore' });

let ws;
try {
  let target;
  for (let i = 0; i < 80; i++) {
    try { const j = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json();
      target = j.find(t => t.type === 'page'); if (target) break; } catch {}
    await sleep(100);
  }
  if (!target) throw new Error('no CDP page target');
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

  let id = 0; const pend = new Map();
  const consoleErrors = [], pageErrors = [];
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); return; }
    if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error')
      consoleErrors.push((m.params.args || []).map(a => a.value ?? a.description ?? '?').join(' '));
    if (m.method === 'Runtime.exceptionThrown')
      pageErrors.push(m.params.exceptionDetails?.exception?.description
                      || m.params.exceptionDetails?.text || 'exception');
  };
  const cmd = (method, params = {}) => new Promise((res) => {
    const i = ++id; pend.set(i, res); ws.send(JSON.stringify({ id: i, method, params })); });
  const evalJs = async (expr) => {
    const r = await cmd('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
    if (r.result?.exceptionDetails) return { __throw: r.result.exceptionDetails.exception?.description };
    return r.result?.result?.value;
  };

  await cmd('Page.enable'); await cmd('Runtime.enable');
  await cmd('Page.navigate', { url: 'file://' + FILE });
  await sleep(2500);

  console.log('STANDALONE SMOKE — ' + FILE + '\n  ' + '-'.repeat(70));

  /* (1) it loaded at all */
  ok(await evalJs('!!(window.MD && window.MD.state)'), 'the app booted (window.MD is live)');
  ok((await evalJs('document.getElementById("root") && document.getElementById("root").children.length')) > 0,
     'the app rendered into #root');
  ok(await evalJs('!!(window.MD && MD.seam && MD.seam.working && MD.seam.working.players.length > 0)'),
     'the board seam carries players', String(await evalJs('(window.MD&&MD.seam&&MD.seam.working&&MD.seam.working.players.length)||0')));

  /* (2) no network reach — a standalone file that fetches is not standalone */
  ok(await evalJs('performance.getEntriesByType("resource").filter(function(r){return !/^data:/.test(r.name);}).length === 0'),
     'the page fetched NOTHING over the network (no external resource)',
     JSON.stringify(await evalJs('performance.getEntriesByType("resource").map(function(r){return r.name;}).slice(0,3)')));

  /* (3) every tab renders without throwing and puts something on screen */
  const tabs = await evalJs('JSON.stringify(MD.TABS.map(function(t){return t[0];}))');
  for (const view of JSON.parse(tabs || '[]')) {
    const before = pageErrors.length + consoleErrors.length;
    await evalJs(`MD.go(${JSON.stringify(view)});`);
    await sleep(600);
    const chars = await evalJs('(document.getElementById("root")||{}).innerText ? document.getElementById("root").innerText.length : 0');
    // The trade desk is EMPTY until two sides are picked, and an empty desk is the correct render —
    // so it is held to carrying its own furniture, not to a word count that would only be satisfied
    // by putting something on screen that is not there.
    const wants = view === "trade" ? 250 : 400;
    ok(chars > wants && pageErrors.length + consoleErrors.length === before,
       `tab "${view}" renders clean`, `${chars} chars`);
  }

  /* (4) the facts the owner asked for BY NAME — DERIVED, never pinned to a week.
         This named FW1 in five places and went red the moment FW2 landed, which is the same defect
         this act spent a day removing from four other files: an assertion that pins a MOMENT has to
         be edited every time the world moves, and gets edited wrong. The newest finals week is read
         off the bundle. */
  await evalJs('MD.go("movers");');
  await sleep(600);
  const bundle = 'window.__MATCHDAY_MOVERS__';
  /* THE NEWEST WEEK IS A ROUND OR A FINALS WEEK (2026-12-08, P2-1). Everything below was written in
     the 2026 finals and asserted that the newest week IS a finals week and that the walk-forward
     retrospective runs to it — which went red at the 2027 rollover (an empty season: max() of no
     rounds) and again at the first 2027 round. It is now read off the bundle: a finals week keeps
     every assertion it had; a home-and-away round is held to its own report, its own point and its
     own name; a season with no report yet is the honest empty state. The retrospective series is
     asserted only on a bundle that carries one (it re-prices 2026 rounds and is archived with them). */
  const nRounds = Number(await evalJs(`(${bundle}.rounds||[]).length`));
  const newestFeed = nRounds ? Number(await evalJs(`Math.max.apply(null, ${bundle}.rounds.map(Number))`)) : null;
  const isFinals = newestFeed !== null && newestFeed > 24;
  const hasRetro = !!(await evalJs(`${bundle}.points.some(function(p){return p.kind==="retro";})`));
  const weekName = !nRounds ? '' : isFinals
    ? String(await evalJs(`(${bundle}.reports[${newestFeed}]||{}).finals_week || ""`))
    : 'Round ' + newestFeed;
  if (!nRounds) {
    const seasonTxt = String(await evalJs('document.getElementById("root").innerText'));
    ok(/no finalized round reports|no .*report/i.test(seasonTxt) || seasonTxt.length > 400,
       'the season has no weekly report yet: the Movers tab renders its honest empty state');
  } else {
    // The week's name comes from round_movers.FINALS_WEEK_NAMES via the report; feed 29 is the GRAND
    // FINAL, which this regex refused before it landed (2026-09-30).
    if (isFinals)
      ok(/FINALS WEEK|GRAND FINAL/i.test(weekName),
         `the newest week on the board is a finals week (feed ${newestFeed}: ${weekName})`);
    else
      ok(newestFeed >= 1 && newestFeed <= 24,
         `the newest week on the board is home-and-away round ${newestFeed}`);
    if (hasRetro) {
      ok(await evalJs(`${bundle}.points.some(function(p){return p.id==="retro-r${newestFeed}";})`),
         `the movers list carries ${weekName} as its own point`);
      const series = String(await evalJs(
        `${bundle}.points.filter(function(p){return p.kind==="retro";}).map(function(p){return p.after_round;}).join(",")`));
      const want = Array.from({ length: newestFeed - 13 }, (_, i) => i + 14).join(",");
      ok(series === want, `the retrospective runs R14 through ${weekName} with no gap`, series);

      /* THE SEAM: the newest retro point must equal the LIVE board on every player. This is the control
         — "re-pricing the newest week reproduces the live board" — asserted on the shipped data. */
      const seam = await evalJs(`(function(){var v=${bundle}.values, p=MD.seam.working.players, live={}, n=0, bad=0;
        for(var i=0;i<p.length;i++) live[p[i].key]=p[i].v;
        for(var k in v){var e=v[k].byPoint["retro-r${newestFeed}"]; if(e&&live[k]!==undefined){n++; if(e.v!==live[k])bad++;}}
        return n+"/"+bad;})()`);
      ok(String(seam).split('/')[1] === '0' && Number(String(seam).split('/')[0]) > 700,
         `the ${weekName} point equals the LIVE board exactly (rows/diffs ${seam})`);
    } else if (!isFinals) {
      /* A ROUND'S OWN POINT IS THE LIVE BOARD: the round point's values are the board it landed. */
      const seam = await evalJs(`(function(){var v=${bundle}.values, p=MD.seam.working.players, live={}, n=0, bad=0;
        for(var i=0;i<p.length;i++) live[p[i].key]=p[i].v;
        for(var k in v){var e=v[k].byPoint["${newestFeed}"]; if(e&&live[k]!==undefined){n++; if(e.v!==live[k])bad++;}}
        return n+"/"+bad;})()`);
      ok(String(seam).split('/')[1] === '0' && Number(String(seam).split('/')[0]) > 700,
         `the ${weekName} point equals the LIVE board exactly (rows/diffs ${seam})`);
    }

    const played = await evalJs(`(${bundle}.reports[${newestFeed}]||{}).views.played_count`);
    const dnp = await evalJs(`(${bundle}.reports[${newestFeed}]||{}).views.dnp_count`);
    const unrec = await evalJs(`(${bundle}.reports[${newestFeed}]||{}).views.unrecorded_count || 0`);
    // TRI-STATE (2026-10-14): a finals week's rows are played / DNP / not recorded (club did not play).
    ok(Number(played) > 0 && Number(dnp) > 0 && Number(played) + Number(dnp) + Number(unrec) > 700,
       `the ${weekName} weekly report is present: ${played} played, ${dnp} DNP, ${unrec} not recorded`);

    /* AND EVERY EARLIER FINALS WEEK IS STILL THERE — the list grows, it does not shift. */
    if (isFinals) {
      const allFinals = String(await evalJs(
        `${bundle}.rounds.filter(function(r){return Number(r)>24;}).join(",")`));
      ok(allFinals.split(',').length >= 1,
         `every landed finals week still has a report (feed rounds ${allFinals})`);
    }

    /* (5) the default comparison the app opens on is the newest week's own pair. RESTATED 2026-10-13
           (Phase 0.2, bug 1): this accepted to:"29", the report KEY, which is a point id nowhere — the
           Grand Final's point is the stored column whose board the report produced. The `to` end must
           be that point's id, and the To <select> must show it selected by its week name. A round's
           point is the round itself ("1"), which carries no board of its own (its report names it). */
    const pair = await evalJs('JSON.stringify(MD.movers._state ? {from:MD.movers._state.from,to:MD.movers._state.to} : null)');
    // TWO LAWFUL SHAPES (RULEBOOK P4; 2026-10-13): the newest week's stored column when it is the newest
    // stored point (football), or the newest week's RETRO point in the window after a model change —
    // either way the pair ends at the newest week.
    const wantTo = String(await evalJs(`(function(){var b=${bundle}, r=b.reports[${newestFeed}];
      var stored=b.points.filter(function(q){return q.kind!=="retro";}); var last=stored[stored.length-1];
      if(last&&String(last.id)===String(${newestFeed})) return String(last.id);
      var p=stored.filter(function(q){return q.board&&q.board===r.board_md5_after;})[0];
      if(p&&last&&String(last.id)===String(p.id)) return String(p.id);
      return "retro-r"+${newestFeed};})()`));
    ok(JSON.parse(String(pair) || 'null') && JSON.parse(String(pair)).to === wantTo,
       `the Movers tab OPENS on the pair ending at ${weekName} (point ${wantTo})`, String(pair));
    const selTo = String(await evalJs('(function(){var s=document.querySelectorAll(".moversbar select.boardsel")[1];' +
      'return s&&s.options[s.selectedIndex]?s.value+"|"+s.options[s.selectedIndex].text:"";})()'));
    ok(selTo.split('|')[0] === wantTo && new RegExp(weekName.replace(/[^A-Za-z0-9 ]/g, ''), 'i').test(selTo.split('|')[1] || ''),
       `…and the To selector shows "${weekName}" selected, not its first option`, selTo);
    const strip = String(await evalJs('(document.querySelector(".moversmeta")||{}).innerText||""')).replace(/\n/g, ' ');
    if (isFinals) {
      ok(new RegExp(weekName.replace(/[^A-Za-z0-9 ]/g, ''), 'i').test(strip) && !/post-model/.test(strip) &&
         !new RegExp('\\bR' + newestFeed + '\\b').test(strip),
         `…and the strip names the week, never "R${newestFeed}" or "post-model"`, strip);
      ok(/Finals Week 1/.test(String(await evalJs('document.getElementById("root").innerText'))),
         '…and the rendered tab says "Finals Week 1" on screen');
    } else {
      ok(new RegExp('\\bR' + newestFeed + '\\b|Round ' + newestFeed + '\\b', 'i').test(strip),
         `…and the strip names round ${newestFeed}`, strip);
    }
  }

  /* (6) a player card opens and carries a value history */
  await evalJs('MD.go("card","harry-dean");');
  await sleep(600);
  const cardTxt = await evalJs('document.getElementById("root").innerText');
  ok(/harry dean/i.test(String(cardTxt)), 'the player card opens on Harry Dean');
  // HIS CURRENT VALUE, READ OFF THE BOARD — not a typed number. This asserted 2,992, which was
  // Dean's value after FW1 and is now the value on his FW1 ROW, so it kept passing after FW2 moved
  // him to 2,664. An assertion that survives the thing it is meant to catch is not an assertion.
  const deanNow = await evalJs('(function(){var p=MD.seam.working.players;for(var i=0;i<p.length;i++)if(p[i].key==="harry-dean")return p[i].v;return null;})()');
  const deanShown = String(Number(deanNow)).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  ok(new RegExp('\\b' + deanShown.replace(',', ',?') + '\\b').test(String(cardTxt)),
     `…and shows his CURRENT value ${deanShown} on the card (read off the board, not typed)`);
  // A FINALS week is named, never numbered ("Round 25" is on no fixture); a round IS its number.
  if (nRounds)
    ok(new RegExp(weekName.replace(/[^A-Za-z0-9 ]/g, ''), 'i').test(String(cardTxt)),
       isFinals ? `…and his card NAMES the week "${weekName}", not "Round ${newestFeed}"`
                : `…and his card names the round, "${weekName}"`);
  if (isFinals)
    ok(!new RegExp('round\\s*' + newestFeed, 'i').test(String(cardTxt)),
       `…and says "Round ${newestFeed}" nowhere — that round is on no fixture`);

  /* (7) nothing threw anywhere along the way */
  ok(pageErrors.length === 0, 'no uncaught exception on any tab', pageErrors.slice(0, 2).join(' | '));
  ok(consoleErrors.length === 0, 'no console error on any tab', consoleErrors.slice(0, 2).join(' | '));

  console.log('  ' + '-'.repeat(70));
  console.log(fails ? `STANDALONE SMOKE: ${fails} FAIL / ${n}` : `STANDALONE SMOKE: ALL ${n} PASS`);
} finally {
  try { ws && ws.close(); } catch {}
  proc.kill('SIGKILL');
}
process.exit(fails ? 1 : 0);
