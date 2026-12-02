# The emails' Edge picks named the opposition's price, and never settled on the Mailer tab (2 Dec 2026)

## What was wrong

`mailer.edge_picks` built each Edge pick as `{"pick": ..., "opp": <opponent name>, ..., **edge}`.
The board's `edge` dict carries the opposition's **price** under the same key `opp`
(`groupings.edge_flag`), and being spread last it overwrote the name. So since the
emails began (23 Nov 2026):

- every Daily List email's Edge section read "Fenerbahçe **v 9.86**" and
  "... bookmakers 78%, Sports Almanac model 80%, 9.86 priced 9.86";
- `mailer.snapshot` kept that price as `opp` in `mail-archive/<day>.json`;
- `mail_page.from_sent` looked the sent pick up in `record.json`'s edge days by
  `(date, pick, opponent name)`, never found it, and every sent Edge pick stayed
  "open": the Mailer tab and the deploy log read Edge 0/6 on 29 Nov (5 won on the
  record), 0/10 on 28 Nov (7 won), 0/3 on 30 Nov (1 won). The week's Edge
  sparkline counted nothing staked on a sent day.

Nothing graded, staked or archived by the build was touched: `record.json`'s
`edge` record, the Bets tab's Edge picks and their tracker were right throughout.

## The fix

- `mailer.edge_picks` spreads the edge dict first: `opp` is the opponent's name,
  the price is `oppOdds`; the email's detail line reads `oppOdds`; the snapshot
  keeps both.
- `mail_page.edge_results` keys the record's Edge picks by `(date, pick)` with the
  opponent's name and price (`p[6]`); `edge_match` takes the one whose name
  matches, else whose price matches (a snapshot from before 2 Dec kept only the
  price), else the only pick of that name on the day. `edge_upcoming` adds the
  board's unstarted Edge picks from `data.json`, ungraded, so an open pick from an
  old snapshot is still named. The sent archive files are not rewritten.
- `renderMailbox` leaves out "v" when no opponent is known.

Re-run on the committed files (2 Dec): 30 Nov Edge 1/3, 29 Nov 5/6, 28 Nov 7/10,
matching `record.json`.

Tests: `tests/test_mailer.py` `EdgeOpponent`, `tests/test_mail_page.py` (an old
snapshot settled and named; an open one named from the board). Both fail on the
old code.
