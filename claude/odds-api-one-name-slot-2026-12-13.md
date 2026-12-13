# Odds API football misses: "oneName" only at the leg's own slot (13 Dec 2026)

## What prompted it

The 13 Dec 13:13 and 13:15 UTC builds (runs 49113991541, 49114217353) printed:

- `Odds API football noGame: Premiership (Scotland): Celtic v Hibernian (71%, soccer_spl 6 event(s), oneName; near: Hibernian v St Johnstone 19 15:00, Aberdeen v Celtic 20 12:00, Hearts v Motherwell 13 15:00)`

`oneName` is meant as a spelling lead for `AS_SPELLINGS` (`claude/odds-api-football-misses-2026-12-12.md`). Here the events sharing a name were each club's next fixture, six and seven days later. No spelling prices the leg: The Odds API's slate simply does not list Celtic v Hibernian (Hearts v Motherwell, the same day, is there). The next session would have gone looking for a spelling that does not exist. The same league's Saint Johnstone v Rangers is unlisted too, so the two may have been moved or postponed. The board still holds openfootball's date and API-Football differs. `confirm_moves` correctly refuses API-Football alone.

## What changed

`groupings._oaf_same_slot`: an event that shares one of a leg's names counts as `oneName` only when it starts where the leg's game would. For a timed leg that means within `OAF_ONE_NAME_H` (6) hours, the same tolerance the matcher uses. For an untimed leg it means within `UNTIMED_MATCH_DAYS` (3) days of the leg's date. Without a start on either side it still counts, as before. Anything else leaves the leg at `notListed`, and the event is still named under `near`.

## Not changed

No price, no matching, no credit, no Card constant (`CARD_RULE` stays 14). This is a log reading only. Tests: `tests/test_odds_api_football_miss.py` (3 new, 10 in all).
