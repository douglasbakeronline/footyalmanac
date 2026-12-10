# The Odds API: guessed keys read from their free event list first (10 Dec 2026)

## What was wrong

`groupings.price_odds_api` buys a sport key's slate for one credit (UK region,
h2h), cached four hours (`ODDS_API_TTL`), inside `ODDS_API_DAY` (15) credits a
UK day. A leg whose competition no key names falls back to a guess:

- rugby: every active union key (21 Oct 2026, for URC and Top 14 legs whose
  key titles did not match);
- football: the unmapped soccer keys named for a core league's country
  (1 Dec 2026, `_country_keys`), which the first CI read found were all cups
  and UEFA competitions that price nothing.

The Champions Cup and Challenge Cup have no key at The Odds API. On the
10 Dec 16:52 UTC build the active union keys were `rugbyunion_six_nations`
alone (the log's "Odds API rugby keys"), and 15 Card-reachable rugby legs
this weekend were unpriced. So every four hours a credit bought the Six
Nations slate, which could never list Glasgow Warriors v Pau. That build had
used 12 of the day's 15 credits, and the Daily List's UK-books pass
(`LIST_BOOK_DAY` 9) was already past its cap: list picks got no William Hill
chip, and a tennis Card leg asked late in the day could meet a spent cap.

## What changed

A key reached only by a guess (every leg that needs it came through a
fallback) is first read from `/v4/sports/{key}/events`, which The Odds API
does not charge for, cached like the slate (`oddsapi-events-<key>.json`).
The slate is bought only when one of those events names both sides of one of
its legs (`as_same`, as the slate's own match). When none does, its legs are
marked `ukChecked` (The Odds API lists them nowhere, which is what the slate
would have shown) and the key is logged as not bought: `guessNotListed` in
the report, "notBought ..." and "eventCalls n" on the build log's "prices:"
line. An event list that cannot be read keeps the old behaviour: the credit
is spent.

Keys a title or `ODDS_API_FOOTBALL` names for the leg's own competition
(`_odds_keys(guess=False)`) are bought as before, with no event-list read.

## What to check on the first CI build

The "prices:" line's `oddsApi` part should show `eventCalls` and
`notBought rugbyunion_six_nations` while the European cups are on, and
`usedToday` should stop climbing on the rugby fallback. If `left` falls by
one on an `eventCalls` build with `calls 0`, the event list is charged after
all: revert.

## Not changed

Any Card constant (`CARD_RULE` 14), the leg rule, which legs are wanted, the
caps, the slate's own matching, any model number. Prices never feed a model.

## Tests

`tests/test_groupings.py` `OddsApiTest` (a guessed key not listing the game
costs no credit and is cached; a named key is bought without an event read;
an unreadable event list still buys; the log line), the URC fallback test
and the Bolivia country-key test given the free event list.
