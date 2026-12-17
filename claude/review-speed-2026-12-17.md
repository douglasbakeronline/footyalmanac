# The Card review and the test suite, faster (17 Dec 2026)

Build session, 17 Dec 2026, 09:17 London.

## What was slow

The test suite took 314 s in the sandbox; 271 s of it was
`tests/test_card_review_post.py`. Each of its tests that runs `P.main()` built
the whole review body from the repo's real archive, 13 to 27 s a test. Of a
31 s `review_body()` (profiled with `load` stubbed):

| part | seconds |
|---|---|
| `edge_section` (of which `edge_sports.summary`'s day bootstrap 18.7) | 21.4 |
| `funnel_section` | 3.7 |
| `ties_section` | 3.6 |
| `star_section` | 1.0 |
| everything else | 1.2 |

`edge_sports.summary` resampled days 2,000 times by rebuilding a list of
every leg each time (25.6 million generator steps over 115 summaries).

## What changed

- `tools/edge_sports.summary` lists each day's leg count and winning odds
  once and sums the drawn days' odds with one `sum()` over the same values in
  the same order. Python 3.12's `sum()` rounds floats by compensated
  summation, so adding day subtotals moved eight `pLoss` cells by 0.001 in a
  first try; the version shipped gives the old report byte for byte (the
  pool from 11 Nov compared under a fixed hash seed). The review's Edge
  section falls from 21.4 s to about 4 s, of which `pool_legs` is 2.5.
- `tests/test_card_review_post.py` stubs the four archive-reading sections for
  its own tests (`setUpModule`, restored in `tearDownModule`). None of its
  assertions reads them, and each has its own test file. The module falls
  from 271 s to 31 s; the suite from 314 s to 73 s.
- `tests/test_edge_sports.py` `BootstrapUnchanged` pins `summary`'s p(loss) to
  the old leg-by-leg resample on five random leg sets.

## Not changed

Every number in the review, every Card constant (`CARD_RULE` 14), the
workflows.
