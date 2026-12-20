# football-data leagues filled from API-Football while their results lag (20 Dec 2026)

## The read

Poland's, Switzerland's and Romania's top flights take every row from
football-data.co.uk (`sources.FDX`), which posts results one to three days
after the match. The build log's "unplayed fixture(s) dated before ..." warning
on the morning builds:

| build day | still unplayed |
|---|---|
| 18 Dec | pol.1 16 Dec, 17 Dec |
| 19 Dec (3 builds) | rou.1 18 Dec (2) |
| 20 Dec (3 builds) | ch.1 19 Dec (3, Basel v Zurich abandoned), rou.1 18 Dec (2), 19 Dec (3) |

These are core leagues, so Card-reachable (`groupings.card_league`), and the
Swiss and Romanian midweek rounds before the winter break were being rated on
a table a round old. Nothing else fills them: `build.lagging_codes` skips FDX
leagues (their spelling must stay football-data's alone).

## What changed

`sources.AF_LAG` gains pol.1 (API-Football 106), ch.1 (207) and rou.1 (283),
the Czech route of 18 Nov: results from the API-Football day pool the build
already holds, no extra calls, the country checked against the hand-set id,
clubs mapped to football-data's spelling all or nothing (Rule 6), filled only
into unplayed rows; football-data's own result stands once it arrives.
`score.lag_results` grades their predictions from the same pool by the same
rules. For an FDX league the fill is the plain one: no `forward` or `late`
re-dating, as its file holds the season's results and the next round only.

The Swiss board names (12) each match one API-Football spelling as far as
known (`tests/test_af_lag.py`). Romania's are likely to be refused on the first
CI read (Sepsi OSK, Universitatea Cluj and Craiova, Csikszereda): the build
then prints "rou.1: API-Football results not used, club names unmatched: ..."
and changes nothing, and those names become aliases in a later release.
Finland and Ireland are out of season and left out.

## What the first CI build should print

"lag ch.1: n result(s) filled from API-Football" (or nothing once
football-data has posted), and for rou.1 either a fill or the unmatched names.

Not changed: no Card rule (`CARD_RULE` 14), no model constant, no source
replaced. `git revert` rolls it back.

## The first CI read (20 Dec 2026, 11:05 UTC build, run 50616948699)

"lag ch.1: 2 result(s) filled from API-Football", as meant. Romania was
refused, as expected: "rou.1: API-Football results not used, club names
unmatched: Oţelul; Sepsi OSK Sfantu Gheorghe; Universitatea Cluj;
Universitatea Craiova", so its 18 and 19 Dec games (five, among them Sepsi
Sf. Gheorghe v Csikszereda M. Ciuc) stayed unplayed. pol.1 printed nothing
(football-data had posted).

Three were spellings, one a letter: API-Football writes Oţelul with t-cedilla
(U+0163), and `sources._base` folded only the comma-below form (U+021B, ț). The
fix (afternoon release): ("ţ", "t") in `_base`, and three `sources.ALIASES`
(sepsi osk sfantu gheorghe, universitatea cluj, universitatea craiova to
football-data's short forms). All sixteen of API-Football's Liga I names now
map to one board club each (`tests/test_af_lag.py`), and FC U Craiova 1948
(Liga II) is never taken for Univ. Craiova. The next build should print "lag
rou.1: n result(s) filled from API-Football" or nothing once football-data
posts.
