# Tennis tournaments with no Odds API key: fourth look (24 Dec 2026)

Set a fourth time by the HQ planner (Almaty, European Open, Japan Open, 19 Oct).

- Logging is shipped and tested (#55, `price_odds_api`: `oddsApi.tennisKeys`, `rugbyKeys`, `noKey`; `tests/test_groupings.py::test_logs_active_tennis_keys_and_unkeyed_tournaments`).
- Still no `ODDS_API_KEY` in the sandbox, and no committed file holds an `oddsApi` report (`groupings.json` is not committed; grep for `tennisKeys` finds only notes). The live key list is still unseen.
- No matcher change, for the reasons in the 18 Nov note: without the list a looser `_odds_keys` cannot be tested, a wrong key only costs credits, and prices never feed a model (Rule 3's log-loss gates do not apply). Guessing would break Rule 10.
- To close it: read `oddsApi.noKey` against `oddsApi.tennisKeys` in a CI build log. Listed but unmatched: fix `_odds_keys`. Absent: the API does not carry the event; close the item.
- Planner: stop re-issuing until a build report holding the key list is committed or attached.
