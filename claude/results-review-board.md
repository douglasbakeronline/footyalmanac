# Results review board — 9 September 2026

## What was added

**index.html** — a second top-level board, "How it went", beside "What's coming".
- Day picker across the last 14 graded days, each showing correct/graded.
- Scoreline strip per day: top picks correct vs always-back-home baseline, "drawn out"
  (picked a winner, got a draw), exact scorelines, log loss.
- Full graded fixture list for the day: probability bar, tier label, predicted score,
  final score, tick or cross, Celtic's Law rail.
- Permanent explainer: the confidence ladder with backtest vs live hit rates, the band
  calibration table, and the settled-vs-flagged gap.
- Controls, honesty note and readbar hide on this board (`.controls[hidden]{display:none}`
  is needed because the class sets `display:flex`).

**score.py**
- `live_results()` — ESPN fallback for fixtures played in the last 6 days that openfootball
  has not backfilled. Runs only on what openfootball left ungraded. Both team names must
  match the same fixture or nothing is recorded.
- `tier_of()` / `tier_table()` — the Strong/Firm/Lean/No read ladder duplicated from
  index.html, with the Celtic's Law one-tier demotion. **Change one, change the other.**
- `summarise()` now also emits `drawnOut`, `picks` and `actuals`.
- record.json gains `tiers` (overall) and `days` (last 14 days, every graded fixture).
- **25 Oct 2026 (bug 3, `claude/full-review-2026-10-25.md`):** `correct` / `accuracy`,
  the tier `hit` and the band `hit` are strict, `score.won` (the pick landed). From
  6 Oct to 25 Oct they also counted a predicted draw scoreline on a level game
  (`score.correct`), which made the Football lede 67.6% where the pick had landed
  50.3%. That figure is kept as `reads` / `readRate` (`quotedRead` its quoted side;
  `readHit` / `expectedRead` on tiers and bands) and shown second, labelled. Per-game
  rows carry `won` beside `ok`; the page's `fbWon` falls back to `ok && !drawRead` for
  rows graded before the change. No key was renamed.

## Live calibration at the time of writing (232 graded)

| Tier | Threshold | Backtest 25/26 | Live n | Live hit |
|---|---|---|---|---|
| Strong | ≥70% | 79% | 8 | 100% |
| Firm | ≥62% | 67% | 12 | 83% |
| Lean | ≥55% | 63% | 23 | 87% |
| No read | <55% | 46% | 189 | 41% |

Overall 115/232 = 49.6% against a 41.8% home baseline. The model picked a draw **once**
in 232 fixtures; 54 finished level. 53 of the No-read misses were draws — the single
largest category of miss.

## Open items

- The tier ladder is defined twice (index.html `TIERS`, score.py `TIERS`). Worth moving
  into data.js if it changes again.
- TEMPERATURE (1.15) was fitted at ~20 leagues, now 74. Live bands show under-selling
  above 50% and over-selling below it, so a re-fit or a proper calibration map is the
  next highest-value change after fitting the 74 strength coefficients.
- A "Lean or better only" filter on the fixtures board would make the actionable subset
  one tap away; not built.

Model reference doc (every variable, with live figures):
https://claude.ai/code/artifact/dcd9cb9e-0a95-4c6a-bcaa-531ed9bff60f

## Grading audit, 5 Oct 2026 (Susie, Results Auditor)

**Sample:** 419 football rows on the board (14 days), 52 sports, 295 tennis.
ESPN was blocked (403) in the audit sandbox, so the independent check was
openfootball only.

- Football: 419 rows internally consistent (result vs `actual`, `p` vs `pick`,
  `ok`). 36 rows in 12 competitions re-fetched from openfootball: 36 of 36 scores
  match. The other 76 rows in those competitions come from ESPN / API-Football
  sources and could not be re-checked here.
- Sports: all 52 graded scores match `history-sports/` exactly (0 mismatches).
- Tennis: no free independent source reachable. Reviewed handling only:
  walkovers and cancellations are void (1 void in the record), retirements stand.

**Bugs found and fixed (code only, no record file edited):**
1. `sports.py` graded a tie as a miss. The pick is two-way (`pHome`), so a tie
   cannot be right or wrong. 2 of the 52 graded were ties (rugby). Now void,
   counted in `sports-record.json` "void" at the next `--score`. Expect rugby
   accuracy to rise slightly (65% of 20 becomes up to 13 of 18).
2. `sports._game` and football `sources._row` treated any ESPN `completed`
   game as final unless cancelled or postponed. Abandoned, suspended and
   forfeited games carry partial or placeholder scores. Now excluded.
3. `score_tennis.py` flagged "retired" with a substring test, so
   "Berrettini" showed as a retirement (2 records). Now a whole-word test. The
   graded result was never affected, only the label.

**Not changed, noted:** football draws stay graded as misses on the winner pick
(deliberate, documented above). Cup ties decided in extra time use whatever
score the source gives, not strictly 90 minutes; unverified, worth a check.
Tests: `tests/test_grading.py`.

## Grading audit, 12 Oct 2026 (Susie, Results Auditor)

ESPN was reachable this time, so the check is against the live scoreboards.

**Sample (168 games, 0 mismatches):**
- Football: 51 of 60 sampled rows (1 to 12 Oct, ESPN-covered leagues) found on
  ESPN and compared: 51 scores match, `actual` and `ok` consistent. 9 not found
  in the lookup window (name differences), not counted.
- Tennis: 60 of 60 sampled graded matches (2 to 12 Oct) re-fetched by ESPN match
  id: winner and `ok` match.
- Other sports: all 157 games in the `sports-record.json` 14-day window (MLB,
  NFL, NBA, rugby and the rest) match ESPN scores.
- Caveat: the football leagues covered here are ESPN's, which is also a
  grading source for them, so this tests the pipeline's handling, not ESPN.

**Edge cases checked against live feeds (last 11 to 29 days):** tennis statuses
are FINAL, RETIRED (213 in 11 days), WALKOVER (11), CANCELED (48). Every walkover
carries a `w/o` note and every retirement a `ret` note, so the note tests hold.
Postponed, abandoned and forfeited football and sports games never carry a
score into the record.

**Bug found and fixed:** ESPN's football score after extra time
(`STATUS_FINAL_AET`) or a shootout (`STATUS_FINAL_PEN`) is the 120-minute
score, but the board prices 90 minutes (API-Football rows already use the 90
minute score). A game level at 90 and won in extra time would be graded a home
or away result. 12 such games in the last 29 days, all cup or continental
ties; none was in the graded record, so no published number changes. `_row`
now gives them no score (not graded, and not fed to the ratings from the live
top-up). Past `history/` seasons are untouched. Tennis `outcome` also voids on
`STATUS_WALKOVER`, not only on the `w/o` note.

**Open:** two-legged tie legs that go to penalties are real 90-minute scores
in ESPN's feed, and are now dropped as well. Recovering the 90-minute score
needs a per-match source (ESPN's scoreboard has no goal times). Tests:
`tests/test_grading.py`.

## Grading audit, 23 Oct 2026 (Susie, Results Auditor)

ESPN was reachable. 88 recently graded games re-fetched and compared.

**Sample (0 result mismatches):**
- Football: 30 of 30 random rows (10 to 23 Oct, ESPN-covered leagues): score,
  `actual` and `ok` match. All 5,931 rows in `record-graded.json` are internally
  consistent (`actual` from `result`, `ok` from `pick`).
- Tennis: 25 of 25 random matches (12 to 23 Oct) by ESPN match id: winner and
  `ok` match (3 differ only in spelling, Han Shi / Shi Han, Auger-Aliassime,
  McNally, which `named_in_note` already handles). 12 void rows (6 walkovers
  or cancelled, 6 not played by the priced players): all correctly void.
- Other sports: 33 of 40 sampled found by id (the rest are rugby on a date
  ESPN's rugby scoreboard did not answer): scores, winner and `ok` match. The
  3 voids are level scores (2 rugby, 1 NFL).
- Status values on the live tennis feed, last 14 days: FINAL 6,858, RETIRED 293,
  WALKOVER 104, CANCELED 24, SCHEDULED 205. Walkovers void, retirements stand,
  cancelled and scheduled are never graded. Walkovers are also kept out of the
  ratings (`build_tennis.is_walkover`).

**Bug found and fixed:** the openfootball parser (`sources.parse_fixture_txt`)
mishandled ties decided after 90 minutes. In the "A v B  0-1 a.e.t. (0-0)"
layout the score text stayed in the away side's name, so the game read as
unplayed under a junk team name (Malta playoff, Slovakia ECL playoff in the
2024-25 cache: 4 games). In the "A  3-2 a.e.t. (2-2, 1-1)  B" layout it took the
extra-time score as the 90-minute one. Both now use the bracket's first pair
(the 90-minute score); an extra-time marker with no bracket gives no result.
This is the openfootball counterpart of the 12 Oct ESPN AET fix. No graded
record row was affected (none of these games is in `record-graded.json`), so no
published number moves; ratings gain or correct a handful of cup and playoff
results. Tests: `tests/test_grading.py`.

**Not changed, noted:** a "pen." line with no "a.e.t." in the played layout
keeps its first score (a level game either way). Tennis retirements in the first
set (for example "4-1 ret") stand as graded, by design (`score_tennis.py`).

## Grading audit, 31 October 2026 (Susie, Results Auditor)

**Sample: 105 graded games checked against ESPN, 0 disagreements.** Football 50
(random, seed 1, from 630 graded rows dated 24-30 Oct outside the
API-Football `af.*` leagues; ESPN scoreboard through `sources.fetch_espn`, teams
paired by `match_team`, the stored `result` against ESPN's 90-minute score),
sports 30 (random, seed 2, from the 199 NBA / WNBA / NFL / MLB / college football
games on the last 14 days of `sports-record.json`; ESPN `summary` endpoint,
home and away score), tennis 25 (random, from 384 graded matches since 20 Oct;
winner of the same ESPN competition id). A further 10 football draws had no ESPN
coverage (English steps 6-7, Croatia) and were left unchecked; `af.*` leagues
have no free second source, so the paid-feed rows are untested here.

**Internal consistency, whole files:** `record-graded.json` 8,239 rows, 0 where
`actual` disagrees with `result` or `won` with `pick == actual`; tennis 1,145
graded rows, 0 where `ok` disagrees with `pick == winner`; 220 sports games with
a score, 0 where `winner` or `ok` disagree with the score. (Football `score` is
the *predicted* scoreline, `result` the actual: compare `result`.)

**Edge cases, by reading the code:**
- Football, ESPN: `sources._row` refuses a score when status is cancelled,
  postponed, abandoned, suspended or forfeit, and after extra time or penalties
  (the board prices 90 minutes). openfootball: first bracket pair, as above.
- Sports: `sports._game` uses the same `NOT_PLAYED` list; unplayed games go to
  `voidNotPlayed` after 7 days (16 now).
- Tennis: walkovers and cancellations are void (16 voids in the record, 2 shown
  as "not played by the priced players" substitutions); retirements stand as
  graded (48 graded, picks landed 43.8%, small n, not a finding). All covered by
  `tests/test_grading.py`.
- Verification: no `late` or `timing-unverifiable` football rows currently skipped.

**No grading bug found, no code changed.**

**Observation, not a grading bug:** 1,513 predicted football fixtures older than
two weeks have no result. 252 are `be.1` rows from the 16-19 Sep builds: the
openfootball Belgian file then paired every club on a single date (247 rows dated
2026-09-20) and today still carries result text glued into team names (`KV
Kortrijk 3-0`). Belgium has been priced through `af.144` since 20 Sep, so
nothing live is affected and the phantom rows never entered the record. The rest
are mostly Aug-Sep fixtures from before result persistence (`settled-results.json`,
6 Oct) and `af.*` / lower-league games with no free results. Not regraded; the
record is only ever shown on what could be checked. Open question for Douglas:
drop the stale `be.1` source line so it cannot return as phantom fixtures.


## Grading audit, 9 November 2026 (Susie, Results Auditor)

**Sample:** 11,431 football, 1,395 graded tennis (22 void) and 631 recent sports rows checked for internal consistency (result v `actual`, `won`, pick v highest probability, winner v score, duplicates, price published after kick-off). Independent check against ESPN's scoreboards: 94 football results from nine leagues, 1-9 Nov (93 matched; the one miss was my name matcher, ESPN has Maritimo 0-2 Santa Clara as recorded), and 15 NBA and NFL games (15 of 15). 124 results in all, 8 Nov to 9 Nov for the sports. ESPN is not independent of the sports and tennis feeds, so that part tests the storage and grading, not the source.

**Football:** clean. `actual`, `won`, pick and score agree on every row, no duplicates, none priced after kick-off. Postponed, abandoned and suspended games are not results (`sources._row` `NOT_PLAYED`); extra time and shootouts are graded on the 90-minute score (openfootball's bracket, ESPN `AFTER_90` left ungraded, API-Football `AET`/`PEN` fulltime).

**Other sports:** cancelled, postponed, abandoned, suspended and forfeited games are never final; a game with no final seven days after its start, with history walked past it, is void ("not played"); a tie is void. Clean.

**Tennis:** walkovers and cancellations are void, retirements are graded (the result stands). Both hold. 52 retirements graded, 22 void.

**Two bugs found, both fixed:**
1. **Tennis wins graded as losses on a spelling.** When ESPN's name was not matched to the rating pool the raw spelling became the winner, and `winner == pick` failed on case or a hyphen. Four Alex de Minaur wins in the China Open (1, 3, 4 and 5 Oct 2026; ESPN "de", pool "De") were graded `ok: False`, so the record understated tennis by four hits (883 of 1,395 shown). The Struff row (hyphen) was a real loss for the pick but carried an unusable winner name. Fix: `score_tennis.resolve_winner` maps the winner to the priced pair by folded name, then by unique surname, and `main` re-resolves existing rows whose winner is neither player, so the next run corrects the record without hand-editing it.
2. **Sports score shown in the wrong order at neutral sites.** ESPN can swap home and away between the archive and the result; the winner (from the result's own sides) was right but the stored score read home-away the wrong way round: 4 of 631 recent games (Houston, USC, Florida State, Gonzaga rows). `sports.settle` now orients the score to the archived home side by name.

**Not changed:** football grading, any model, the tier ladder. Record files are bot-written and will update on the next daily run. Tests: `tests/test_tennis_winner_spelling.py`, `tests/test_sports_score_order.py`.


## Grading audit, 18 November 2026 (Susie, Results Auditor)

**Sample and method:** 1,133 football games graded 11-17 Nov, 508 sports games from the same window and 57 tennis matches checked against ESPN's public scoreboards (fetched live, scoreboard by date). Matched to an ESPN completed game by name and date: 269 football (the rest are leagues or spellings the all-competitions scoreboard does not carry; not guessed at), 188 sports (by ESPN game id) and every tennis row that ESPN lists with a winner (about 55 of 56 non-void). That is 510+ results checked. ESPN is the grading source too, so this tests storage, orientation and the grading code, not the feed.

**Result: 0 mismatches.** Football full-time score v ESPN: 269 of 269. Sports winner, score (either orientation) and `ok` v pick: 188 of 188. Tennis winner v ESPN: no disagreement; `ok` equals `winner == pick` on every non-void row.

**Edge cases, read against live ESPN statuses (14 days, ATP and WTA):** the feed carries STATUS_FINAL, STATUS_WALKOVER (54), STATUS_RETIRED (42), SCHEDULED and IN_PROGRESS only. Walkovers are void (`score_tennis.outcome`), retirements graded, unfinished matches stay pending. Football and sports: cancelled, postponed, abandoned, suspended and forfeited are never results (`sources._row`, `sports.NOT_PLAYED`), and a sports game with no final seven days on is void. Covered by `tests/test_grading.py`.

**No grading bug found, no code changed.**

**Observation, a policy question for Douglas, not a bug:** a retirement stands as a graded result, as the module documents. Of 53 graded retirements, 12 came before the first set was finished (scores like 4-1 ret, 5-2 ret): 5 of those picks landed, 7 did not. UK bookmakers usually void a match retired from before a set is complete, so on those 12 the record shows a loss (or win) a bettor would have had refunded. Rule 1 and the owner's standing decision keep the grading as is; if he wants first-set retirements void, the change is in `score_tennis.outcome` (about 1% of tennis rows, 12 of 1,493), and would only touch the model-record, not any rating (the Elo still takes the result).

**Not changed:** any grader, model, record file.

## Grading audit, 26 November 2026 (Susie, Results Auditor)

**Sample and method:** 413 football games graded 19-25 Nov (of 1,702; the rest are leagues or spellings ESPN's all-competitions scoreboard does not carry, not guessed at), 40 sports games drawn at random from 19-25 Nov (ESPN summary by game id) and every tennis row dated 19-25 Nov (38, one void). 490 results checked in all. ESPN is also the grading feed, so this tests storage, orientation and the grading code, not the feed.

**Result: 0 grading errors.** Football full-time score v ESPN 413 of 413 (411 STATUS_FULL_TIME, 2 STATUS_FINAL_PEN); stored `actual` and `ok` consistent with the score on every row. Sports: 40 of 40 winners agree and `ok` equals `winner == pick`. Tennis: 37 of 37 non-void winners agree, `ok` equals `winner == pick`; status mix 34 final, 3 retired (graded, as documented), 1 walkover (void).

**Edge cases:** the one apparent mismatch was a neutral-court college game (Saint Louis v Grand Canyon, 401911253) where ESPN's feed now lists the home and away labels the other way round from when the pick was archived. The stored score [88, 91] is in the archived orientation (Saint Louis 88, Grand Canyon 91), the winner is Grand Canyon either way, and the grade is right. Not a bug; a reminder that for neutral games a checker must match by team, not by home/away slot. Shootout ties: the grader uses the 90-minute score (Partick Thistle v East Kilbride stored 3-3, a draw; Talleres de Remedios v Real Pilar 1-0), as `tests/test_grading.py` pins. Postponed, abandoned, suspended and forfeited football and sports games are never results; tennis walkovers and cancellations are void.

**No grading bug found, no code changed.** The 18 Nov note's open policy question (first-set retirements) stands for Douglas.

**Not changed:** any grader, model, record file.

## Grading audit, 3 Dec 2026 (Susie, Results Auditor)

**Outcome: report plus a regression test. No grading bug found, no code change.**

Independent source: the sandbox cannot reach ESPN (HTTP 403), so no fresh outside
check was possible. What was used instead:

- `periods/sports-check.json` (API-Sports final scores, nightly): 27 US-sport and rugby
  results agree, 0 disagree, 3 missed (not found, not wrong).
- `periods/disagree.json`: 2 football rows (Mintack v Tonnerre, Sportivo Trinidense v
  Deportivo Recoleta, 28 Nov). API-Football's fixture there is a different pair of
  clubs (Manacor v Porreres, Deportivo Lara v Fundación Lara, name similarity 0.50-0.57),
  so these are matcher false positives in `periods.py`, not grading errors. Neither is a
  staked Card leg. Left as is: a name-similarity floor would be a change for its own note.
- Whole-file consistency over every graded row (more than the 50 asked for): football
  16,933 rows: `actual` matches `result` on all, `won == (pick == actual)` on all, no
  scoreline over 15 goals, no duplicate league/date/pair, none published at or after
  kick-off unless `legacy-unverified`. Sports 2,579 graded: winner and `ok` agree with
  the score on all, no tied game graded, no pick published after the start, 27 void
  (23 not played, 4 ties). Tennis 1,556 graded: the winner is one of the two players
  and `ok` agrees on all, no walkover (`w/o` / `walkover` in the note) graded, 26 void,
  57 retirements graded by design (the result stands).

Handling read in the code: sports `NOT_PLAYED` statuses never make a game final and a
game with no result 7 days on, once its feed is walked past that day, is void; ties are
void; tennis walkovers and cancellations are void, a match the priced pair did not play
is void (`played_by_both`), a retirement is graded. One thing to know: `history-tennis/`
keeps no `statusName` (`_HIST_FIELDS`), so in practice a walkover is caught by its note,
and an abandoned match with no winner simply stays pending. Neither produced a wrong
grade in the current files.

Added `tests/test_grading_unplayed.py` to pin these rules (every `NOT_PLAYED` status,
`not_played`'s walked-history guard, walkover by note, retirement graded).

## Grading audit, 10 Dec 2026 (Susie, Results Auditor)

**Outcome: report only. No grading bug found, no code change.** The evidence does not fail a gate; there was nothing to fix.

Independent source this time: ESPN's public scoreboards were reachable from the sandbox (they were not on 3 Dec).

- Football: 1,251 graded rows dated 5 to 10 Dec checked against ESPN's `soccer/all` scoreboard by day and normalised club names. 265 matched by name and played; **265 agree on the full-time score, 0 differ**. The other 986 are leagues or spellings the all-soccer board does not carry (not wrong, not checked).
- US sports and college (NBA, NFL, MLB, NCAA): the latest 400 graded rows, matched by ESPN event id. 137 found and completed, **137 agree, 0 differ**; the rest sit on another UTC day than the `when` date used for the lookup (not checked).
- Whole-file consistency, every row: football 18,413 graded, `actual` matches `result`, `won == (pick == actual)`, no duplicate league/date/pair, none published at or after kick-off except 1,620 `legacy-unverified` rows with no publish stamp (by design). Sports 2,962 rows: winner and `ok` agree with the score on all, no tie graded, no pick published after the start, 29 void (23 not played, 6 ties). Tennis 1,582 graded, 26 void; walkovers and cancellations void, retirements graded (the result stands), as in the 3 Dec audit.

Handling re-read: `sports.NOT_PLAYED` statuses, ties void, tennis walkover by note or status void, an unplayed priced pair void. `tests/test_grading_unplayed.py` (3 Dec) pins these and still applies. Tennis was not re-checked against an outside source this run (the 18 Nov first-set retirement policy question is still Douglas's).

**Not changed:** any grader, model, record file.

## Grading audit, 18 Dec 2026 (Susie, Results Auditor)

**Outcome: report only. No grading bug found, no code change.** The evidence does not fail a gate; there was nothing to fix.

Independent source: ESPN's public scoreboards (reachable from the sandbox today). Sample 283 graded results, 13 to 18 Dec:

- Football: 134 graded rows matched by normalised club names to ESPN's `soccer/all` board. **133 agree on the full-time score.** The one difference is es.w1 Granada v Athletic Club (13 Dec, 0-2 graded): my lookup matched ESPN's men's Granada v Athletic Club of 17 Dec (0-6), a different fixture on the same names, so a checker collision, not a grading error.
- US sports, college and rugby (12 to 18 Dec, matched by ESPN event id): 114 found and complete, **113 agree on both scores**. VCU 82 Florida Atlantic 71 (neutral site) is listed by ESPN with the sides swapped (FAU "home"); the winner and margin agree, so grading is right. 214 more rows sit on another UTC day than the lookup used (not checked).
- Tennis: 37 graded matches 10 to 18 Dec, 33 matched to ESPN's ATP and WTA boards by player pair, **33 agree on the winner**, 4 not found.
- `periods/sports-check.json` (API-Sports): 171 agree, 3 disagree, all rugby (Racing 92 52-24 Gloucester, Benetton 43-19 Lyon, Cheetahs 26-29 Dragons). ESPN agrees with the graded score on all three; API-Sports is the one off (52-22, 36-19, 19-29). Winners agree in each, so no grade is affected.

Whole-file consistency, every row: football 19,772 graded, `actual` matches `result`, `won == (pick == actual)`, no scoreline over 15 goals, no duplicate league/date/pair, none published at or after kick-off except `legacy-unverified`. Sports 3,323 rows: winner and `ok` agree with the score on all, no pick published after the start, 6 ties and 23 not played void. Tennis 1,642 rows: winner is one of the pair and `ok` agrees on all; 26 void (12 walkovers by note, 14 where the priced pair did not play, each read by hand and correct); retirements graded by design.

Handling re-read (`sports.NOT_PLAYED`, ties void, tennis walkover by note, `played_by_both`): unchanged and pinned by `tests/test_grading_unplayed.py`. The 18 Nov first-set retirement policy question remains Douglas's.

**Not changed:** any grader, model or record file.

## Grading audit, 25 Dec 2026 (Susie, Results Auditor)

**Outcome: report only. No grading bug found, no code change.** The evidence does not fail a gate; there was nothing to fix.

Independent source: ESPN's public scoreboards (reachable). 

- Football: graded rows dated 20 to 24 Dec matched by normalised club names to ESPN's `soccer/all` board (130 completed events that day set). **53 matched, 53 agree on the full-time score, 0 differ.**
- US sports and college (19 to 25 Dec, matched by ESPN event id): 49 found and completed, **48 agree on both scores**. George Washington 78 Utah State 66 (neutral site) is listed by ESPN with the sides swapped; winner and margin agree, so grading is right (same pattern as VCU on 18 Dec). 321 more sit on another UTC day than the lookup used (not checked).
- Tennis: 93 graded matches from 1 Dec, every `winner` is one of the pair, `ok == (pick == winner)` on all, and the winner is the first-named player in ESPN's note on all. 2 retirements graded (the result stands, by design), 0 void in the range. Total void 26 unchanged.
- Football whole-file: 20,800 graded, `result` agrees with `actual` on all (0 bad). The record's `score` is the predicted scoreline, `result` the actual one; they differ by design.

Handling re-read: `sports.NOT_PLAYED`, ties void, tennis walkover/cancel void, `played_by_both`: unchanged, pinned by `tests/test_grading_unplayed.py`. The 18 Nov first-set retirement policy question remains Douglas's.

**Not changed:** any grader, model or record file.

## Grading audit, 1 Jan 2027 (Susie, Results Auditor)

**Outcome: report only. No grading bug found, no code change.** The evidence does not fail a gate; there was nothing to fix.

Independent source: ESPN's public scoreboards (reachable).

- Football: 276 graded rows dated 27 Dec to 1 Jan; 93 matched by normalised club names to ESPN's `soccer/all` completed events. **93 agree on the full-time score, 0 differ.**
- US sports, college and rugby (28 Dec to 1 Jan, matched by ESPN event id, day and day before): 211 graded rows with a score, 72 found completed on ESPN, **72 agree on both scores** (either orientation, for neutral-site listings). 139 not found by the lookup (other UTC day or feed), not checked.
- Tennis: 10 graded (non-void) matches since 28 Dec in the record; 32 graded-row to ESPN ATP and WTA board matches by player pair, **32 agree on the winner**. 0 retirements in the range, void total 26 unchanged.
- Total independently checked: 197 results, 0 disagreements.

Handling re-read (`sports.NOT_PLAYED`, ties void, tennis walkover/cancel void by status or note, `played_by_both`): unchanged, pinned by `tests/test_grading_unplayed.py`. The 18 Nov first-set retirement policy question remains Douglas's.

**Not changed:** any grader, model or record file.
