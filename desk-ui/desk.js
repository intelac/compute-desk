import { messageView } from './stream.mjs';
const $ = selector => document.querySelector(selector);
const element = (tag, text) => {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  return node;
};
const showMessages = messageView($('#messages'), $('#wire-content'), $('#wire-empty'));
let ready = false, sending = false, catalogKey = '', ordersKey = '';
function sessions(sides) {
  const state = v => v === true ? 'logged on' : v === false ? 'logged off' : 'unknown';
  $('#sessions').textContent = `FUNDX · ${state(sides.client)}   /   GPUX · ${state(sides.market)}`;
  $('#sessions').dataset.both = String(sides.client === true && sides.market === true);
}
function catalog(symbols) {
  if (symbols.join() === catalogKey) return;
  catalogKey = symbols.join();
  $('#catalog-title').textContent = `Listed contracts (${symbols.length}) · current + four quarters`;
  $('#contracts').replaceChildren(...symbols.map(s => element('option', s)));
  $('#catalog').replaceChildren(...symbols.map(s => element('li', s)));
}
function blotter(orders) {
  const key = JSON.stringify(orders);
  if (ordersKey === key) return;
  ordersKey = key;
  $('#orders').replaceChildren(...orders.map(o => {
    const row = element('tr');
    row.dataset.clOrdId = o.clOrdId;
    const cell = (field, value) => {
      const td = element('td', value); td.className = field; row.append(td); return td;
    };
    const stamp = cell('time', new Date(o.at).toLocaleTimeString());
    stamp.append(element('small', o.clOrdId));
    cell('symbol', o.symbol); cell('quantity', o.quantity ?? '—');
    cell('price', o.price ?? '—');
    cell('notional', o.notional == null ? '—' : Number(o.notional).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
    const outcome = cell('outcome');
    const status = element('strong', o.status); status.className = 'status';
    status.dataset.state = o.status;
    const reason = element('div', o.reason); reason.className = 'reason';
    outcome.append(status, reason);
    return row;
  }));
  $('#empty').hidden = orders.length !== 0;
}
async function refresh() {
  try {
    const response = await fetch('/api/state', {signal: AbortSignal.timeout(4500)});
    if (!response.ok) throw new Error('State unavailable');
    const s = await response.json();
    ready = s.ready;
    sessions(s.sides); catalog(s.contracts); blotter(s.orders); showMessages(s.messages);
    $('#warning').textContent = s.warning;
  } catch {
    ready = false; sessions({}); $('#warning').textContent = 'Connection lost · blotter not current';
  }
  $('#submit').disabled = !ready || sending;
  setTimeout(refresh, 500);
}
$('#ticket').addEventListener('submit', async event => {
  event.preventDefault();
  if (!ready || sending) return;
  sending = true; $('#submit').disabled = true;
  const receipt = $('#receipt'); delete receipt.dataset.clOrdId;
  receipt.textContent = 'Sending from FUNDX to the desk…';
  try {
    const response = await fetch('/api/orders', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(Object.fromEntries(new FormData(event.target)))});
    const r = await response.json();
    if (!response.ok) throw new Error([r.clOrdId, r.error].filter(Boolean).join(' · '));
    receipt.textContent = `Sent ${r.clOrdId} · watch for the fund report below.`;
    receipt.dataset.clOrdId = r.clOrdId;
  } catch (e) {
    receipt.textContent = `Ticket error: ${e.message}. No automatic retry.`;
  } finally {
    sending = false; $('#submit').disabled = !ready;
  }
});
refresh();
