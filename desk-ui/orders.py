"""Ticket, catalog and fund-side blotter. Nothing here can execute at the venue."""
import math
import re
from collections import defaultdict
from decimal import Decimal, InvalidOperation


MODELS = ('H100', 'H200', 'B200', 'B300', 'MI300X')
REGIONS = ('TYO', 'SJC', 'IAD', 'FRA', 'SIN', 'OSA')


def contracts(today):
    current = today.year * 4 + (today.month - 1) // 3
    symbols = []
    for index in range(current, current + 5):
        year, q = divmod(index, 4)
        quarter = f'{year}Q{q + 1}'
        symbols.extend(f'GPU-{model}-{region}-{quarter}' for model in MODELS for region in REGIONS
                       if model != 'MI300X' or quarter <= '2027Q2')
    return symbols


def decimal(value):
    try:
        n = Decimal(str(value))
        # Don't expand hostile exponents for display. All probe numbers are doubles.
        return n if n.is_finite() and abs(n.as_tuple().exponent) < 400 and len(n.as_tuple().digits) < 40 else None
    except InvalidOperation:
        return None


def number(value):
    if not isinstance(value, (int, float, str)) or not re.fullmatch(r'-?(?:\d+\.?\d*|\.\d+)(?:[Ee][+-]?\d+)?', str(value), re.ASCII):
        raise ValueError('Expected a finite decimal number.')
    n = decimal(value)
    if n is None or not math.isfinite(float(n)) or Decimal(str(float(n))) != n:
        raise ValueError('Number cannot be represented by fixprobe.')
    return float(n)


def ticket(body):
    if not isinstance(body, dict) or set(body) != {'symbol', 'side', 'quantity', 'price'}:
        raise ValueError('Provide contract, side, quantity and limit price only.')
    symbol = body['symbol']
    if not isinstance(symbol, str) or not symbol.strip() or len(symbol) > 160 or not all(' ' <= c <= '~' for c in symbol):
        raise ValueError('Contract must be 1–160 printable ASCII characters.')
    if body['side'] not in ('buy', 'sell'):
        raise ValueError('Side must be buy or sell.')
    qty = number(body['quantity'])
    if qty <= 0:
        raise ValueError('Quantity must be positive.')
    # No membership, quarter, lot-size or price-band checks: those belong to the desk.
    return dict(symbol=symbol, side=body['side'], quantity=qty, price=number(body['price']), onBehalfOf='FUNDX')


def fields(row):
    # CounterpartyHarness records Message.toString(). Only SOH separates fields;
    # a literal pipe (even '|11=...') is data. Never decode the MCP display text.
    raw = row['raw']
    if not raw.endswith('\x01'):
        return {}
    result = {}
    for part in raw[:-1].split('\x01'):
        tag, sep, value = part.partition('=')
        if not sep or not tag.isascii() or not tag.isdigit() or tag in result:
            return {}  # not an unambiguous flat FIX message
        result[tag] = value
    return result


def resend(f):
    return f.get('43') == 'Y' or f.get('97') == 'Y'


def route(row, f, direction, msg, sender, target):
    return (row['direction'], f.get('35'), f.get('49'), f.get('56')) == (direction, msg, sender, target)


class Blotter:
    def __init__(self):
        self.window = set()
        self.orders = []
        self.by_id = defaultdict(list)

    def observe(self, rows):
        # The probe returns a rolling, chronological window. A capture includes
        # the millisecond timestamp and the original FIX header/sequence, not just 11.
        window = set()
        for row in rows:
            capture = (row['at'], row['direction'], row['raw'])
            if capture in window:
                continue
            window.add(capture)
            if capture in self.window:
                continue
            f = fields(row)
            cl = f.get('11')
            if not cl or resend(f):
                continue
            if route(row, f, 'out', 'D', 'FUNDX', 'DESK') and f.get('115') == 'FUNDX':
                qty, px = decimal(f.get('38')), decimal(f.get('44'))
                order = dict(clOrdId=cl, at=row['at'], symbol=f.get('55', ''), side=f.get('54'),
                             quantity=f.get('38'), price=f.get('44'), status='PENDING', reason='',
                             notional=str(qty * px) if None not in (qty, px) else None,
                             venueId=None)
                self.orders.append(order)
                self.by_id[cl].append(order)
            elif route(row, f, 'in', '8', 'DESK', 'FUNDX'):
                self.report(self.by_id.get(cl, ()), f)
        self.window = window

    @staticmethod
    def report(instances, f):
        # Never choose by recency or 'only one still pending': a delayed report
        # can name an older, even terminal, instance. Use the echoed order terms
        # and any real OrderID learned on an unambiguous fund acknowledgement.
        venue_id = f.get('37') if f.get('37') != 'NONE' else None
        kind = f.get('150'), f.get('39')
        if venue_id:
            bound = [o for o in instances if o['venueId'] == venue_id]
            instances = bound or [o for o in instances if o['venueId'] is None]
        matches = [o for o in instances
                   if ('55' not in f or f['55'] == o['symbol'])
                   and ('54' not in f or f['54'] == o['side'])
                   and ('38' not in f or decimal(f['38']) == decimal(o['quantity']))
                   and ('44' not in f or decimal(f['44']) == decimal(o['price']))
                   and (kind != ('F', '2') or decimal(f.get('14')) == decimal(o['quantity']))]
        if len(matches) != 1 or matches[0]['status'] != 'PENDING':
            return
        order = matches[0]
        if venue_id:
            order['venueId'] = venue_id
        if kind == ('8', '8') and '58' in f:
            order.update(status='REJECTED', reason=f['58'])
        elif kind == ('F', '2') and decimal(f.get('151')) == 0 and decimal(f.get('14')) is not None:
            order.update(status='FILLED')

    def newest(self):
        return sorted((r.copy() for r in reversed(self.orders)), key=lambda r: r['at'], reverse=True)
