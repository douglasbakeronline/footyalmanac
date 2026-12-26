# Data integrity: where this season goes missing

The board draws on two sources, and nothing in the build used to notice when
they failed to meet. This is the record of what that cost and what now guards
it. Every fault below had the same symptom: a club with no matches played, a
blend that fell straight through to last season, and a fixture priced and
published looking entirely normal.

## The two sources

- **openfootball** supplies last season for most competitions and the *whole*
  current season (played and unplayed) for ten European leagues plus Brazil.
  It spells clubs out in full: *FC Bayern München*, *Bayer 04 Leverkusen*,
  *FC Internazionale Milano*.
- **The live scoreboard** supplies fixtures for the other 61 competitions and
  for every cup tie. It abbreviates: *Bayern Munich*, *Bayer Leverkusen*,
  *Inter Milan*. It serves one date at a time and has no "give me the season"
  call.

A cup tie is rated against the club's **domestic** league, so a Champions
League fixture arrives carrying the live source's spelling and then has to be
found in a table keyed by openfootball's.

## Faults found, September 2026

**1. Unrated rows that were rated.** `team_block` looked up the prior-season
table with the unresolved live-source name. Clubs whose rating had just
resolved correctly were still marked "no season on file", which flagged the
fixture, demoted it a confidence tier under Celtic's Law and threw away its
form.

**2. Twenty-five leagues with ratings and no findable clubs.** `team_pool`
indexed only the most recent prior season while the ratings code fell back to
the older one when the newer was missing. Mexico, Ukraine, Czechia, Azerbaijan
and 21 others had ratings computed that no club could ever be matched into.
Fixing the fallback took the rated pool from 636 clubs to 981.

**3. Every European tie priced on last season.** The current-season table and
the shrunk current ratings were both looked up under the live-source name.
`cur_tables['de.1']['Bayern Munich']` returned nothing, `played` came back 0,
`blend()` returned the pure prior season. A Champions League tie saw P0 for
all four German clubs before the fix and P2 with real form after it.

**4. Founding years.** openfootball writes the year into the name where the
live source does not. Containment matching cannot see through a token wedged
into the middle, so *Bayer Leverkusen* never reached *Bayer 04 Leverkusen*.

**5. Cup ties never reached a domestic league at all.** `h_src` resolved the
club's division with a raw `last_league.get(name)`, no name matching, so every
club the live source spells differently missed. The tie fell back to the cup's
own code and both sides came out unrated. Both callers now go through
`domestic_of`.

**6. The live-sourced competitions had no current season whatsoever.** The
biggest of the six. `fetch_espn` was only ever asked for the fixture window,
today and the next few days, so every row it returned was a match not yet
played. `cur_tables[code]` for those 61 competitions was built from an empty
list. Greece, Mexico, MLS, the J-League, the Nordics: all priced on last year
and nothing else, all of the time. Faults 1 to 5 were the same failure through
a narrower door.

## Why it stayed hidden

None of these raised an error. The only visible symptom was a scatter of
"not rated — no season on file" rows, which read as missing data rather than
as a matching failure, and fault 6 did not even produce those where a prior
season existed.

**Rule taken from this: a name mismatch, or a missing current season, must
fail loudly or it will not be found.**

## The season-so-far cache

`sources.topup_current` walks a live-sourced competition's season a day at a
time into `current/<code>-<season>.json` and tops it up on each build.

- First walk is roughly 100 days per competition, six competitions at a time.
- After that it re-asks only the last **3** days (`RESCAN`), because a
  scoreboard corrects a scoreline, finalises an abandoned match, or fills in a
  game that was still in progress when yesterday's build ran.
- `deploy.yml` commits `current/` alongside the prediction archive. Without
  that every run redoes the whole walk.
- Results are merged with, not substituted for, whatever the fixture list
  carried, so a result that landed since the last top-up still counts.
- `build.py --no-topup` skips it, for a fast local build.

Verified against a simulated scoreboard: a Greek tie went from `played=0`,
unrated, no form and a Celtic's Law flag, to P4 with real form on both sides.
The second build fetched 4 days instead of 101 and produced an identical
table.

## What guards it now

`nametest.py`, run by `deploy.yml` **before** the build, so a bad change stops
the publish rather than reaching the board:

1. Known live-source spellings resolve to a club **and** that club has matches
   played behind it. An empty record is the exact symptom, so a match alone is
   not enough to pass.
2. No club in the rated pool resolves to a **different** club. A missed match
   leaves a visible gap; a wrong one prices a fixture with someone else's
   rating and says nothing. Currently 981 clubs, 0 resolving elsewhere.
3. Clubs separated only by a founding year stay apart — *CSKA Sofia* and
   *CSKA 1948 Sofia* are different clubs in the same city.

When a "not rated" row turns out to be a name mismatch, add the spelling to
`LIVE_NAMES` as well as fixing it, so it cannot come back.

## Matching rules, in order

`sources.match_team` is deliberately conservative and refuses rather than
guesses:

1. Exact name.
2. Exact normalised form. Normalisation strips accents and generic tokens
   (*FC*, *CF*, *SC*, *calcio*), then applies **aliases first, city exonyms
   second**. The other order turns "Inter Milan" into "inter milano" before
   the alias fires, and it then matches whatever else is in Milan — this
   happened, and resolved Inter to AC Milan.
3. Containment, with two guards: a candidate reducing to a bare city name
   identifies nobody, and more than one candidate means unmatched.
4. Last resort, containment with founding years stripped from both sides.
   Both guards still apply.

Stripping years belongs at step 4, not in the normalised form: as a
normalisation step it collapses the two CSKA clubs into one.

## Still open

- The 45 competitions with no **prior** season still need
  `backfill.py --probe` to prune dead slugs, then `backfill.py --season 2025`
  / `--season 2025-26`. The current-season cache does not replace this: a club
  three games into a season is still mostly its prior rating. Until then those
  fixtures carry a placeholder 1.00/1.00 and are flagged unrated.
- Whether genuinely-unrated rows should keep competing for the top of the
  board on raw confidence. They currently do, by an explicit choice in the
  code, and a placeholder rating can produce a confident-looking number off
  nothing. Douglas's call.


## 30 September 2026: gender, country and continent in club lookup

Roma women v Barcelona women (UWCL) was priced off men's Serie A Roma and
Ecuador's men's Barcelona SC. `build.domestic_of(team, comp)` now resolves a
name only among leagues where `engine.eligible_league(src, comp)` holds: same
gender (`engine.WOMEN_CODES`), and for a cup the cup's country or, for
continental cups, its confederation (`engine._CONFED`, by iso). League
fixtures use their own league first; remaining clashes take the higher
strength. Nothing eligible means unrated, which the publish gate withholds.


## 4 October 2026: duplicate league feeds

Audit of `predictions/2026-10-04.json`: no exact or reversed duplicates, no
unrated rows. One real fault: `af.203` (API-Football Super Lig) repeated
`tr.1`, so four fixtures were priced twice under different spellings
(Kasimpasa / Kasımpaşa), which exact-name checks cannot see; compare kickoff
times. `engine.AF_DUPLICATES` now keeps it out of `build.CODES`, and
`nametest.py` guards it. Of 227 `af-leagues.json` leagues it is the only live
overlap; `af.144` (Belgium) and `af.202` (Tunisia) would overlap `be.1` /
`tn.1` if those ever carry fixtures. Same-name clubs in different countries
(Al Arabi in three Gulf leagues, Police in Uganda and Kenya, Andorra the club
v the nation) are distinct, not matches. 42 rows carry a UTC kickoff on the
next day from their row date (Americas evenings); left as the local-day
convention.


## 12 October 2026: fixture audit, rescheduled games leave stale rows

Audit of `predictions/2026-10-12.json` (2,014 rows, dated 12-18 Oct). Clean:
no exact or reversed duplicates, no club playing twice on one date in one
league, no unrated rows, no kick-off earlier than its row date, no two feeds
repeating a fixture (`AF_DUPLICATES` holds). 19 rows have no kick-off (Brazil
Serie A) and are dated by day. Same-name clubs on one date (Santos in Brazil
and Mexico, Platense in Argentina and Honduras, Liverpool in England women's
and Uruguay, Barcelona in Ecuador and Spain women's, San Miguel, Sandviken,
Atenas) are different clubs, each priced inside its own league, so nothing
forced and no `LIVE_NAMES` change.

One real finding, not fixed: `build.archive_predictions` keys rows on
`(league, date, home, away)`, so when the source moves a game the old-date row
stays beside the new one. Llerenense v Puebla Calzada (af.452) and Atletico
Mineros v Velarde (af.441) sit under both 17 and 18 Oct, the earlier build
carrying the 18th (01:21 UTC) and the later one the 17th (13:11 UTC). Across all 2026
archives: 46 such pairs, 4 touching a list or reserve flag. The site is built
from the current fixtures, so the page is right; the stale row never gets a
result on its date, so it is not graded as a hit or miss. Open question for
Douglas: drop an unplayed row when a later build moves the same
(league, home, away) to another date. It touches the archive and the
scoreboard, so it was left alone. Check first that stale rows do not inflate
the pending count in the records.

## 21 October 2026: fixture audit, Tanzania and Leatherhead double-booked, case-variant spellings

Audit of `predictions/2026-10-21.json` (1,999 rows, dated 21-27 Oct). Clean:
no exact, reversed or accent/case-folded duplicates, no unrated rows, no
kick-off earlier than its row date, no fixture repeated across two feeds
(`AF_DUPLICATES` holds; `nametest.py` passes). 29 rows have no kick-off and
are dated by day. No `LIVE_NAMES` change needed; `match_team` maps
`EAST BENGAL`, `KYOTO SANGA` and `VIKING FK` onto the right clubs.

Findings, none fixed (no network or API key in this run, so the source could
not be re-read, and a guessed fix would break Rule 6):

1. **Clubs playing twice at one kick-off.** af.567 (Tanzania) on 24 Oct 13:00
   UTC: Young Africans v Tabora United, Dodoma Jiji v Young Africans, Singida
   Black Stars v Tabora United. en.7i on 27 Oct 19:45 UTC: Welling United v
   Leatherhead and Leatherhead v Wingate & Finchley. A club cannot play two
   games at once, so at least one date or time in each set is the source's
   placeholder. The Tanzania set has been in every archive since 19 Oct, so
   it is the source, not a build glitch. None is on the Daily List
   (the list pick in af.567 is Young Africans v Mashujaa, 27 Oct, a different
   day). Whichever row is wrong will not be graded on its date.
2. **Rescheduled games leave a stale row** (same cause as 12 Oct): uy.1
   Defensor Sporting v Racing (23 and 24 Oct), fr.2 Montpellier v Red Star
   (24 and 26 Oct), and six Spanish and Greek lower-league games (24 and 25 Oct).
   The later build moved each; the earlier row is unplayed. None carries a
   list flag. Still the open question from 12 Oct.
3. **Case-variant spellings split a fixture in the 18 Oct archive.** Four
   fixtures (Churchill Brothers and Inter Kashi v East Bengal, Kyoto Sanga v
   Kashima Antlers, Aston Villa v Viking FK) sit twice, once as
   `EAST BENGAL` / `KYOTO SANGA` / `VIKING FK`, published 09:38, 14:57 and
   19:15 UTC, between builds with the normal spelling. The two spellings were
   priced differently (Viking FK home 73.8% v 57.5%; East Bengal rows flagged
   `celtic` on the upper-case copy only), so the upper-case source gave a
   worse read. `archive_predictions` keys on the exact spelling, so both
   stayed. It has not recurred since 18 Oct (19 to 21 Oct clean). Open
   suggestion: fold case in the archive key and the within-build backstop in
   `build.py`. It changes the archive and scoreboard, so it is left for
   Douglas; the cause (which source emitted upper case) is unknown.

## 28 October 2026: fixture audit, one home/away flip in Ukraine

Audit of `predictions/2026-10-28.json` (2,116 rows, dated 28 Oct to 3 Nov).
`nametest.py` passes ("duplicate feeds: 1 skipped", the known `AF_DUPLICATES`
case). Clean: no exact or accent/case-folded duplicates, no unrated rows, no
kick-off whose UTC day differs from the row date (BST ended 25 Oct, so UK
date = UTC date), no club at two kick-offs at the same instant. 19 rows have
no kick-off and are dated by day (e.g. es.1 Racing Santander v Real Madrid,
1 Nov). Clubs appearing twice on one date are all different teams sharing a
name across men's, women's and neighbouring leagues (Nantes, Eibar, Altay,
Manchester United, Arsenal, Sandviken) at different times, not duplicates.

One real finding, not fixed: **a reversed duplicate in af.334 (Ukraine)**.
Chernihiv v Yarud Mariupol' (published 28 Oct 01:22 UTC, home 30.8%) and
Yarud Mariupol' v Chernihiv (published 11:23 UTC, home 54.4%), both 1 Nov
09:00 UTC. The source flipped home and away between builds; the archive keys
on home, away and league, so both stayed. Only one is right. Neither is on
the Daily List (both `below`), so no list pick is affected. This is the
reversed-fixture cousin of the 18 Oct case-variant split. Suggested fix, left
for Douglas because it changes archive keys and the scoreboard: in
`archive_predictions`, treat a same-league, same-date, same-kick-off pair with
swapped teams as one fixture and keep the latest. No matcher or `LIVE_NAMES`
change was needed.

## 5 November 2026: fixture audit of `predictions/2026-11-05.json`

1,830 rows, dated 5 to 11 Nov. `nametest.py` passes ("duplicate feeds: 1
skipped", the known `AF_DUPLICATES` case). Clean: 0 unrated rows, 0 rows whose
kick-off UTC day differs from the row date (UK date = UTC date since BST ended
25 Oct), no club at two kick-offs at the same instant except the cup case
below, no accent/case-folded spelling splits (18 folded duplicates, all with
identical spellings, so the 18 Oct case-variant problem has not recurred).
19 rows have no kick-off and are dated by day.

Findings, none fixed (each needs an archive-key change, which alters the
scoreboard and is Douglas's call, as on 18 and 28 Oct):

1. **18 rescheduled fixtures sit twice**, same league, home and away, two
   different dates (e.g. afc.508 Kaizer Chiefs v Siwelele 6 Nov 17:00 and
   8 Nov 13:00; af.390 Safa v Tripoli 6 and 7 Nov; five Serbian, four
   Zimbabwean, three Russian, two Kenyan games). The row published earlier has
   the old date, the later build moved it, and `archive_predictions` keys on
   `(league, date, home, away)` so both stay. Not always the earlier build
   first: Scotland Mabvuku, Simba Bhora and Kariba (af.401) are the other way
   round (the 22:36 build holds the earlier date). Probabilities are identical
   in both copies. None carries a list flag.
2. **Three af.263 (Mexico) pairs appear with home and away swapped** on
   different dates: Cancun v Piratas (6 Nov) and Piratas v Cancun (9 Nov),
   Durango v Leones Negros UDG (6 Nov) and the reverse (8 Nov), CA La Paz v
   Tlaxcala (8 Nov) and the reverse (5 Nov). Likely legitimate two-leg
   playoff ties, so not duplicates; noted so nobody "fixes" them.
3. **Badajoz v Tenerife, 10 Nov 19:00 UTC, is in two feeds**: `es.cup` (home
   46.1%) and `afc.143` (47.1%). Same tie, two competition codes, neither on
   the list. Cup ties are meant to be rated through `afCup`; the double entry
   would be graded twice if both stay.

Suggested fix (unchanged from 28 Oct): in `archive_predictions`, collapse a
same-league, same-teams pair whose earlier-published copy has not started to
the latest-published copy. Only the future-dated copies matter, so grading of
played games is untouched. No matcher or `LIVE_NAMES` change was needed.

## 13 November 2026: fixture audit of `predictions/2026-11-13.json`

1,153 rows, dated 13 to 19 Nov. `nametest.py` passes ("duplicate feeds: 1
skipped", the known `AF_DUPLICATES` case). Clean: 0 unrated rows, 0 rows whose
kick-off UTC day differs from the row date (UK date = UTC date, GMT), no club
at two kick-offs at the same instant, 10 rows without a kick-off (all br.1
round of 18 Nov, dated by day), no duplicate (league, home, away, date).

Looked at and left alone:

1. **Home/away swapped pairs on different dates (22)**: afcon.q (the 13/14 Nov
   legs v the 17 Nov returns), concacaf.nations, the Colombia v Chile friendly
   and Monarcas v Leones Negros UDG (af.263, 13 v 15 Nov). Two-leg or
   return fixtures, not duplicates.
2. **Same teams, same direction, two dates (2)**: Unisport Bafang v Canon
   (af.411, 14 Nov 17:00 and 15 Nov 16:00; the earlier-published 00:51 copy
   holds the 15th, so it was moved, the known reschedule case of 5 Nov) and
   Tahiti v Cook Islands (friendly, 14 and 17 Nov 05:30 UTC, same publish
   time; a pair of friendlies, both rows from one build, so not a reschedule).
3. **Spelling splits (6 folded names)**: Atlético / Atletico Nacional,
   América / America de Cali, Internacional de Bogotá / Bogota, Alianza
   Atlético / Atletico, Vila Nova / Vilanova, Red Star FC 93 / RED Star.
   Each pair sits in different competitions: the Colombian league and the
   Copa Libertadores / Sudamericana feed (afc.241) spell one club two ways,
   while Atletico Nacional (afc.503, Copa Peru), Vilanova (af.443) and
   Alianza Atletico (afc.1232) are different clubs that happen to fold the
   same. The afc.503 and afc.66 rows are all marked Celtic's Law
   (cup, cross-division) and rated as ordinary low-level sides (Atletico
   Nacional 45.8% at home to Juventud Palmeiras), so none resolved to the
   Colombian club. No forced match, no `LIVE_NAMES` change.

No matcher, `LIVE_NAMES` or `nametest.py` change was needed. A note instead of a
change: the evidence found nothing real to fix. The 28 Oct suggestion (collapse
rescheduled same-teams pairs in `archive_predictions`) stays open, Douglas's call.

## 20 November 2026: fixture audit of `predictions/2026-11-20.json`

1,779 rows, dated 20 to 26 Nov. Clean: no duplicate (league, teams, date), 0 unrated, 0 rows whose kick-off UTC day differs from the row date, 1 row without a kick-off. Same-direction pairs on two dates (15) are all two different matches or reschedules within a league; same-name clubs across competitions (Rangers, Chelsea, Paris, Guadalajara, women's v men's) are distinct.

**One real fault:** `af.144` repeated `be.1`: 9 Belgian Pro League games twice at the same kick-off under different spellings (Genk / KRC Genk, Anderlecht / RSC Anderlecht). The 4 Oct note predicted it once `be.1` carried fixtures. Fixed: `af.144` added to `engine.AF_DUPLICATES` (`nametest.py` guards it). `af.202` (Tunisia) is the sole Tunisian feed (`tn.1` has no fixtures), so it stays. If `tn.1` ever carries fixtures, add `af.202`.

## 27 November 2026: fixture audit of `predictions/2026-11-27.json`

1,657 rows, dated 27 Nov to 3 Dec. Clean: no duplicate (league, teams, date), no same teams and kick-off under two leagues (the `af.144` / `be.1` class stays fixed), 0 unrated, 0 rows whose kick-off UTC day differs from the row date, no spelling split inside a league (names folded to letters). One row has no kick-off (br.1 Chapecoense AF v SE Palmeiras, 28 Nov; Brazil's Serie A is in `AF_UNTIMED`, the Card refuses a leg with no start time).

Same league and teams on two dates (5): SKU Amstetten v SKN St. Polten (27 to 28 Nov), Chernomorets 1919 Burgas v Lokomotiv G. Oryahovitsa (28 to 30 Nov), Sport Huancayo v Universitario (28 to 29 Nov), Yesilyurt v Agri 1970 (27 to 29 Nov), Bamboutos v FAP (28 to 29 Nov, af.813). Each is the known reschedule case: the 15:06-16:07 UTC copy carries the new API-Football date and the earlier copy the old one; no pair is a genuine two-leg fixture. Left alone (the 28 Oct suggestion to collapse them in `archive_predictions` stays Douglas's call).

No matcher, `LIVE_NAMES` or `nametest.py` change: nothing real to fix. A note, not a change, because the evidence found no fault.

## 5 December 2026: fixture audit of `predictions/2026-12-05.json`

1,414 rows, dated 5 to 11 Dec (509 on 5 Dec). `nametest.py` all clear. Clean: no duplicate (league, teams, date) and no same teams and date under two leagues (the `af.144` / `be.1` class stays fixed), every row's date matches its kick-off UTC day.

A club twice on one date (7 cases), read one by one:
- Beerschot VA 5 Dec: Club Brugge II (af.145, Challenger Pro League, 19:00) and Genk (afc.147, 19:45). Different competitions; `afc.*` is a women's feed (Beerschot has both squads). Not a fault.
- Aston Villa 8 Dec (es/eu.cl: Barcelona, a different club pair) and 11 Dec (af.1048, Antigua and Barbuda's Aston Villa v Green City 23:00 and v Grenades 22:00). Barcelona twice is la liga women's v Champions League; Antigua's Aston Villa is a different club from England's, kept apart by league. Not a fault.
- Granada and Eibar 9 Dec: Segunda (es.2) v women's (es.w1). Not a fault.
- **Doubtful, not changed:** National 2 Group C (af.69) 5 Dec lists Toulon v Istres, Istres v Chasselay MDA and Chasselay MDA v Chateauroux, so Istres and Chasselay each play twice the same day (all at 17:00 UTC). It is the same in every archive from 29 Nov, so the feed has carried it for a week. A club cannot play twice, and the sandbox cannot reach API-Football to see which listing is stale; the periods file shows both clubs in this league (and Toulon is a Group D side), so it is likely API-Football's group mixing in one league id. Which copy is right is unknowable here, so nothing is dropped (Rule 6: never force). Result of 5 Dec: whichever fixture is not played will stay ungraded; the nightly ungraded report will show it. A guard that warns when a club has two same-day rows in one `af.*` league would be worth building once the real listing can be read.

No matcher, `LIVE_NAMES` or `nametest.py` change. A note, not a change, because the evidence found nothing the matcher caused.

## 12 December 2026: fixture audit of `predictions/2026-12-12.json`

1,279 rows, dated 12 to 18 Dec. `nametest.py` all clear. Clean: no duplicate (league, teams, date), no same teams and kick-off under two leagues (`af.144` / `be.1` stays fixed), 0 unrated, 0 rows whose kick-off UTC day differs from the row date, no club twice on one date in one league.

Four rows have no kick-off: Porto v Estrela da Amadora, Moreirense v Famalicao, Vitoria Guimaraes v Alverca, Casa Pia v Nacional (pt.1, 13 Dec). Portugal's nominal-time case, not a matcher fault; the Card refuses a leg with no start time.

Same league and teams on two dates (3): Dynamo Kyiv / Livyi Bereh (12 and 13 Dec, opposite home sides: two meetings), Independiente Santa Fe / Atletico Bucaramanga (13 and 17 Dec, opposite home sides: a two-legged tie), and **Chievo v Villa Valle** (af.427, 13 and 14 Dec, same home side, same 13:30 UTC): the known reschedule case. The 00:52 UTC copy carries 14 Dec and the 08:38 UTC copy 13 Dec, so the newer date is the live one. Left alone (the 28 Oct suggestion to collapse them stays Douglas's call).

No matcher, `LIVE_NAMES` or `nametest.py` change: nothing real to fix. A note, not a change.


## 19 Dec 2026 check of predictions/2026-12-19.json (Cory)

1,064 rows, dates 19-25 Dec. Checked: duplicates (same league, same pair), same team twice a day, dates, name matches. nametest.py all clear.
- No same-date duplicates. Teams twice in a day are different clubs or women's v men's sides (Arsenal, Le Havre, PSG, Villa, Palermo), all in different leagues.
- Six pairs repeat in one API-Football league on two dates 1-3 days apart (Cameroon af.813 x4, af.411, Suriname af.568 Voorwaarts v Leo Victor, which was single-dated on 18 Dec). All below the list, none on a card. The feed does not say which date is real, so none is dropped; `build.repeat_pairs` now logs them ("repeat pair:") so a later session can read the API-Football day file when the cache is present. If one date is proved a phantom, drop it in `af_rows_from` only on that evidence.


## 26 Dec 2026 check of predictions/2026-12-26.json (Cory)

495 rows, dates 26 Dec to 1 Jan. `nametest.py` all clear. Checked: duplicates, same team twice a day, kick-off UTC day against row date, repeat pairs.
- No same-league same-date duplicates, no reversed pairs, 0 rows whose kick-off UTC day differs from the row date.
- "Qatar" twice on 27 Dec is two different sides: Saudi Arabia v Qatar (friendly, national team) and Qatar v UMM Salal (afc.677, the club). Left alone.
- **Mufulira Wanderers** (af.400, 30 Dec) has two fixtures at the same 13:00 UTC kick-off (v Chirundu Utd, v Red Arrows), in the file since 24 Dec. A club cannot play twice at once, so one is a feed error; API-Football gives no way to say which, so neither is dropped (Rule 6: no guessing).
- Two repeat pairs in one league, 1-3 days apart (the `build.repeat_pairs` case from 19 Dec): Stade Renard v Aigle Royal de Moungo (af.411, 27 and 30 Dec), Al Talaba v Mosul (af.542, 28 and 29 Dec). Below the list, none on a card.

No matcher, `LIVE_NAMES` or `nametest.py` change: nothing provable to fix. A note, not a change. If a later session can read the API-Football day file, a same-club same-kick-off double booking in `af_rows_from` is the one rule the evidence would support.
