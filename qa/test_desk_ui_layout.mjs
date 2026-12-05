// Offline only: route every page request to a fixture or a worktree asset.
import assert from 'node:assert/strict';
import test from 'node:test';
import {createRequire} from 'node:module';
import {homedir} from 'node:os';
import {join} from 'node:path';
import {assertInspectorLayout} from './desk_ui_layout.mjs';

const {chromium} = createRequire(import.meta.url)(join(homedir(), 'projects/tantalum/console/node_modules/@playwright/test'));
const assets = {'/':'index.html', '/desk.js':'desk.js', '/stream.mjs':'stream.mjs', '/desk.css':'desk.css'};

test('fixture: desk-side and tag-name layout under long values at demo width', async () => {
  const browser = await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless:true});
  try {
    const page = await browser.newPage({viewport:{width:1440, height:1000}, serviceWorkers:'block'});
    const data = '<img>\x0135=FAKE|=\n';
    const raw = `8=FIX.4.4\x0135=D\x0111=${'x'.repeat(120)}\x0158=${'y'.repeat(500)}\x01354=${data.length}\x01355=${data}\x01`;
    const messages = ['client','market'].map(side => ({id:side, at:0, direction:'IN', side, raw}));
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== 'http://desk.invalid' || route.request().method() !== 'GET') return route.abort();
      if (url.pathname === '/api/state') return route.fulfill({json:{messages, ready:false, sides:{}, contracts:[], orders:[], warning:''}});
      if (!Object.hasOwn(assets, url.pathname)) return route.abort();
      return route.fulfill({path:new URL(`../desk-ui/${assets[url.pathname]}`, import.meta.url).pathname});
    });
    await page.goto('http://desk.invalid/');
    await page.locator('#messages button').first().click();
    await assertInspectorLayout(page);
    const detail = page.locator('#wire-content');
    assert.equal(await detail.locator('.pair').last().textContent(), String.raw`355=<img>\x0135=FAKE\|=\x0a`);
    assert.equal(await detail.locator('img').count(), 0);
    assert.equal(await detail.locator('pre').textContent(), `${(await detail.locator('.pair').allTextContents()).join('|')}|`);
    assert.ok(await detail.evaluate(el => el.scrollWidth <= el.clientWidth), 'long value must wrap inside the detail pane');
    // Same raw, fresh occurrence ID: never move the highlight by content.
    messages[0].id = 'replacement';
    await detail.getByText(/Selection cleared/).waitFor();
    assert.equal(await page.locator('#messages [aria-pressed="true"]').count(), 0);
  } finally {
    await browser.close();
  }
});
