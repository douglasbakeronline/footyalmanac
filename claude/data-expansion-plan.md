# Paid data and new sports: the plan, 30 September 2026

Douglas bought **API-Football Pro** ($19/month, 7,500 calls/day, active to
30 Oct 2026; confirmed by `.github/workflows/apiprobe.yml`). Keys live in two
places, never in chat or the repo:

- GitHub Actions secret `API_FOOTBALL_KEY` (the daily build).
- The cloud environment variable `API_FOOTBALL_KEY` (sessions started after
  30 Sep 2026). The environment also allows `v3.football.api-sports.io` and
  the ESPN hosts, so cloud builds are no longer partial.

Header: `x-apisports-key: $API_FOOTBALL_KEY`. Never print the key, and never
the `/status` account block (it carries Douglas's email; logs are public).

## Why

Douglas wants every division worldwide scanned so top-v-bottom games surface,
proper U21 modelling, and MMA and boxing trials. Free sources stop at English
step 2 and senior internationals only. He will pay for data that earns picks;
cost-effective first, trial before committing.

## Order (each step its own release, rules unchanged)

1. **Coverage check.** `/leagues` (with `current=true` and per country):
   which divisions, U21/youth competitions and past seasons Pro includes;
   English steps 3-4 (Southern, Isthmian, NPL) and U21 qualifying in
   particular. Budget the daily calls. Report to Douglas before building:
   keep Pro or cancel.
2. **Lower leagues onto the boards.** New source in `sources.py` in the shape
   of `sources.FDX`: one source per league, so one spelling; `nametest.py`
   extended; a prior season per league. Board only, not the list.
3. **Replay test** (walk-forward, calibrated, paired, as `tune.py`) per new
   league group. Only groups whose calls land at the 80% bar reach the Daily
   List (`sports.list_threshold`). Expect lower divisions to be less
   predictable than they look.
4. **U21 ratings** from U21 results (the `tune_international.py` method, fit
   on the holdout, ship refitted to date). Today U21 is priced off senior
   ratings (`ageProxy`) and flagged off the list.
5. **UFC via ESPN** (free): `site.api.espn.com/apis/site/v2/sports/mma/ufc/scoreboard`.
   Fighter Elo like tennis, replay test. API-Sports MMA ($10/month) only if
   UFC passes and wider promotions are wanted.
6. **Boxing**: free tiers (boxing-data.com via RapidAPI, bigballsdata.com,
   history only from Jan 2025). First check history depth; under ~2 years,
   tell Douglas it will not work yet.
7. **Weekly automation**: add `tune_international.py --fit` (and U21) to
   `tune.yml`.

Rejected up front, with reasons given to Douglas: the $99 all-sports bundle
now (buy per sport after its free-tier check), horse racing and golf (many
runners, no pick reaches the 80% bar; golf would relay DataGolf's model),
F1 (same), ice hockey (expected to fail like baseball; test only if asked).

## Standing guardrails for this work

No bookmaker input into any model. Nothing fitted on `record.json`. A new
league or sport is on its board at once but off the Daily List until its
replay passes. A name mismatch fails loudly.


## Progress

- **30 Sep, step 1 (coverage).** 1,247 competitions, 171 countries; a day
  (3 Oct) is 1,306 fixtures in 267 competitions in one call. English step 3
  all four leagues with 5-8 seasons; step 4 stops at 2025-26. U21: UEFA U21
  qualifying (id 850, 2023-27), U21 finals (id 38, 2017-25), U20/U23 on every
  continent.
- **30 Sep, step 2-3 for step 3.** `sources.AF` (code -> league id), wired
  like FDX in `fetch_season` / `fetch_fixtures`. Replay: no list place (see
  RELEASES.md release-2026-09-30-4); own bands in `build.ACCURACY_BANDS_STEP3`,
  `build.NO_LIST`. Kept out of `tune.codes()`.
- **Next:** other countries' missing leagues via AF (Poland 2, Croatia,
  Serbia, Ukraine, Hungary, Korea, UAE, 3. Liga, Liga Portugal 2 ...), each
  group replayed before any list place; then U21.
- **30 Sep, National League, North, South moved to AF** (ids 43, 50, 51):
  the free sources had 296/552 NL games for 2025/26 and none for N/S.
  `sources.AF_BOARD_ONLY` is now the step-3 set used by `build.NO_LIST` and
  `tune.codes()`; the steps 1-2 leagues stay in the calibration fit and on
  the shared list rule.
- **30 Sep, discovery replay and 236 leagues.** Every senior AF league not
  covered, replayed walk-forward (script kept in the session scratchpad, logic
  as `tune.lambdas` + live calibration). 357 with data; 247 beat a baseline on
  the fit season; 11 duplicates removed; `af-leagues.json` holds the 227 (nine women's leagues removed after).
  Registered in `engine.AF_EXTRA` (tier 2, strength 0.5, as replayed), list
  bar `build.LIST_MIN_AFX` = 0.75 with own bands `ACCURACY_BANDS_AFX`, out of
  `tune.codes()`. Finished seasons cached in `.afcache/` (Actions cache in CI).
  To re-run: fetch `/leagues`, filter senior leagues with 3+ seasons, replay,
  keep those beating the outcome-share baseline, dedupe against current
  coverage by club-list overlap (>=0.5, plus split-season top flights).
- **6 Oct, domestic cups.** Every current senior domestic cup on AF
  (`sources.af_refresh_cups`, list in `current/af-cups.json`), read from one
  date pool (`/fixtures?date=`, 12 back / 8 ahead, ~10 calls a build), rated
  off each club's own country (`engine.canon_country`), deduped against native
  cup feeds (`build.dedupe_cups`), board only until replayed. Youth/reserve
  sides no longer fuzzy-match their senior club (`sources._side_marks`).
- **6 Oct, call budget.** The allowance ran out mid-afternoon (~700 calls a
  deploy, 23 deploys). Current seasons now come from the shared date pool
  (`sources.af_season_pool`, `.afcache/day-*.json.gz`), finished seasons from
  disk, and `groupings.py` prices legs one fixture at a time. ~10 calls a
  deploy after a one-off ~290 to fill the year. Do not add per-league calls.
- **21 Oct, free-source check (Ava).** Croatia, Hungary, Serbia, Ukraine and Korea are now on the board through `sources.AF_NEW` (API-Football, board only), so the gap named in `claude/free-source-search-2026-10-05.md` is closed. Re-checked free routes: football-data.co.uk `new/` still has the same 16 leagues (all either in `sources.FDX` or covered by ESPN at matching volume; swapping spellings under a working history gains nothing), TheSportsDB free key still truncated (see the 12 Oct re-check). No free, automatable source exists for what remains (Poland 2, the German 3. Liga, UAE). Nothing added (Rule 10). Next step stays on AF: ids for those leagues, replayed, off the Daily List until they pass the bar.
- **28 Oct, free-source check (Ava).** Re-probed the remaining gaps (German 3. Liga, Liga Portugal 2, UAE, Poland 2). openfootball `football.json` 2025-26 returns 404 for `de.3` and `pt.2` (200 for `at.2`, history only; 2026-27 is 404, and Austria's 2. Liga is already on the board via API-Football, `af.219`). The openfootball `deutschland` repo has no 3. Liga file. football-data.co.uk `new/` is unchanged (16 leagues, all covered). No free, automatable source with fixtures exists for what remains, so nothing was added (Rule 10). Next step stays on API-Football: ids for these leagues, replayed, off the Daily List until they pass the bar. Note: the Pro plan runs to 30 Oct 2026, so renewal decides whether this route stays open.

- **6 Nov, free-source check (Ava).** Probed ESPN `soccer/<slug>/scoreboard` for the remaining gaps: `ger.3`, `por.2`, `uae.1`, `pol.1`, `pol.2`, `swe.3`, `aus.2`, `qat.2`-style slugs and `vie.1` all return 400, so ESPN has nothing. The slugs that answer 200 (`den.2`, `nor.2`, `chn.1`, `ind.1`, `tha.1`, `sgp.1`, `ksa.1`, `idn.1`, `mys.1`) are already on the board, through `engine.LEAGUES`, the ESPN slug map or `af-leagues.json` (Denmark 1-3, Norway 1-2, Malaysia, Indonesia). No uncovered league has a free, automatable source with fixtures, so nothing was added (Rule 10). Remaining gaps (3. Liga, Liga Portugal 2, UAE, Poland 2) stay on API-Football, which needs its Pro plan (lapsed 30 Oct unless renewed) and a replay before any list place.

- **13 Nov, free-source check (Ava).** Re-probed. football-data.co.uk `new/` answers 200 for ARG, AUT, BRA, CHN, DNK, JPN, MEX, NOR, RUS, SWE, USA (plus the five in `sources.FDX`): the same set as 21 and 28 Oct, all already on the board through ESPN or API-Football, so a swap gains nothing. openfootball `2026-27` `de.3.json` and `pt.2.json` and the `deutschland` 3. Liga file are 404. No uncovered league has a free, automatable source with fixtures. Nothing added (Rule 10); the gaps (3. Liga, Liga Portugal 2, UAE, Poland 2) stay on API-Football, replayed and off the Daily List before any list place. Stop re-probing until a source is announced.

- **20 Nov, free-source check (Ava).** Re-probed openfootball `2026-27/de.3.json`: still 404 (the 6 and 13 Nov probes of ESPN, football-data.co.uk `new/` and openfootball stand; nothing announced since). No uncovered league (3. Liga, Liga Portugal 2, UAE, Poland 2) has a free, automatable source with fixtures. Nothing added (Rule 10). Report only: the evidence fails the "free source exists" test, so there is no change to ship. Remaining route is API-Football ids, replayed and off the Daily List until they pass the bar. Stop re-probing until a source is announced.

- **27 Nov, free-source check (Ava).** Re-probed: openfootball `2026-27/de.3.json` and `pt.2.json` 404; ESPN `ger.3` and `uae.1` scoreboards 400. Nothing changed since 20 Nov. No uncovered league (3. Liga, Liga Portugal 2, UAE, Poland 2) has a free, automatable source with fixtures. Nothing added (Rule 10). Report only: the evidence fails the "free source exists" test. Remaining route is API-Football ids, replayed and off the Daily List until they pass the bar. Stop re-probing until a source is announced.

- **5 Dec, free-source check (Ava).** Re-probed: openfootball `2026-27/de.3.json` and `pt.2.json` 404; ESPN `ger.3` and `uae.1` scoreboards 400. Identical to 27 Nov. No uncovered league (3. Liga, Liga Portugal 2, UAE, Poland 2) has a free, automatable source with fixtures. Nothing added (Rule 10). Report only: the evidence fails the "free source exists" test. Remaining route is API-Football ids, replayed and off the Daily List until they pass the bar. Stop re-probing until a source is announced.

- **12 Dec, free-source check (Ava).** Re-probed: openfootball `2026-27/de.3.json` and `pt.2.json` 404; ESPN `ger.3` and `uae.1` scoreboards 400. Identical to 5 Dec. No uncovered league (3. Liga, Liga Portugal 2, UAE, Poland 2) has a free, automatable source with fixtures. Nothing added (Rule 10). Report only: the evidence fails the "free source exists" test. Remaining route is API-Football ids, replayed and off the Daily List until they pass the bar. Stop re-probing until a source is announced.

- **26 Dec, free-source check (Ava).** Re-probed: openfootball `2026-27/de.3.json` (both `football.json` and the `deutschland` repo) and `pt.2.json` 404; ESPN `ger.3` and `uae.1` scoreboards 400. Identical to 12 Dec. No uncovered league (3. Liga, Liga Portugal 2, UAE, Poland 2) has a free, automatable source with fixtures. Nothing added (Rule 10). Report only. Remaining route is API-Football ids, replayed and off the Daily List until they pass the bar; its Pro plan ends 2 Jan 2027 (`claude/af-renewal-case-2026-12-18.md`). Stop re-probing until a source is announced.
