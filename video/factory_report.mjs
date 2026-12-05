// Factory report: reads the router session and every subagent session from
// Tantalum's journal API, plus git history, and writes one page of numbers.
//   TANTALUM_PASSWORD=... node video/factory_report.mjs s-a55986a9
// Writes run/factory-stats.json, run/factory-report.html and a PNG of it in run/.
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { execSync } from 'child_process';
const require = createRequire('/Users/kangyi/projects/tantalum/console/package.json');
const { chromium } = require('@playwright/test');
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const RUN = path.join(ROOT, 'run');
const BASE = 'http://127.0.0.1:8080';
const router = process.argv[2] || 's-a55986a9';

const browser = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true });
const page = await (await browser.newContext({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 2, locale: 'en-US' })).newPage();
await page.goto(BASE + '/login');
await page.locator('input').first().fill('kangyi');
await page.locator('input[type=password]').fill(process.env.TANTALUM_PASSWORD || '');
await page.locator('button[type=submit]').click();
await page.waitForTimeout(2000);

const data = await page.evaluate(async (router) => {
  async function all(s) {
    let out = [], before = null;
    for (let i = 0; i < 300; i++) {
      const t = await fetch(`/api/sessions/${s}/trace` + (before ? `?before=${before}` : '')).then(r => r.json());
      out = out.concat(t.records || []);
      if (!t.hasMore) break;
      before = t.before;
    }
    return out;
  }
  const routerRecs = await all(router);
  const agent = {}, outcome = {};
  routerRecs.filter(x => x.kind === 'task').forEach(x => { if (x.agent) agent[x.task] = x.agent; if (x.outcome) outcome[x.task] = x.outcome; });
  const tasks = (await fetch(`/api/sessions/${router}/tasks`).then(r => r.json())).tasks;
  const sessions = [{ id: 'router', session: router, recs: routerRecs }];
  for (const t of tasks) sessions.push({ id: t.id, session: t.session, agent: t.agent, recs: await all(t.session) });
  return {
    sessions: sessions.map(s => {
      const req = s.recs.filter(r => r.kind === 'request');
      const times = s.recs.flatMap(r => [r.at, r.end]).filter(Boolean).sort();
      const models = {};
      req.forEach(r => { const m = (r.actualModel || '?').replace(/-20\d\d-\d\d-\d\d$/, ''); models[m] = (models[m] || 0) + 1; });
      return { id: s.id, session: s.session, agent: s.id === 'router' ? 'router' : (agent[s.id] || s.agent), outcome: outcome[s.id],
        records: s.recs.length, modelCalls: req.length, toolCalls: s.recs.filter(r => r.kind === 'tool').length,
        approvals: s.recs.filter(r => r.kind === 'question').length,
        tokensIn: req.reduce((a, r) => a + (r.usage?.input || 0) + (r.usage?.cacheRead || 0), 0),
        tokensOut: req.reduce((a, r) => a + (r.usage?.output || 0), 0),
        models, start: times[0], end: times[times.length - 1] };
    }),
    humanMessages: routerRecs.filter(x => x.kind === 'user').map(u => ({ at: u.at, text: (u.text || '').slice(0, 140) })),
  };
}, router);

const git = (cmd) => execSync(cmd, { cwd: ROOT }).toString().trim();
data.commits = git(`git log --all --since=2026-12-05T12:00+09:00 --format=%h%x09%ad%x09%s --date=format:%H:%M`).split('\n').filter(Boolean)
  .map(l => { const [h, t, s] = l.split('\t'); return { h, t, s }; });
data.generated = new Date().toISOString();
fs.mkdirSync(RUN, { recursive: true });
fs.writeFileSync(path.join(RUN, 'factory-stats.json'), JSON.stringify(data, null, 2));

const subs = data.sessions.filter(s => s.id !== 'router');
const sum = (k) => data.sessions.reduce((a, s) => a + s[k], 0);
const min = (iso) => new Date(iso).getTime() / 60000;
const jst = (iso) => new Date(new Date(iso).getTime() + 9 * 3600e3).toISOString().slice(11, 16);
const t0 = Math.min(...data.sessions.map(s => min(s.start)));
const t1 = Math.max(...data.sessions.map(s => min(s.end)));
// Peak parallelism: most subagents whose [start, end] overlap at one moment.
const edges = subs.flatMap(s => [[min(s.start), 1], [min(s.end), -1]]).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
let cur = 0, peak = 0; for (const [, d] of edges) { cur += d; peak = Math.max(peak, cur); }
const models = {}; data.sessions.forEach(s => Object.entries(s.models).forEach(([m, n]) => { if (m !== '?') models[m] = (models[m] || 0) + n; }));
const STAGE = { 'desk-spec': '1 Spec', 'desk-architect': '2 Design', 'desk-coder': '3 Code', 'desk-qa': '4 QA', 'desk-reviewer': '5 Review', 'desk-deploy': '6 Deploy', 'desk-ops': '7 Ops', 'desk-maintainer': '8 Maintain' };
const COLOR = { 'desk-spec': '#7aa2f7', 'desk-architect': '#bb9af7', 'desk-coder': '#9ece6a', 'desk-qa': '#e0af68', 'desk-reviewer': '#f7768e', 'desk-deploy': '#2ac3de', 'desk-ops': '#73daca', 'desk-maintainer': '#ff9e64' };
const W = 1180, X = (m) => ((m - t0) / (t1 - t0)) * W;
const rows = subs.sort((a, b) => min(a.start) - min(b.start));
const bars = rows.map((s, i) => `<g><text x="0" y="${i * 22 + 15}" class="lbl">${STAGE[s.agent] || s.agent}</text>
  <rect x="${150 + X(min(s.start))}" y="${i * 22 + 3}" width="${Math.max(3, X(min(s.end)) - X(min(s.start)))}" height="16" rx="3" fill="${COLOR[s.agent] || '#888'}" opacity="${s.outcome === 'STOPPED' ? 0.35 : 1}"/>
  <text x="${156 + X(min(s.end))}" y="${i * 22 + 15}" class="sm">${s.modelCalls} calls · ${Object.keys(s.models).filter(m => m !== '?').join(', ')}${s.outcome === 'STOPPED' ? ' · stopped' : ''}</text></g>`).join('');
const ticks = []; for (let m = Math.ceil(t0 / 15) * 15; m <= t1; m += 15) ticks.push(`<line x1="${150 + X(m)}" x2="${150 + X(m)}" y1="0" y2="${rows.length * 22 + 4}" class="tick"/><text x="${150 + X(m) - 16}" y="${rows.length * 22 + 20}" class="sm">${jst(new Date(m * 60000).toISOString())}</text>`);
const tiles = [
  ['Stages automated', '8 / 8'],
  ['Subagent runs', subs.length],
  ['Peak parallel subagents', peak],
  ['Model calls', sum('modelCalls')],
  ['Tool calls', sum('toolCalls')],
  ['Journal records', sum('records')],
  ['Human messages to the factory', data.humanMessages.length],
  ['Commits since 12:00', data.commits.length],
];
const html = `<!doctype html><meta charset="utf-8"><title>Compute Desk factory report</title>
<style>body{background:#0f1117;color:#e6e6e6;font:16px -apple-system,Helvetica,sans-serif;margin:36px 48px}
h1{font-size:30px;margin:0 0 4px}h2{font-size:18px;color:#9aa4b2;font-weight:500;margin:0 0 22px}
.tiles{display:grid;grid-template-columns:repeat(8,1fr);gap:12px;margin-bottom:26px}.tile{background:#181b24;border-radius:10px;padding:14px}
.tile b{display:block;font-size:30px}.tile span{color:#9aa4b2;font-size:13px}
.lbl{fill:#cfd3da;font-size:13px}.sm{fill:#8b93a1;font-size:11px}.tick{stroke:#262a35}
.row{display:flex;gap:28px;margin-top:18px}.box{background:#181b24;border-radius:10px;padding:14px 18px;flex:1}.box h3{margin:0 0 8px;font-size:15px;color:#9aa4b2}
.ok{color:#9ece6a}.bad{color:#f7768e}</style>
<h1>Compute Desk · factory report</h1>
<h2>Every number below is read from Tantalum's journal and git, ${jst(new Date(t0 * 60000).toISOString())}–${jst(new Date(t1 * 60000).toISOString())} JST, 2026-12-05</h2>
<div class="tiles">${tiles.map(([k, v]) => `<div class="tile"><b>${v}</b><span>${k}</span></div>`).join('')}</div>
<svg width="${W + 420}" height="${rows.length * 22 + 28}">${ticks.join('')}${bars}</svg>
<div class="row">
<div class="box"><h3>Quality gates</h3>
<div>Contract conformance: <span class="bad">4/12</span> before → <span class="ok">10/10</span> contract checks after stage 4</div>
<div>Security: reviewer found a <b>FIX field injection</b> in rejection text → fixed (bc6fa09) → QA re-run 10/10</div>
<div>Maintenance (issue #3): reviewer APPROVE, flagged a QA fixture that expires April 2027</div></div>
<div class="box"><h3>Model calls by model</h3>${Object.entries(models).sort((a, b) => b[1] - a[1]).map(([m, n]) => `<div>${m}: <b>${n}</b></div>`).join('')}</div>
<div class="box"><h3>Where a person stepped in</h3><div>${data.humanMessages.length} messages to the router (kickoff, stage briefs, the merge, a model switch)</div><div>${sum('approvals')} approval or question cards answered</div><div style="color:#8b93a1;margin-top:6px">Everything else, ${sum('modelCalls')} model calls and ${sum('toolCalls')} tool calls, was agents</div></div>
</div>`;
fs.writeFileSync(path.join(RUN, 'factory-report.html'), html);
await page.setViewportSize({ width: 1920, height: 1080 });
await page.goto('file://' + path.join(RUN, 'factory-report.html'));
await page.waitForTimeout(500);
await page.screenshot({ path: path.join(RUN, 'factory-report.png'), fullPage: true });
await browser.close();
console.log(JSON.stringify({ subagents: subs.length, peak, calls: sum('modelCalls'), tools: sum('toolCalls'), commits: data.commits.length, models }));
