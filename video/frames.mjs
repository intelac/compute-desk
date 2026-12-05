// Render the video's shots as 1920x1080 PNGs with burned-in English subtitles,
// then write run/video/storyboard.tsv for video/assemble.swift.
//   node video/frames.mjs            (reads video/shots.json)
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
const require = createRequire('/Users/kangyi/projects/tantalum/console/package.json');
const { chromium } = require('@playwright/test');
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const OUT = path.join(ROOT, 'run', 'video');
fs.mkdirSync(OUT, { recursive: true });
const shots = JSON.parse(fs.readFileSync(path.join(ROOT, 'video', 'shots.json'), 'utf8'));

const CSS = `*{box-sizing:border-box}body{margin:0;width:1920px;height:1080px;background:#0b0d12;color:#e8eaf0;font-family:-apple-system,"Helvetica Neue",Helvetica,sans-serif;overflow:hidden}
.stage{position:absolute;inset:0 0 150px 0;display:flex;align-items:center;justify-content:center;padding:28px 40px 12px}
.stage img{max-width:100%;max-height:100%;border-radius:12px;box-shadow:0 10px 40px rgba(0,0,0,.6);object-fit:contain}
.stage.duo{gap:24px}.stage.duo img{max-width:49%}
.sub{position:absolute;left:0;right:0;bottom:0;height:150px;display:flex;align-items:center;justify-content:center;padding:0 90px;text-align:center;font-size:42px;font-weight:600;line-height:1.2;background:#0b0d12}
.chip{position:absolute;top:26px;left:40px;background:#e0af68;color:#0b0d12;font-weight:700;font-size:24px;padding:6px 16px;border-radius:8px;letter-spacing:.5px}
.card{position:absolute;inset:0 0 150px 0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.card h1{font-size:96px;margin:0 0 18px;letter-spacing:-1px}.card p{font-size:40px;color:#9aa4b2;margin:6px 0}
.flow{display:flex;align-items:center;gap:26px;font-size:34px}.box{border:2px solid #3b4252;border-radius:14px;padding:26px 30px;background:#141821;min-width:230px}
.box b{display:block;font-size:40px;margin-bottom:6px}.box span{color:#9aa4b2;font-size:26px}.arrow{color:#e0af68;font-size:48px}
.tree{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin-top:40px;width:1500px}.tree .box{min-width:0;padding:18px}
.tree .box b{font-size:30px}.hi{border-color:#e0af68}.code{font-family:Menlo,monospace;font-size:30px;text-align:left;background:#141821;border-radius:14px;padding:30px 40px;color:#c0caf5;white-space:pre;line-height:1.5}`;

const browser = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true });
const page = await (await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 })).newPage();
const lines = [];
const src = (p) => 'file://' + (path.isAbsolute(p) ? p : path.join(ROOT, p));
for (const [i, s] of shots.entries()) {
  let body = '';
  if (s.html) body = `<div class="card">${s.html}</div>`;
  else if (s.images) body = `<div class="stage duo">${s.images.map(p => `<img src="${src(p)}">`).join('')}</div>`;
  else body = `<div class="stage"><img src="${src(s.image)}"></div>`;
  if (s.chip) body += `<div class="chip">${s.chip}</div>`;
  body += `<div class="sub">${s.sub}</div>`;
  const htmlFile = path.join(OUT, 'shot.html');
  fs.writeFileSync(htmlFile, `<!doctype html><meta charset="utf-8"><style>${CSS}</style>${body}`);
  await page.goto('file://' + htmlFile);
  await page.waitForFunction(() => [...document.images].every(i => i.complete && i.naturalWidth > 0), null, { timeout: 15000 });
  await page.waitForTimeout(200);
  const file = path.join(OUT, String(i + 1).padStart(2, '0') + '.png');
  await page.screenshot({ path: file });
  lines.push(`${file}\t${s.seconds}`);
}
fs.writeFileSync(path.join(OUT, 'storyboard.tsv'), lines.join('\n') + '\n');
await browser.close();
console.log(shots.length, 'shots,', shots.reduce((a, s) => a + s.seconds, 0), 'seconds');
