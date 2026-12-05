import assert from 'node:assert/strict';

// A tall row (wrapped reason or ClOrdID) can still have single-line labels.
// Measure the rendered text fragments, not the row height or the CSS declaration.
async function checkCell(locator, label, minWidth) {
  const {width, lines, fits} = await locator.evaluate(cell => {
    const box = cell.getBoundingClientRect();
    const text = document.createRange();
    text.selectNodeContents(cell);
    const fragments = [...text.getClientRects()];
    return {width: box.width, lines: fragments.length,
      fits: fragments.every(r => r.left >= box.left && r.right <= box.right)};
  });
  assert.ok(width >= minWidth && lines === 1 && fits,
    `${label}: cell ${width}px, ${lines} text lines, text fits: ${fits}`);
}

export async function assertInspectorLayout(page) {
  await checkCell(page.locator('.wire-grid th:nth-child(3)'), 'Desk side', 90);
  for (const side of ['market', 'client']) {
    await checkCell(page.locator(`#messages tr[data-side="${side}"] td:nth-child(3)`).first(), side, 90);
  }
  const begin = page.locator('.tags td:first-child').filter({hasText: /^BeginString$/});
  await checkCell(begin, 'BeginString', 150);
}
