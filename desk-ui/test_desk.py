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
    fields = {'35': msg, '49': sender, '56': target, '11': cl, '55': SYMBOL, **tags}
    return dict(at=at, direction=direction, msgType=msg,
                raw='\x01'.join(f'{k}={v}' for k, v in fields.items()) + '\x01')


def forward(cl='O00001', **tags):
    return wire('in', 'DESK', 'GPUX', 'D', cl, **{'40': '2', '38': '800.0', '44': '3.40', '54': '2', **tags})


def fund(cl, at=1, **tags):
    return wire('out', 'FUNDX', 'DESK', 'D', cl, at, **{'115': 'FUNDX', '38': '800.0', '44': '3.40', **tags})


def ack(cl='O00001'):
    return wire('out', 'GPUX', 'DESK', '8', cl, **{'37': 'GPUX-' + cl, '150': '0', '39': '0', '14': '0', '151': '800'})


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
        self.assertEqual(b.orders['f1']['status'], 'FILLED')
        self.assertEqual(float(b.orders['f1']['notional']), 2720)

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

    def __call__(self, name, args):
        if name == 'harness_status':
            return {'structuredContent': {'sides': [dict(endpoint=k, loggedOn=v, messages=len(self.rows[k]))
                                                    for k, v in self.sides.items()]}}
        if name == 'harness_traffic':
            side = args['side']
            if not self.rows[side]:
                return {'content': [{'type': 'text', 'text': f'nothing on the {side} side yet'}]}
            return {'structuredContent': {'side': side, 'messages': self.rows[side][-40:]}}
        self.sends.append((name, args))
        return {'content': [{'text': 'sent'}]}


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
                with self.assertRaises(probe.ProbeError):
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
