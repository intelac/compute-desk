"""Read-only projection of the two harness_traffic windows. No order correlation."""
from uuid import uuid4


class MessageStream:
    def __init__(self):
        self.windows = {}
        self.counts = {}

    def observe(self, windows, counts):
        retained = {}
        for side, rows in windows.items():
            # Compare occurrences in source order, not sets of tag 11, sequence
            # numbers or raw strings. Two identical captures in one poll are two rows.
            old = self.windows.get(side, [])
            if side in counts and side in self.counts and counts[side] < self.counts[side]:
                old = []  # probe counter reset, even if some content looks familiar
            captures = [(r['at'], r['direction'], r['raw']) for r in rows[-40:]]
            size = min(len(old), len(captures))
            previous = [capture for capture, _ in old]
            while size and previous[-size:] != captures[:size]:
                size -= 1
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

    def newest(self):
        # Equal millisecond stamps don't establish cross-side wire ordering.
        # Preserve newest-first source order within each side on ties.
        rows = [message for window in self.windows.values() for _, message in reversed(window)]
        return sorted(rows, key=lambda message: message['at'], reverse=True)
