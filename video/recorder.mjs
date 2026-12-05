// Evidence recorder: logs in to the local Tantalum console in its own Chrome
// window and saves a screenshot every few seconds of whatever page the file
// evidence/.follow names (one URL). Run with TANTALUM_PASSWORD in the env.
//   node video/recorder.mjs
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
const require = createRequire(process.env.PW_FROM || '/Users/kangyi/projects/tantalum/console/package.json');
const { chromium } = require('@playwright/test');

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const OUT = path.join(ROOT, 'evidence');
const FOLLOW = path.join(OUT, '.follow');
const BASE = 'http://127.0.0.1:8080';
const EVERY = Number(process.env.EVERY_MS || 3000);

const browser = await chromium.launch({
  executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true });
const context = await browser.newContext({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 2, locale: 'en-US' });
const page = await context.newPage();
await page.goto(BASE + '/login');
await page.locator('input').first().fill(process.env.TANTALUM_USER || 'kangyi');
await page.locator('input[type=password]').fill(process.env.TANTALUM_PASSWORD || '');
await page.locator('button[type=submit]').click();
await page.waitForTimeout(2000);
let current = '';
for (;;) {
  try {
    const want = fs.existsSync(FOLLOW) ? fs.readFileSync(FOLLOW, 'utf8').trim() : BASE + '/';
    if (want && want !== current) { await page.goto(want); current = want; await page.waitForTimeout(1500); }
    const stamp = new Date().toISOString().replace(/[:.]/g, '-');
    await page.screenshot({ path: path.join(OUT, `${stamp}.png`) });
  } catch (e) { console.error(String(e)); }
  await new Promise(r => setTimeout(r, EVERY));
}
