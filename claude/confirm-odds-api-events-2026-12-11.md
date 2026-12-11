# The Odds API's event list confirms a move ESPN says nothing about (11 Dec 2026)

Build session, 11 Dec 2026 03:17 London. No Card rule changed (`CARD_RULE` 14), no model number.

## The read the 10 Dec note asked for

`claude/confirm-espn-beside-2026-12-10.md` made a refused move name what ESPN lists for
either club. Every build since (00:04 UTC deploy of 11 Dec among them) answers the same
way for both games:

- `confirmed nl.1: 0 ... not moved: FC Twente '65 v Sparta Rotterdam board 2027-02-06,
  API-Football 2026-12-13 16:00, ESPN not listed (ESPN lists neither club in its 8 game(s) read)`
- `confirmed sco.1: 0 ... not moved: Saint Johnstone v Rangers board 2026-12-12 15:00,
  API-Football 2026-12-13 12:00, ESPN not listed (ESPN lists neither club in its 4 game(s) read)`

So ESPN is not contradicting API-Football: it has not posted either game for that
weekend (eight of the Eredivisie's nine games, four of the Premiership's six). The name map
is not the cause (no nonsense pairing), and neither are the candidate rules. On the note's
own reading, the 7 Dec path moves them once ESPN posts. Until then both are core-league,
Card-reachable games: Twente v Sparta is off the board altogether (no rating, no price, no
Card or Daily List place) and Rangers sits on Saturday, so the "football moved:" line keeps
it unpriced.

## The change

`build.confirm_moves(second_for=)`: when ESPN lists neither club of a candidate at all, The
Odds API's free event list for the league (`build.odds_api_events`, the
`groupings.ODDS_API_FOOTBALL` key, `/events`, which costs no credit; cached two hours in
`.afcache/oddsapi-confirm-<key>.json`) stands in for ESPN on exactly ESPN's terms: the
ordered pair once within a day of API-Football's listing, 15 minutes or less from its
kick-off, all or nothing on its names (`_map_names`, Rule 6). A row moved this way carries
`confirmedBy: "oddsapi"`, and the log says how many ("N on The Odds API's kick-off, ESPN
listing neither club").

Two independent sources must still agree. What does not change:

- ESPN listing either club otherwise (the reverse fixture, another day, another time, the
  pair twice) still refuses; The Odds API is not asked.
- API-Football alone never moves a row.
- A league with no Odds API key, or no `ODDS_API_KEY`, behaves as before; the refusal line
  says why ("Odds API not read (...)"), or what The Odds API has ("Odds API not listed",
  a time, "listed twice"), or "Odds API names unmatched: ...".

`deploy.yml` passes `ODDS_API_KEY` to both `build.py` steps (the groupings step already had
it). The events endpoint costs no credit, and it is asked only for a league with an
ESPN-silent candidate.

## Tests

`tests/test_confirm_moves.py` `OddsApiWhereEspnSilent` (moves on an agreeing Odds API
listing, refuses on a different time, a silent or empty list, an unread list, unmatched
names; not asked when ESPN lists either club or agrees) and `OddsApiEvents` (rows, cache,
no key, no league key, error). The likely Odds API spellings of both leagues (Twente
Enschede, Feyenoord, Ajax, St Johnstone, Dundee FC) map to the board's clubs.

## What the next CI build should print

`confirmed nl.1: 1 fixture(s) moved ... (1 on The Odds API's kick-off, ESPN listing neither
club)` and no "no row on the board" warning for Twente v Sparta; the same for sco.1 and
Saint Johnstone v Rangers on 13 Dec 12:00. If The Odds API does not list them either, the
line names its answer and the rows stay. Any "Odds API names unmatched" is a spelling for
`LIVE_NAMES` before anything else.

## Also seen in the 00:04 UTC deploy

API-Football is on the Pro plan again ("Pro, ends 2027-01-02, 7,500 calls a day"), so the
office review's renew-or-not task (10 Dec, task 2) has been answered by the renewal.
