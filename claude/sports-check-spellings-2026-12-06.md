# The results cross-check reads the board's API-Sports spellings (6 Dec 2026)

Build session, 6 Dec 2026 (15:17 London). Issue #472.

## What was found

`periods/sports-check.json` on 6 Dec: 48 graded games agreed with API-Sports'
final score, none disagreed, and 8 were given up as **missed** (no listed game
matched, two tries each, `MAX_TRIES`):

| id | sport | game | date |
|---|---|---|---|
| 604076 | rugby | Cardiff Blues v Ulster | 5 Dec |
| 604640 | rugby | Gloucester Rugby v Newcastle Falcons | 5 Dec |
| 604432 | rugby | Vannes v Bayonne | 5 Dec |
| 604434 | rugby | Montpellier Herault v La Rochelle | 5 Dec |
| 604435 | rugby | Pau v Stade Francais Paris | 5 Dec |
| 401910059 | nba | Golden State Warriors v LA Clippers | 30 Nov |
| 401910073 | nba | Phoenix Suns v LA Clippers | 2 Dec |
| 401910084 | nba | LA Clippers v Minnesota Timberwolves | 3 Dec (UTC) |

Two were staked: Cardiff Blues (Card 2x, 5 Dec, lost 21-31) and Minnesota
Timberwolves (Card 2x, 2 Dec, won 124-122). Neither result was checked.

The cause: `sports_check.match` compared names with `groupings.same` only.
The price matcher has read the board's club renames since 4 Dec
(`AS_SPELLINGS`: Cardiff Blues / Cardiff Rugby, Newcastle Falcons / Newcastle
Red Bulls, La Rochelle / Stade Rochelais, Pau / Section Paloise), so four of the
five rugby misses were names already mapped. The Clippers: ESPN's "LA Clippers"
against API-Sports' "Los Angeles Clippers" (`same` false: "la clippers" is
neither in "los angeles clippers" nor 0.8 alike).

## What changed

- `sports_check.match` reads `groupings.as_same` (same(), and `AS_SPELLINGS`).
- `AS_SPELLINGS` gains "LA Clippers": "Los Angeles Clippers" (prices read it too).
- A game no listing matched is named in the log with the games beside it
  ("sports check unmatched:", games sharing a name first, then within the hour),
  so a spelling can be mapped from the log as the price logs allow.
- `MATCH_V` (2): a state written by the older matcher has its `missed` tries
  cleared once, so games given up under the old names are looked for again
  while still in the window (yesterday and today, UTC).

Vannes v Bayonne was not mapped: API-Sports' spelling is not known here (the
sandbox cannot reach it). The next build's unmatched line names it if it still
misses.

## What it does not change

No grade, price, pick, model number or Card rule. Nothing is regraded from the
cross-check. CARD_RULE stays 14.

## What the next CI build should print

On the first scheduled build (not a push build, `AF_FRUGAL`) "sports check:
N graded game(s) looked for, ..." with the 5 Dec rugby games among them if
the 5 Dec list is still asked (it falls out of the window at 00:00 UTC on
7 Dec), and an "unmatched" line only for names still unmapped. The Clippers
games are outside the window and stay unchecked.
