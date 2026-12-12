# The Odds API football fallback's misses named (12 Dec 2026)

## What prompted it

The 12 Dec 16:05 UTC build (run 48995313937) printed:

- `football Card unpriced: 4 (1 within 24h of the start): 2026-12-13 Premiership (Scotland): Celtic v Hibernian (74%, 23h out)`
- `oddsApiFootball: matched 0, legs 1, calls 1`

So the fallback built for exactly this leg (`claude/odds-api-football-fallback-2026-12-01.md`) bought the `soccer_spl` slate for a core-league, Card-reachable leg at 74% and priced nothing, with nothing in the log to say whether the game was missing from the slate, spelt another way, listed at another kick-off, or listed with no price for the pick. The same league's Saint Johnstone v Rangers has read "Odds API not listed" in `confirm_moves` since 11 Dec. API-Sports and Pinnacle have had a named miss line since 4 and 5 Dec; this was the one price source a Card leg could fall through silently.

## What changed

`groupings._oaf_miss`: on the football pass only, a leg still unpriced after its slate was read is kept in `oddsApiFootball.noGame` (up to `OAF_MISS_KEEP`, 12) with:

- `why`: `noPrice` (the game was matched but no book priced the pick), `kickoff` (both names matched an event more than 6 hours from the board's start, or outside `UNTIMED_MATCH_DAYS` for an untimed leg), `oneName` (an event shares one of its names: a spelling for `AS_SPELLINGS`), else `notListed`;
- the key, the slate's event count, and up to four events beside it (those sharing a name first, then those starting within the hour).

The build log prints it as `Odds API football noGame:` (`oaf_miss_line`), next to the existing "Odds API football:" key line.

## What each answer means for the next session

- `notListed` with a healthy event count: The Odds API does not carry the game; nothing to fix, and the Card leg waits for API-Football or football-data.
- `oneName`: add the spelling (`AS_SPELLINGS`, read by `as_same`).
- `kickoff`: the board's kick-off is wrong (a TV move); check `confirm_moves` for that league.
- `noPrice`: listed with no UK h2h price yet; read again nearer the start.
- an event count of 0: the key is active but the slate is empty (or the key is wrong).

## Not changed

No price, no rule, no Card constant (`CARD_RULE` stays 14), no credit spent: the line reads the slate already bought. Tests: `tests/test_odds_api_football_miss.py` (7).
