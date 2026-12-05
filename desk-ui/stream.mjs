// FIX44.xml LENGTH/DATA companions (9 and 383 are not DATA lengths).
const dataFor = {90:'91', 93:'89', 95:'96', 212:'213', 348:'349', 350:'351',
  352:'353', 354:'355', 356:'357', 358:'359', 360:'361', 362:'363', 364:'365',
  445:'446', 618:'619', 621:'622'};
const dataTags = new Set(Object.values(dataFor));
const SOH = '\x01';

export function wireFields(raw) {
  const fields = [];
  let pos = 0;
  const stop = warning => ({fields, warning, remainder:raw.slice(pos)});
  while (pos < raw.length) {
    const end = raw.indexOf(SOH, pos);
    if (end < 0) return stop('Missing field terminator.');
    const field = raw.slice(pos, end);
    const eq = field.indexOf('=');
    const tag = field.slice(0, eq);
    if (eq < 1 || !/^[1-9]\d*$/.test(tag)) return stop('Malformed tag=value.');
    if (dataTags.has(tag)) return stop(`DATA tag ${tag} has no preceding byte length.`);
    const value = field.slice(eq + 1);
    fields.push([tag, value]);
    pos = end + 1;
    if (!Object.hasOwn(dataFor, tag)) continue;

    const dataTag = dataFor[tag];
    if (!/^\d+$/.test(value) || !Number.isSafeInteger(Number(value))) return stop(`Invalid byte length in tag ${tag}.`);
    if (!raw.startsWith(`${dataTag}=`, pos)) return stop(`Expected DATA tag ${dataTag} after ${tag}.`);
    const start = pos + dataTag.length + 1;
    const boundary = start + Number(value);
    const payload = raw.slice(start, boundary);
    // The probe exposes Message.toString(), not the original bytes or their
    // decoding. ASCII is byte-transparent; don't re-encode Unicode as UTF-8
    // (or count UTF-16 code units) and guess where the next tag starts.
    if (/[^\x00-\x7f]/.test(payload)) return stop(`Wire byte encoding unavailable for DATA tag ${dataTag}.`);
    if (raw[boundary] !== SOH) return stop(`DATA tag ${dataTag} does not end at its declared byte length.`);
    fields.push([dataTag, payload]);
    pos = boundary + 1;
  }
  return {fields, warning:null, remainder:''};
}

// Only a verified between-field SOH becomes a bare pipe. Literal pipes and
// backslashes remain distinguishable from control-byte escapes.
export function displayValue(s) {
  return s.replace(/[\\|\x00-\x1f\x7f-\x9f]/g, c => c === '\\' || c === '|' ? '\\' + c :
    '\\x' + c.charCodeAt(0).toString(16).padStart(2, '0'));
}

const names = {8:'BeginString', 9:'BodyLength', 10:'CheckSum', 11:'ClOrdID', 14:'CumQty',
  17:'ExecID', 31:'LastPx', 32:'LastQty', 34:'MsgSeqNum', 35:'MsgType', 37:'OrderID',
  38:'OrderQty', 39:'OrdStatus', 40:'OrdType', 44:'Price', 49:'SenderCompID', 52:'SendingTime',
  54:'Side', 55:'Symbol', 56:'TargetCompID', 58:'Text', 60:'TransactTime', 115:'OnBehalfOfCompID',
  150:'ExecType', 151:'LeavesQty', 354:'EncodedTextLen', 355:'EncodedText'};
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
    const {fields, warning, remainder} = wireFields(m.raw);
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
      const raw = node('pre', fields.map(([t,v]) => `${t}=${displayValue(v)}|`).join('') + displayValue(remainder));
      const table = node('table'); table.className = 'tags'; table.setAttribute('aria-label', 'Fields in wire order');
      for (const [tag, value] of fields) {
        const tr = table.insertRow();
        tr.insertCell().textContent = Object.hasOwn(names, tag) ? names[tag] : '';
        const field = tr.insertCell(); field.className = 'pair';
        field.append(node('span', `${tag}=`), document.createTextNode(displayValue(value)));
      }
      content.replaceChildren(heading);
      if (warning) content.append(node('p', `Partial decode: ${warning} Remaining capture shown escaped, not split into fields.`));
      content.append(raw, table);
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
      selected = null; content.textContent = 'Selection cleared: this occurrence cannot be identified in the current probe window.';
    }
    messages.forEach((m, index) => {
      if (!rows.has(m.id)) rows.set(m.id, makeRow(m));
      const row = rows.get(m.id);
      if (body.children[index] !== row) body.insertBefore(row, body.children[index] ?? null);
    });
    empty.hidden = messages.length !== 0;
  };
}
