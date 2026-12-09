# noFixture legs: the closest spelling first, and the day after the window (9 Dec 2026)

## What the log showed

The 16:05 UTC build on 9 Dec named one football noFixture leg:

    football noFixture: 2026-12-12 Premiership: Saint Johnstone v Rangers
      (near: Bo'ness United v Berwick Rangers, Ordino v Ranger's, Sirens v Zebbug Rangers)

A Scottish Premiership game (a core league, so a Card-reachable leg at 60%+)
unpriced, and the `near` list said nothing useful. Two reasons:

1. `near` was sorted by name and cut at three. `same()` reads a name inside a
   longer one, so every "... Rangers" side on API-Football's day qualifies, and
   a fixture of Rangers itself ("St Johnstone v Rangers", "Stirling Albion v
   Rangers") sorts after "Sirens" and was cut. The spelling question `near`
   exists to answer could not be answered.
2. `af_same("St Johnstone", "Saint Johnstone")` is True, so if API-Football
   listed the game on 12 Dec it would have matched. It is not on that day. 12
   Dec is the window's last day, and `moved` only searches the window's other
   days, so a weekend game moved a day later by TV picks (Rangers play in
   Europe on the Thursday) reads as noFixture, the same as a fixture
   API-Football does not list at all.

## What changed

- `groupings.nofix_near`: the fixtures sharing a name, ranked by the better
  name's likeness to the board's (`norm`, `SequenceMatcher`), then by name,
  `NEAR_KEEP` (3), each with its kick-off (UTC), so a time move shows too.
- `price_football`: a noFixture leg on the window's last day reads
  API-Football's next day (`S._af_day`, the cached day file, at most once a
  build and only when such a leg exists); listed there, it is `moved` with
  that `afDate`, never priced. An unreadable day stays noFixture with the
  error in the report.

Diagnostic only: no leg is priced that was not before, no match rule changed
(`af_same` untouched), the bulk match untouched. Whether this game is on 13
Dec will show on the next CI build's "football moved:" line; the sandbox
cannot reach API-Football.

## Not changed

`CARD_RULE` 14, `af_same`, `AF_SPELLINGS`, `build.confirm_moves` (which moves
rows into the window only; a row in the window whose game moved past its end
stays on its board date and is graded within `NEAR_DAYS` by `score.py`).

## Watch

If the next builds name Saint Johnstone v Rangers as `moved` to 13 Dec, the
board holds a Premiership game on the wrong day near the window's end; a
`confirm_moves` step for moves out of the window would be the follow-up, only
if it recurs.

## Also seen, not acted on

`same()` reads a name inside a longer one ("rangers" in "berwick rangers"),
and the one-fixture fallback takes the first fixture matching both names,
where the bulk match (`odds.match_af`) drops ambiguous pairs. The pool shows
no collision between two board legs on a day beyond duplicate spellings of
the same Belgian games, and the 19 legs that took API-Football's kick-off
all have plausible league times. No evidence of a wrong match, so no change
(Rule 10); a men's and women's fixture of the same pair on the same day is
the case to watch.
