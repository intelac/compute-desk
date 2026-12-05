"""Offline fixtures following HarnessTools, HarnessMessages and CounterpartyHarness.

No HTTP server, sockets, probe, browser or shared runtime required.
"""
import datetime
import io
import json
import time
import unittest
from http.client import parse_headers
from types import SimpleNamespace
from unittest.mock import Mock, patch

import probe
from orders import Blotter, contracts, ticket
from server import AUTHORITY, ORIGIN, Desk, Handler
from venue import Venue


SYMBOL = 'GPU-B300-OSA-2027Q1'
ORDER = dict(symbol=SYMBOL, quantity='800', price='3.40', side='buy')


def wire(direction, sender, target, msg, cl, at=1, **tags):
    # CounterpartyHarness.Traffic(direction, msgType, Message.toString(), millis).
    at += 1796428800000  # scenario milliseconds relative to 2026-12-05 UTC
    stamp = datetime.datetime.fromtimestamp(at / 1000, datetime.timezone.utc).strftime('%Y%m%d-%H:%M:%S.%f')[:-3]
    header = {'35': msg, '34': str(at % 10000 + 1), '49': sender, '52': stamp, '56': target}
    for tag in ('43', '97', '115'):
        if tag in tags:
            header[tag] = tags.pop(tag)
    fields = {'11': cl, '55': SYMBOL, **tags}
    if msg == 'D':
        fields.update({'21': '1', '60': stamp})
    body = ''.join(f'{k}={v}\x01' for k, v in header.items())
    body += ''.join(f'{k}={fields[k]}\x01' for k in sorted(fields, key=int))
    raw = f'8=FIX.4.4\x019={len(body.encode())}\x01{body}'
    return dict(at=at, direction=direction, msgType=msg, raw=f'{raw}10={sum(raw.encode()) % 256:03d}\x01')


def forward(cl='O00001', **tags):
    return wire('in', 'DESK', 'GPUX', 'D', cl, **{'40': '2', '38': '800.0', '44': '3.40', '54': '2', **tags})


def fund(cl, at=1, **tags):
    return wire('out', 'FUNDX', 'DESK', 'D', cl, at, **{'115': 'FUNDX', '21': '1', '54': '1',
                                                          '40': '2', '38': '800.0', '44': '3.40', **tags})


def ack(cl='O00001', **tags):
    return wire('out', 'GPUX', 'DESK', '8', cl, **{'37': 'GPUX-' + cl, '17': 'HARNESS-1', '6': '3.4',
                '38': '800.0', '54': '2', '150': '0', '39': '0', '14': '0', '151': '800', **tags})


class SimulatedVenueTests(unittest.TestCase):
    def setUp(self):
        self.send = Mock()
        self.v = Venue(self.send)

    def test_overlap_ack_then_fill_at_limit_once_on_market_id(self):
        old, d, a = forward('old'), forward(), ack()
        self.v.observe([old])
        self.send.assert_not_called()
        self.v.observe([old, d]); self.v.observe([d]); self.v.observe([d])
        common = dict(clOrdId='O00001', orderId='GPUX-O00001', side='sell', symbol=SYMBOL, orderQty=800.0, price=3.4)
        self.send.assert_called_once_with('harness_send_execution', dict(common, execType='new', ordStatus='new',
                                                                        lastQty=0, cumQty=0, leavesQty=800.0))
        self.v.observe([d, a]); self.v.observe([a]); self.v.observe([a, d]); self.v.observe([a, d, a])
        self.assertEqual(self.send.call_count, 2)
        self.send.assert_called_with('harness_send_execution', dict(common, execType='trade', ordStatus='filled',
                                                                   lastQty=800.0, cumQty=800.0, leavesQty=0))

    def test_no_ack_based_on_click_client_resend_wrong_route_or_non_limit(self):
        self.v.observe([])
        self.v.observe([fund('f'), dict(forward('wrong'), direction='out'),
                        forward('dup', **{'43': 'Y'}), forward('resend', **{'97': 'Y'}),
                        forward('market', **{'40': '1'}), forward('nan', **{'38': 'NaN'}),
                        wire('in', 'OTHER', 'GPUX', 'D', 'wrong-src'), ack('orphan')])
        self.send.assert_not_called()

    def test_resend_only_ack_never_authorizes_fill(self):
        self.v.observe([]); self.v.observe([forward()])
        rows = [forward(), ack(**{'43': 'Y'}), ack(**{'97': 'Y'})]
        self.v.observe(rows); self.v.observe(rows)
        self.assertEqual(self.send.call_count, 1)
        self.v.observe([*rows, ack()])
        self.assertEqual(self.send.call_args.args[1]['execType'], 'trade')

    def test_reconcile_uncertain_ack_never_retry_either_stage(self):
        self.send.side_effect = probe.ProbeError('timeout')
        self.v.observe([]); self.v.observe([forward()]); self.v.observe([forward()])
        self.assertEqual(self.send.call_count, 1)
        self.v.observe([forward(), ack()]); self.v.observe([forward(), ack(), forward()])
        self.assertEqual(self.send.call_count, 2)
        self.assertIn('unconfirmed', self.v.notice)

    def test_lost_window_discards_pending_ack_and_backlog(self):
        self.v.observe([]); self.v.observe([forward()]); self.v.observe([ack(), forward('old')])
        self.assertIn('gap', self.v.notice)
        self.v.observe([ack(), forward('old'), forward('next')])
        self.assertEqual([c.args[1]['clOrdId'] for c in self.send.call_args_list], ['O00001', 'next'])

    def test_saturated_first_nonempty_window_and_restart_are_baselines(self):
        backlog = [forward(str(i)) for i in range(40)]
        self.v.observe([]); self.v.observe(backlog); self.v.observe(backlog)
        self.v.interrupt('restart'); self.v.observe([*backlog[1:], forward('during-restart')])
        self.send.assert_not_called()

    def test_skip_already_answered_forward(self):
        self.v.observe([]); self.v.observe([forward(), ack()])
        self.send.assert_not_called()


class ScreenTests(unittest.TestCase):
    def test_catalog_rollover_and_inclusive_cutoff(self):
        symbols = contracts(datetime.date(2026, 12, 31))
        self.assertEqual(len(set(symbols)), 5 * 5 * 6 - 2 * 6)
        self.assertIn('GPU-H100-TYO-2026Q4', symbols)
        self.assertNotIn('GPU-H100-TYO-2026Q3', symbols)
        self.assertIn('GPU-MI300X-OSA-2027Q2', symbols)
        self.assertNotIn('GPU-MI300X-OSA-2027Q3', symbols)
        self.assertIn('GPU-B300-OSA-2027Q4', symbols)

    def test_envelope_reason_and_correlation_under_identical_tickets(self):
        b = Blotter()
        reason = 'refused <unsafe> | price=250.00'
        report = lambda cl, **f: wire('in', 'DESK', 'FUNDX', '8', cl, **f)
        rows = [fund('f1'), fund('f2', 2), forward('market'), ack('market'),
                report('market', **{'39': '8', '150': '8'}), report('f1', **{'39': '8', '150': '0'}),
                report('f1', **{'39': '2', '150': 'F', '14': '80', '151': '0'}),
                report('f2', **{'39': '8', '150': '8', '58': reason})]
        b.observe(rows); b.observe(rows)
        self.assertEqual([(r['clOrdId'], r['status']) for r in b.newest()], [('f2', 'REJECTED'), ('f1', 'PENDING')])
        self.assertEqual(b.newest()[0]['reason'], reason)
        b.observe([report('f1', **{'39': '2', '150': 'F', '14': '800', '151': '0'})])
        self.assertEqual(b.newest()[1]['status'], 'FILLED')
        self.assertEqual(float(b.newest()[1]['notional']), 2720)

    def test_reused_fund_id_retained_polls_and_late_reports(self):
        b = Blotter()
        day = 86400000
        d1, d2 = fund('daily', day), fund('daily', 2 * day, **{'38': '808.0'})
        reject = lambda at, **f: wire('in', 'DESK', 'FUNDX', '8', 'daily', at, **{
            '37': 'NONE', '39': '8', '150': '8', '54': '1', '58': 'exact refusal', **f})
        old = reject(day + 1, **{'38': '800'})
        b.observe([d1, old]); b.observe([d1, old, d2]); b.observe([old, d2])
        ambiguous = reject(2 * day + 1)  # no 38; both instances match, one is terminal
        b.observe([d2, ambiguous]); b.observe([d2, ambiguous])
        self.assertEqual([(r['at'], r['status']) for r in b.newest()],
                         [(d2['at'], 'PENDING'), (d1['at'], 'REJECTED')])
        replay = fund('daily', 2 * day + 2, **{'43': 'Y'})
        b.observe([ambiguous, replay, reject(2 * day + 3, **{'38': '808'})])
        self.assertEqual([r['status'] for r in b.newest()], ['REJECTED', 'REJECTED'])

    def test_same_terms_reused_id_distinguished_by_observed_venue_id(self):
        b = Blotter()
        d1, d2 = fund('repeat'), fund('repeat', 86400001)
        def report(venue, **tags):
            return wire('in', 'DESK', 'FUNDX', '8', 'repeat', **{'37': venue, '38': '800', **tags})
        a = report('venue-1', **{'39': '0', '150': '0'})
        fill = {'39': '2', '150': 'F', '14': '800', '151': '0'}
        b.observe([d1, a, d2, report('venue-1', **fill)])
        self.assertEqual([r['status'] for r in b.newest()], ['PENDING', 'FILLED'])
        b.observe([d2, report('venue-1', **fill), report('venue-2', **fill)])
        self.assertEqual([r['status'] for r in b.newest()], ['FILLED', 'FILLED'])

        # Without that earlier fund ACK, even a full terminal report matches both.
        unknown = Blotter()
        rows = [d1, d2, report('venue-1', **fill)]
        unknown.observe(rows); unknown.observe(rows)
        self.assertEqual([r['status'] for r in unknown.newest()], ['PENDING', 'PENDING'])

    def test_ticket_validates_transport_not_contract_rules(self):
        for overrides in [dict(symbol='GPU-Z9-TYO'), dict(quantity=1001), dict(price='250.00'),
                          dict(quantity='1000.5'), dict(price='0.00'), dict(symbol='BP', side='sell')]:
            args = ticket({**ORDER, **overrides})
            self.assertEqual(args['onBehalfOf'], 'FUNDX')
        for overrides in [dict(endpoint='other'), dict(onBehalfOf='other'), dict(side='short'),
                          dict(symbol='GPU-\x01115=other'), dict(symbol=''), dict(quantity=True),
                          dict(quantity=-1), dict(price='Infinity'), dict(price='1e99999999'), dict(price=None)]:
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                ticket({**ORDER, **overrides})


class FixtureProbe:
    def __init__(self):
        self.rows = {'client': [], 'market': []}
        self.sides = {'client': True, 'market': True}
        self.sends = []

    @staticmethod
    def result(text, **data):
        result = {'isError': False, 'content': [{'type': 'text', 'text': text}]}
        if data:
            result['structuredContent'] = data
        return result

    def __call__(self, name, args):
        if name == 'harness_status':
            sides = [dict(endpoint=k, started=True, loggedOn=v, messages=len(self.rows[k]))
                     for k, v in self.sides.items()]
            return self.result('\n'.join(f"{k}: {'logged on' if v else 'connecting'}  {len(self.rows[k])} messages"
                                         for k, v in self.sides.items()), sides=sides)
        if name == 'harness_traffic':
            side = args['side']
            if not self.rows[side]:
                return self.result(f'nothing on the {side} side yet')
            rows = self.rows[side][-40:]
            names = {'D': 'new order single', '8': 'execution report'}
            display = '\n'.join(f"{r['direction']} {names[r['msgType']]}  {r['raw']}" for r in rows)
            return self.result(display.replace('\x01', '|'), side=side, messages=rows)
        self.sends.append((name, args))
        return self.result('sent ' + args.get('execType', 'order') + ' ' + args['clOrdId'])


class TransportTests(unittest.TestCase):
    @patch('probe.http.client.HTTPConnection')
    def test_rpc_uses_only_loopback_and_checks_the_tool_outcome(self, connect):
        conn = connect.return_value
        for payload, ok in [({'result': {'isError': False, 'content': [{'text': 'sent'}]}}, True),
                            ({'result': {'isError': True, 'content': [{'text': 'not connected'}]}}, False),
                            ({'error': {'message': 'bad tool'}}, False), ({'result': {}}, False)]:
            response = io.BytesIO(json.dumps(payload).encode())
            response.status = 200
            conn.getresponse.return_value = response
            if ok:
                self.assertEqual(probe.call('harness_status', {}), payload['result'])
            else:
                expected = probe.ToolFailure if payload.get('result', {}).get('isError') else probe.ProbeError
                with self.assertRaises(expected):
                    probe.call('harness_status', {})
        connect.assert_called_with('127.0.0.1', 18199, timeout=3)
        self.assertEqual(conn.request.call_count, 4)
        method, path, data, headers = conn.request.call_args.args
        self.assertEqual((method, path), ('POST', '/mcp'))
        self.assertEqual(json.loads(data)['params'], {'name': 'harness_status', 'arguments': {}})


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.fake = FixtureProbe()
        self.desk = Desk(self.fake)
        self.desk.poll()

    def test_display_only_traffic_is_not_wire_evidence(self):
        # After SOH -> pipe rendering, 'BP|55=GBP' is indistinguishable from two tags.
        symbol = 'BP|55=GBP'
        self.assertEqual(ticket({**ORDER, 'symbol': symbol})['symbol'], symbol)
        order = forward(**{'55': symbol})
        display_only = lambda r: dict(r, raw=r['raw'].replace('\x01', '|'))
        self.fake.rows['market'] = [display_only(order)]
        self.fake.rows['client'] = [fund('f'), display_only(wire('in', 'DESK', 'FUNDX', '8', 'f', **{
            '39': '8', '150': '8', '58': 'reason|58=not a separate tag'}))]
        self.desk.poll()
        self.assertEqual(self.fake.sends, [])
        self.assertFalse(self.desk.state()['ready'])
        self.assertIn('invalid market traffic', self.desk.state()['warning'])
        self.assertEqual(self.desk.state()['orders'], [])
        # The real tool uses pipe only in content[].text, not messages[].raw.
        self.fake.rows['market'] = []
        self.fake.rows['client'] = [fund('f')]
        self.desk.poll()
        self.fake.rows['market'] = [order]
        self.desk.poll()
        self.assertEqual(self.fake.sends[0][1]['symbol'], symbol)
        self.assertEqual(self.desk.state()['orders'][0]['status'], 'PENDING')

    def test_five_issue_cases_from_structured_traffic(self):
        cases = [('H100-TYO', '800.0', '2.15', ''), ('B300-OSA', '800.0', '3.4', ''),
                 ('Z9-TYO', '800.0', '2.15', 'unknown GPU model Z9 (contract GPU-Z9-TYO-2027Q1; '
                  'supported models: H100, H200, B200, B300, MI300X)'),
                 ('H200-SJC', '1001.0', '3.1', 'quantity 1001 is not a whole 8-GPU node-hour lot '
                  '(quantity must be a multiple of 8 GPU-hours)'),
                 ('B200-IAD', '800.0', '250.0', 'price 250.00 USD per GPU-hour is outside '
                  'the allowed band 0.10-20.00 USD per GPU-hour')]
        client, market = self.fake.rows['client'], self.fake.rows['market']
        for i, (stem, qty, price, reason) in enumerate(cases):
            symbol = f'GPU-{stem}-2027Q1'
            terms = {'55': symbol, '38': qty, '54': '1'}
            code, receipt = self.post(body=dict(symbol=symbol, quantity=qty, price=price, side='buy'))
            self.assertEqual(code, 202)
            cl, venue = receipt['clOrdId'], f'O{i:05d}'
            client.append(fund(cl, i + 1, **terms, **{'44': price}))
            def report(cid, direction, sender, target, **tags):
                return wire(direction, sender, target, '8', cid, i + 1, **terms, **tags)
            if reason:
                client.append(report(cl, 'in', 'DESK', 'FUNDX', **{'37': 'NONE', '17': f'REJ-{i}', '6': '0',
                                     '103': '99', '150': '8', '39': '8', '151': '0', '14': '0', '58': reason}))
            else:
                market.append(forward(venue, **terms, **{'44': price}))
                self.desk.poll()
                self.assertEqual(self.fake.sends[-1][1]['execType'], 'new')
                tags = {'37': 'GPUX-' + venue, '6': price, '17': f'HARNESS-{2*i+1}',
                        '150': '0', '39': '0', '14': '0', '151': qty}
                market.append(report(venue, 'out', 'GPUX', 'DESK', **tags))
                client.append(report(cl, 'in', 'DESK', 'FUNDX', **tags))
                self.desk.poll()
                self.assertEqual(self.fake.sends[-1][1]['execType'], 'trade')
                self.assertEqual(self.desk.state()['orders'][0]['status'], 'PENDING')
                tags.update({'17': f'HARNESS-{2*i+2}', '150': 'F', '39': '2', '14': qty, '151': '0',
                             '32': qty, '31': price})
                market.append(report(venue, 'out', 'GPUX', 'DESK', **tags))
                client.append(report(cl, 'in', 'DESK', 'FUNDX', **tags))
            self.desk.poll(); self.desk.poll()
            row = self.desk.state()['orders'][0]
            self.assertEqual((row['clOrdId'], row['symbol'], row['quantity'], row['price'], row['status'], row['reason']),
                             (cl, symbol, qty, price, 'REJECTED' if reason else 'FILLED', reason))
        self.assertEqual(len(self.desk.state()['orders']), 5)
        self.assertEqual(len(self.fake.sends), 5 + 2 * 2)

    def test_sides_missing_off_stale_and_probe_error(self):
        self.assertTrue(self.desk.state()['ready'])
        self.fake.sides = {'market': False}
        self.desk.poll()
        self.assertEqual(self.desk.state()['sides'], dict(client=None, market=False))
        self.desk.checked = time.monotonic() - 6
        self.assertIsNone(self.desk.state()['sides']['market'])
        self.desk.request = Mock(side_effect=probe.ProbeError('offline'))
        self.desk.poll()
        self.assertFalse(self.desk.state()['ready'])
        self.assertIn('offline', self.desk.state()['warning'])

    def test_logoff_reported_during_ack_abandons_batch_even_after_fast_reconnect(self):
        market = self.fake.rows['market']
        market.extend([forward('first'), forward('second')])
        send = Mock(side_effect=probe.ToolFailure('the market endpoint is not logged on yet; check harness_status'))
        self.desk.venue.request = send
        self.desk.poll()
        self.assertFalse(self.desk.state()['ready'])
        self.assertEqual(send.call_count, 1)
        self.assertEqual(send.call_args.args[1]['clOrdId'], 'first')
        # No polled status ever showed logoff. Overlap alone cannot revive old work.
        send.side_effect = None
        market.extend([ack('first'), forward('backlog')])
        self.desk.poll(); self.desk.poll()
        self.assertTrue(self.desk.state()['ready'])
        self.assertEqual(send.call_count, 1)
        market.append(forward('fresh'))
        self.desk.poll()
        self.assertEqual(send.call_count, 2)
        self.assertEqual(send.call_args.args[1]['clOrdId'], 'fresh')

    def test_rpc_loss_during_fill_stops_second_fill_and_never_retries(self):
        market = self.fake.rows['market']
        market.extend([forward('first'), forward('second')])
        self.desk.poll()
        self.assertEqual(len(self.fake.sends), 2)
        market.extend([ack('first'), ack('second')])
        send = Mock(side_effect=probe.ProbeError('lost HTTP reply'))
        self.desk.venue.request = send
        self.desk.poll()
        self.assertFalse(self.desk.state()['ready'])
        self.assertEqual(send.call_count, 1)
        self.assertEqual(send.call_args.args[1]['execType'], 'trade')
        market.append(forward('during-gap'))
        self.desk.poll(); self.desk.poll()
        self.assertTrue(self.desk.state()['ready'])
        self.assertEqual(send.call_count, 1)

    def test_rpc_loss_during_ack_reconciles_only_on_continuous_wire(self):
        market = self.fake.rows['market']
        market.extend([forward('first'), forward('second')])
        send = Mock(side_effect=probe.ProbeError('lost HTTP reply'))
        self.desk.venue.request = send
        self.desk.poll()
        self.assertEqual(send.call_count, 1)
        send.side_effect = None
        market.extend([ack('first', **{'43': 'Y'}), forward('backlog')])
        self.desk.poll()
        self.assertEqual(send.call_count, 1)
        market.append(ack('first'))
        self.desk.poll(); self.desk.poll()
        self.assertEqual([(c.args[1]['clOrdId'], c.args[1]['execType']) for c in send.call_args_list],
                         [('first', 'new'), ('first', 'trade')])

    def test_reconnect_baselines_even_if_traffic_window_overlaps(self):
        self.fake.rows['market'].append(forward())
        self.desk.poll()
        self.fake.sides['market'] = False
        self.desk.poll()
        self.fake.sides['market'] = True
        self.fake.rows['market'].extend([ack(), forward('backlog')])
        self.desk.poll()
        self.assertEqual(len(self.fake.sends), 1)

    def post(self, host=AUTHORITY, origin=ORIGIN, peer='127.0.0.1', mime='application/json', body=ORDER, extra=''):
        h = Handler.__new__(Handler)  # In-memory HTTP handler: no bind, no outgoing request.
        h.server = SimpleNamespace(desk=self.desk)
        h.client_address = (peer, 9999)
        h.path = '/api/orders'
        payload = json.dumps(body).encode()
        h.rfile = io.BytesIO(payload)
        headers = f'Host: {host}\r\nContent-Type: {mime}\r\nContent-Length: {len(payload)}\r\n{extra}'
        if origin is not None:
            headers += f'Origin: {origin}\r\n'
        h.headers = parse_headers(io.BytesIO((headers + '\r\n').encode()))
        h.reply = lambda code, obj: (code, obj)
        # Successful POST writes its reply without returning it.
        h.reply = Mock(side_effect=h.reply)
        h.do_POST()
        return h.reply.call_args.args

    def test_post_from_ui_sends_once_and_only_wire_traffic_adds_row(self):
        code, r = self.post()
        self.assertEqual(code, 202)
        self.assertEqual(self.fake.sends, [('harness_send_order', dict(ticket(ORDER), clOrdId=r['clOrdId']))])
        self.assertEqual(self.desk.state()['orders'], [])
        self.fake.rows['client'].append(fund(r['clOrdId']))
        self.desk.poll()
        self.assertEqual(self.desk.state()['orders'][0]['status'], 'PENDING')
        self.assertNotEqual(r['clOrdId'], self.post()[1]['clOrdId'])

    def test_post_boundary(self):
        for kwargs in [dict(host='evil.test:8282'), dict(origin=None), dict(origin='null'),
                       dict(origin='http://127.0.0.1:8181'), dict(peer='192.0.2.1'),
                       dict(extra='Host: evil\r\n'), dict(extra='Sec-Fetch-Site: cross-site\r\n')]:
            self.assertEqual(self.post(**kwargs)[0], 403)
        self.assertEqual(self.post(mime='text/plain')[0], 415)
        self.assertEqual(self.post(body={'tool': 'harness_send_execution'})[0], 400)
        self.assertEqual(self.post(body={**ORDER, 'price': '0' * 3000})[0], 400)
        self.assertEqual(self.fake.sends, [])

    def test_uncertain_submit_is_error_not_rejection_or_retry(self):
        self.desk.request = Mock(side_effect=probe.ProbeError('timeout'))
        code, r = self.post()
        self.assertEqual(code, 502)
        self.assertIn('unconfirmed', r['error'])
        self.desk.request.assert_called_once()
        self.assertEqual(self.desk.state()['orders'], [])


if __name__ == '__main__':
    unittest.main()
