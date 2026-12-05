"""Read-only projection of the two harness_traffic windows. No order correlation."""
from uuid import uuid4


WINDOW = 40


def retained_size(previous, current, prior_read_ms):
    if len(current) < WINDOW:
        # An unfilled append-only window has not rolled. Only a whole prefix fits.
        return len(previous) if current[:len(previous)] == previous else 0
    if not previous:
        return 0
    # A full window could have rolled completely. Captures strictly older
    # than the previous local traffic read can't have been appended since it.
    # Equality is not evidence: many captures can share that millisecond.
    anchored = max((i + 1 for i, row in enumerate(current)
                    if prior_read_ms is not None and row[0] < prior_read_ms), default=0)
    if not anchored:
        return 0
    if anchored == WINDOW and current == previous:
        return WINDOW  # entire unchanged window predates the previous read
    matches = [n for n in range(1, len(previous) + 1) if previous[-n:] == current[:n]]
    # Different shifts map *every* shared position to different occurrences.
    # Don't break a tie on content, timestamp, or a separately polled count.
    return matches[0] if len(matches) == 1 and matches[0] >= anchored else 0


class MessageStream:
    def __init__(self):
        self.windows = {}
        self.counts = {}
        self.read_start_ms = None

    def observe(self, windows, counts, read_start_ms=None):
        retained = {}
        for side, rows in windows.items():
            # Compare occurrences in source order, not sets of tag 11, sequence
            # numbers or raw strings. Two identical captures in one poll are two rows.
            old = self.windows.get(side, [])
            if side in counts and side in self.counts and counts[side] < self.counts[side]:
                old = []  # probe counter reset, even if some content looks familiar
            if self.read_start_ms is not None and read_start_ms is not None and read_start_ms < self.read_start_ms:
                old = []  # local capture clock went backwards
            captures = [(r['at'], r['direction'], r['raw']) for r in rows[-WINDOW:]]
            size = retained_size([capture for capture, _ in old], captures, self.read_start_ms)
            kept = old[-size:] if size else []
            for capture in captures[size:]:
                at, direction, raw = capture
                # Both probe endpoints face the desk: their sends are desk IN.
                message = dict(id=uuid4().hex, at=at, side=side, raw=raw,
                               direction='IN' if direction == 'out' else 'OUT')
                kept.append((capture, message))
            retained[side] = kept
        self.windows = retained  # don't present a failed/offline side as current
        self.counts = counts
        self.read_start_ms = read_start_ms

    def newest(self):
        # Equal millisecond stamps don't establish cross-side wire ordering.
        # Preserve newest-first source order within each side on ties.
        rows = [message for window in self.windows.values() for _, message in reversed(window)]
        return sorted(rows, key=lambda message: message['at'], reverse=True)
