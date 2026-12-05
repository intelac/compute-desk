"""Ticket, catalog and fund-side blotter. Nothing here can execute at the venue."""
import math
import re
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
    raw = row['raw']
    result = {}
    for part in raw.split('\x01' if '\x01' in raw else '|'):
        tag, sep, value = part.partition('=')
        if sep:
            result.setdefault(tag, value)
    return result


def route(row, f, direction, msg, sender, target):
    return (row['direction'], f.get('35'), f.get('49'), f.get('56')) == (direction, msg, sender, target)


class Blotter:
    def __init__(self):
        self.orders = {}

    def observe(self, rows):
        for row in rows:
            f = fields(row)
            cl = f.get('11')
            if not cl:
                continue
            if route(row, f, 'out', 'D', 'FUNDX', 'DESK') and f.get('115') == 'FUNDX' and cl not in self.orders:
                qty, px = decimal(f.get('38')), decimal(f.get('44'))
                self.orders[cl] = dict(clOrdId=cl, at=row['at'], symbol=f.get('55', ''),
                                       quantity=f.get('38'), price=f.get('44'), status='PENDING', reason='',
                                       notional=str(qty * px) if None not in (qty, px) else None)
            order = self.orders.get(cl)
            if not order or order['status'] != 'PENDING' or not route(row, f, 'in', '8', 'DESK', 'FUNDX'):
                continue
            if (f.get('150'), f.get('39')) == ('8', '8'):
                order.update(status='REJECTED', reason=f.get('58', ''))
            elif ((f.get('150'), f.get('39')) == ('F', '2') and decimal(f.get('151')) == 0
                  and decimal(f.get('14')) is not None and decimal(f.get('14')) == decimal(order['quantity'])):
                order.update(status='FILLED')

    def newest(self):
        return sorted((r.copy() for r in reversed(self.orders.values())), key=lambda r: r['at'], reverse=True)
