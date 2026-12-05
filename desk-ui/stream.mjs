// The probe supplies raw with real SOH. A pipe or another '=' in a value is data.
export function wireFields(raw) {
  return raw.slice(0, -1).split('\x01').map(field => {
    const eq = field.indexOf('=');
    return eq < 0 ? ['', field] : [field.slice(0, eq), field.slice(eq + 1)];
  });
}

const names = {8:'BeginString', 9:'BodyLength', 10:'CheckSum', 11:'ClOrdID', 14:'CumQty',
  17:'ExecID', 31:'LastPx', 32:'LastQty', 34:'MsgSeqNum', 35:'MsgType', 37:'OrderID',
  38:'OrderQty', 39:'OrdStatus', 40:'OrdType', 44:'Price', 49:'SenderCompID', 52:'SendingTime',
  54:'Side', 55:'Symbol', 56:'TargetCompID', 58:'Text', 60:'TransactTime', 115:'OnBehalfOfCompID',
  150:'ExecType', 151:'LeavesQty'};
const summaryTags = new Set(['38','44','39','150','58']);
const clock = new Intl.DateTimeFormat(undefined, {hour:'2-digit', minute:'2-digit', second:'2-digit', fractionalSecondDigits:3});

export function messageView(body, content, empty) {
  const node = (tag, text) => {
    const el = document.createElement(tag);
    if (text != null) el.textContent = text;
    return el;
  };
  let selected = null;
  const rows = new Map();
  function makeRow(m) {
    const fields = wireFields(m.raw);
    const first = tag => fields.find(([t]) => t === tag)?.[1] ?? '—';
    const row = node('tr');
    const cell = text => { const td = node('td', text); row.append(td); return td; };
    const type = first('35'), cl = first('11');
    row.dataset.side = m.side;
    row.dataset.direction = m.direction;
    row.dataset.type = type;
    row.dataset.clOrdId = cl;
    cell(clock.format(m.at)); cell(m.direction); cell(m.side);
    const button = node('button', type);
    button.type = 'button'; button.setAttribute('aria-pressed', 'false');
    cell().append(button); cell(cl); cell(first('55'));
    cell(fields.filter(([tag]) => summaryTags.has(tag)).map(([t,v]) => `${t}=${v}`).join(' · ') || '—');
    row.addEventListener('click', () => {
      if (selected === m.id) return;
      const old = rows.get(selected);
      if (old) {
        old.classList.remove('selected'); old.querySelector('button').setAttribute('aria-pressed', 'false');
      }
      selected = m.id; row.classList.add('selected'); button.setAttribute('aria-pressed', 'true');
      const heading = node('p', `${clock.format(m.at)} · ${m.direction} · ${m.side} · 35=${type}`);
      heading.dataset.side = m.side;
      const raw = node('pre', m.raw.replaceAll('\x01', '|'));
      const table = node('table'); table.className = 'tags'; table.setAttribute('aria-label', 'Fields in wire order');
      for (const [tag, value] of fields) {
        const tr = table.insertRow();
        tr.insertCell().textContent = Object.hasOwn(names, tag) ? names[tag] : '';
        const field = tr.insertCell(); field.className = 'pair';
        field.append(node('span', tag ? `${tag}=` : ''), document.createTextNode(value));
      }
      content.replaceChildren(heading, raw, table);
    });
    return row;
  }
  return messages => {
    // Keep DOM nodes (and keyboard focus) for retained occurrences. Neither
    // polling nor a newer message changes what the person is inspecting.
    const ids = new Set(messages.map(m => m.id));
    for (const [id, row] of rows) {
      if (!ids.has(id)) { row.remove(); rows.delete(id); }
    }
    if (selected !== null && !ids.has(selected)) {
      selected = null; content.textContent = 'That message is no longer in the current probe window.';
    }
    messages.forEach((m, index) => {
      if (!rows.has(m.id)) rows.set(m.id, makeRow(m));
      const row = rows.get(m.id);
      if (body.children[index] !== row) body.insertBefore(row, body.children[index] ?? null);
    });
    empty.hidden = messages.length !== 0;
  };
}
