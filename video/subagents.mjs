// Snapshot every subagent (task) session of a router session: top and bottom of each conversation.
//   TANTALUM_PASSWORD=... node video/subagents.mjs s-a55986a9
import { createRequire } from 'module';
import path from 'path';
const require = createRequire('/Users/kangyi/projects/tantalum/console/package.json');
const { chromium } = require('@playwright/test');
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const BASE = 'http://127.0.0.1:8080';
const router = process.argv[2];
const browser = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true });
const page = await (await browser.newContext({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 2, locale: 'en-US' })).newPage();
await page.goto(BASE + '/login');
await page.locator('input').first().fill('kangyi');
await page.locator('input[type=password]').fill(process.env.TANTALUM_PASSWORD || '');
await page.locator('button[type=submit]').click();
await page.waitForTimeout(2000);
const { tasks } = await page.evaluate(r => fetch(`/api/sessions/${r}/tasks`).then(x => x.json()), router);
for (const t of tasks) {
  await page.goto(`${BASE}/s/${t.session}`);
  await page.waitForTimeout(2500);
  await page.evaluate(() => { for (const el of document.querySelectorAll('*')) if (el.scrollHeight > el.clientHeight + 50) el.scrollTop = 0; });
  await page.waitForTimeout(800);
  await page.screenshot({ path: path.join(ROOT, 'evidence', `sub-${t.id}-top.png`) });
  await page.evaluate(() => { for (const el of document.querySelectorAll('*')) if (el.scrollHeight > el.clientHeight + 50) el.scrollTop = el.scrollHeight; });
  await page.waitForTimeout(800);
  await page.screenshot({ path: path.join(ROOT, 'evidence', `sub-${t.id}-end.png`) });
  console.log(t.id, t.state);
}
await page.goto(`${BASE}/s/${router}`); await page.waitForTimeout(2500);
await page.getByText('Trajectory', { exact: true }).click().catch(() => {});
await page.waitForTimeout(2500);
await page.screenshot({ path: path.join(ROOT, 'evidence', `sub-router-trajectory.png`) });
await browser.close();
