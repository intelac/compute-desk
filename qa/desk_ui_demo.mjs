// Live acceptance only. QA owns the shared process; every click sends a FIX order.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { setTimeout as pause } from 'node:timers/promises';

const require = createRequire(import.meta.url);
const { chromium } = require(join(homedir(), 'projects/tantalum/console/node_modules/@playwright/test'));
const now = new Date();
const index = now.getFullYear() * 4 + Math.floor(now.getMonth() / 3) + 1;
const quarter = `${Math.floor(index / 4)}Q${index % 4 + 1}`;
const cases = [
  ['GPU-H100-TYO', '800', '2.15', 'FILLED'],
  ['GPU-B300-OSA', '800', '3.40', 'FILLED'],
  ['GPU-Z9-TYO', '800', '2.15', 'REJECTED', 'Z9'],
  ['GPU-H200-SJC', '1001', '3.10', 'REJECTED', '8'],
  ['GPU-B200-IAD', '800', '250.00', 'REJECTED', '250'],
];

const browser = await chromium.launch({
  executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: false, slowMo: 140, args: ['--window-size=1440,1000'],
});
try {
  const page = await browser.newPage({ viewport: null });
  page.setDefaultTimeout(15000);
  await page.goto('http://127.0.0.1:8282');
  await page.locator('#sessions[data-both="true"]').waitFor();
  await pause(1000);
  const typed = async (name, value) => {
    const field = page.locator(`[name="${name}"]`);
    await field.click();
    await field.fill('');
    await field.pressSequentially(value, { delay: 85 });
    await pause(350);
  };
  for (const [stem, qty, px, expected, reason] of cases) {
    const symbol = `${stem}-${quarter}`;
    const before = await page.locator('#orders tr').evaluateAll(rows => rows.map(r => r.dataset.clOrdId));
    const prevReceipt = await page.locator('#receipt').getAttribute('data-cl-ord-id');
    await typed('symbol', symbol);
    await page.locator('[name="side"]').selectOption('buy');
    await typed('quantity', qty);
    await typed('price', px);
    await page.getByRole('button', { name: 'Send limit order' }).click();
    await page.waitForFunction(prev => {
      const id = document.querySelector('#receipt').dataset.clOrdId;
      return id && id !== prev;
    }, prevReceipt);
    const id = await page.locator('#receipt').getAttribute('data-cl-ord-id');
    assert.match(id, /^UI-[0-9a-f]{32}$/);
    assert.ok(!before.includes(id), `old receipt ${id}`);
    const row = page.locator(`#orders tr[data-cl-ord-id="${id}"]`);
    await row.locator(`.status[data-state="${expected}"]`).waitFor();
    assert.equal(await row.count(), 1);
    assert.equal(await row.locator('.symbol').innerText(), symbol);
    assert.equal(Number(await row.locator('.quantity').innerText()), Number(qty));
    assert.equal(Number(await row.locator('.price').innerText()), Number(px));
    assert.equal(await row.locator('.status').innerText(), expected);
    const text = await row.locator('.reason').innerText();
    if (reason) assert.ok(text.includes(reason), `missing ${reason} in ${text}`);
    console.log(`${id}  ${symbol} × ${qty} @ ${px}  ${expected} ${text}`);
    await row.scrollIntoViewIfNeeded();
    await pause(1500);
  }
  await page.getByRole('heading', {name: 'Fund blotter'}).evaluate(h => h.scrollIntoView());
  await pause(10000);
} finally {
  await browser.close(); // Assertion failures propagate to Node (nonzero exit).
}
