"""Offline stream acceptance against the same structured fixtures as the trading paths."""
import unittest

from server import Desk
from stream import MessageStream
from test_desk import FixtureProbe, ack, forward, fund, wire


class StreamTests(unittest.TestCase):
    def test_desk_directions_and_lossless_raw_from_both_probe_windows(self):
        fake = FixtureProbe()
        report = wire('in', 'DESK', 'FUNDX', '8', 'f', 4, **{'58': '<stop>|11=fake=a'})
        order = fund('f', 1)
        market = [forward(at=2), ack(at=3)]
        fake.rows.update(client=[order, report], market=market)
        desk = Desk(fake)
        desk.poll(); desk.poll()
        messages = desk.state()['messages']
        self.assertEqual([(r['direction'], r['side'], r['raw']) for r in messages], [
            ('OUT', 'client', report['raw']), ('IN', 'market', market[1]['raw']),
            ('OUT', 'market', market[0]['raw']), ('IN', 'client', order['raw'])])
        self.assertEqual(fake.sends, [])  # retained market order is a baseline, not a send

    def test_stable_occurrences_across_polls_repeats_resends_and_rolloff(self):
        stream = MessageStream()
        old = [fund(str(i), i) for i in range(39)]
        repeat = fund('f', 40, **{'43':'Y'})
        def poll(window, read_start=None):
            stream.observe({'client': window}, {}, read_start or window[-1]['at'] + 1)
            return [r['id'] for r in stream.newest()]
        original = poll(old + [repeat], repeat['at'])
        twins = poll(old[1:] + [repeat, repeat])
        self.assertEqual(len(set(twins)), 40)
        self.assertEqual(twins[1:], original[:-1])
        self.assertEqual(twins, poll(old[1:] + [repeat, repeat]))
        new = [fund('new', i + 50) for i in range(39)]
        self.assertEqual(poll([repeat] + new)[-1], twins[0])  # later of the two remains
        self.assertNotIn(twins[0], poll(new + [fund('newer', 90)]))

    def test_full_window_ambiguous_twins_at_rollover_get_fresh_ids(self):
        stream = MessageStream()
        twin = fund('same', 40)
        old = [fund(str(i), i) for i in range(38)] + [twin, twin]  # A, B
        new = [twin, twin] + [fund(str(i), i) for i in range(41, 79)]  # B, C
        def ids(window, read_start):
            # Status can lag traffic; a count delta is not a traffic cursor.
            stream.observe({'client': window}, {'client': 80}, read_start)
            return {r['id'] for r in stream.newest()}
        before = ids(old, twin['at'])
        after = ids(new, new[-1]['at'] + 1)
        self.assertEqual(len(after), 40)
        self.assertTrue(before.isdisjoint(after))
        self.assertEqual(after, ids(new, new[-1]['at'] + 2))

    def test_gap_reset_and_unavailable_side_do_not_keep_unverifiable_selection(self):
        stream = MessageStream()
        row = fund('f')
        def observe(rows, count):
            stream.observe({'client':rows}, {'client': count})
            return stream.newest()[0]['id']
        before = observe([row], 999)
        after = observe([row], 1)
        self.assertNotEqual(before, after)
        self.assertNotEqual(after, observe([fund('g')], 100))
        stream.observe({}, {})
        self.assertEqual(stream.newest(), [])
        self.assertNotIn(observe([row], 101), (before, after))

    def test_non_order_message_without_identity_is_still_a_wire_occurrence(self):
        stream = MessageStream()
        raw = '35=j\x01372=D\x01448=a\x01448=b\x01'
        stream.observe({'market':[dict(at=3, raw=raw, direction='in')]}, {})
        row, = stream.newest()
        self.assertEqual((row['raw'], row['direction']), (raw, 'OUT'))
