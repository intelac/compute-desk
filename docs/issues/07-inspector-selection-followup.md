# Issue 7 — Preserve inspector selection when timestamps identify the retained twins

Follow-up to #6. The reviewer verdict was REQUEST CHANGES. At 18:07 the human accepted the remaining lost-selection finding and authorized shipment of #6. The change below is deferred, not part of that release.

## Reviewer finding (verbatim)

One blocker remains: the rollover fix prevents a selection from moving to the wrong duplicate, but it also clears a selection whose identity is provable.

`desk-ui/stream.py:17-26` computes the minimum overlap established by capture times, but checks uniqueness **before** excluding shorter, impossible overlaps. In the twin fixture at `desk-ui/test_stream.py:40-53`, consider the previous poll starting **after** both twins were captured, rather than in their capture millisecond. When the next window begins with those two twins, both predate the previous read: the minimum overlap is 2. Content matches lengths 1 and 2, but only 2 is possible. The code returns 0, assigns fresh IDs, and clears the selection (`desk-ui/stream.py:46-53`; `desk-ui/stream.mjs:107-112`). This is distinct from the genuinely ambiguous case the fixture covers.

1. In `retained_size`, filter overlaps by `n >= anchored` **before** testing uniqueness. Add the after-both-twins case asserting both original IDs survive; keep the existing same-millisecond case asserting fresh IDs.

## Router recommendation (follow-up only)

Exclude overlaps ruled out by timestamps before deciding uniqueness. Test that the after-both-twins case keeps selection while the genuinely ambiguous same-millisecond case clears it.
