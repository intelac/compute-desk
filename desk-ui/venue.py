"""Single-owner simulated venue. Only a continuous market window can authorize sends."""
from orders import decimal, fields, number, resend, route
from probe import ProbeError, ToolFailure


class Venue:
    def __init__(self, request):
        self.request = request
        self.previous = None
        self.reconciling = False
        self.seen = set()
        self.working = {}
        self.notice = ''

    def interrupt(self, reason):
        # Never finish an old ack after reconnect or retry a send of uncertain outcome.
        self.previous = None
        self.working.clear()
        self.reconciling = False
        self.notice = reason

    def observe(self, rows):
        # Desk calls this only after a fresh logged-on status and market traffic.
        recovering = self.reconciling
        self.reconciling = False
        old = self.previous
        self.previous = rows
        start = 0
        if old:
            # Probe shows at most 40, newest last. Require a suffix/prefix overlap.
            for size in range(min(len(old), len(rows)), 0, -1):
                if old[-size:] == rows[:size]:
                    start = size
                    break
        gap = (old and not start) or (old == [] and len(rows) >= 40)
        if old is None or gap:
            if gap:
                self.notice = 'Market traffic gap: established a fresh baseline; skipped retained orders.'
            self.working.clear()
            for row in rows:
                f = fields(row)
                if f.get('11'):
                    self.seen.add(f['11'])
            return

        for row in rows[start:]:
            f = fields(row)
            cl = f.get('11')
            if not cl:
                continue
            if route(row, f, 'in', 'D', 'DESK', 'GPUX') and cl not in self.seen:
                self.seen.add(cl)
                if recovering or resend(f) or f.get('40') != '2':
                    continue
                try:
                    args = dict(clOrdId=cl, orderId='GPUX-' + cl, symbol=f['55'],
                                side={'1': 'buy', '2': 'sell'}[f['54']],
                                orderQty=number(f['38']), price=number(f['44']))
                    if args['orderQty'] <= 0:
                        raise ValueError('non-positive quantity')
                except (KeyError, ValueError):
                    self.notice = f'Skipped malformed market limit order {cl}.'
                    continue
                self.working[cl] = ('ack', args)
            elif route(row, f, 'out', '8', 'GPUX', 'DESK'):
                self.seen.add(cl)
                work = self.working.get(cl)
                if not work:
                    continue
                stage, args = work
                if (stage in ('ack sent', 'fill') and f.get('37') == args['orderId']
                        and f.get('55') == args['symbol'] and f.get('54') == ('1' if args['side'] == 'buy' else '2')
                        and decimal(f.get('38')) == decimal(args['orderQty'])
                        and f.get('150') == f.get('39') == '0' and decimal(f.get('14')) == 0
                        and decimal(f.get('151')) == decimal(args['orderQty'])):
                    if not resend(f):
                        self.working[cl] = ('fill', args)
                else:
                    # A fill, an unexpected report, or someone else's ack. Don't trade again.
                    del self.working[cl]

        for cl, (stage, args) in list(self.working.items()):
            qty = args['orderQty']
            if stage == 'ack':
                report = dict(execType='new', ordStatus='new', lastQty=0, cumQty=0, leavesQty=qty)
                self.working[cl] = ('ack sent', args)
            elif stage == 'fill':
                report = dict(execType='trade', ordStatus='filled', lastQty=qty, cumQty=qty, leavesQty=0)
                del self.working[cl]
            else:
                continue
            try:
                self.request('harness_send_execution', {**args, **report})
            except ToolFailure as e:
                # Includes 'not logged on' reported by HarnessRig.on *during* dispatch.
                self.interrupt(f'{stage} send for {cl} unconfirmed (no retry); rebaselining: {e}')
                return
            except ProbeError as e:
                # A lost RPC reply is not proof of non-delivery or of logoff. Drop
                # the batch, retaining only the ability to confirm this ACK on a
                # fresh, overlapping market poll. A fill can never be retried.
                self.working.clear()
                if stage == 'ack':
                    self.working[cl] = ('ack sent', args)
                self.reconciling = True
                self.notice = f'{stage} send for {cl} unconfirmed (no retry); checking continuity: {e}'
                return
