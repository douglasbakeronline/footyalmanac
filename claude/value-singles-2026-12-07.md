# Value singles: Tony Bloom's rule on the site's own record (7 Dec 2026)

Douglas, 7 Dec 2026, after two lost eight-folds in a weekend: "Can you research
Tony bloom and his approach", then "Yes" to testing a Bloom-style rule on the
ledger: singles only, where model and price disagree, read by return.

Advisory read. No rule, page, model or record changed. A read of the
scoreboard (rule 1: nothing fitted on it): it can show a rule lost, it cannot
prove one wins.

## What Bloom does, as reported

Starlizard builds its own price for every game (match-watchers logging chances,
contacts for team news, a model that prices every scoreline and gives a fair
Asian handicap), and the syndicate bets a single wherever that price and the
market's disagree: late, sized to what the market will take, for a penny to
three pence in the pound on huge turnover. No accumulators. (Business Insider,
2016; Racing Post, 4 Dec 2025.) The method rests on one thing: his price is
better than the bookmaker's.

## The test

`tools/value_singles.py`. The first test here that bets every outcome, not
only the model's pick.

- **Football**: every graded fixture whose archive row carried a bookmaker
  line (`predictions/<day>.json` `market`: fair chance, average and best price
  for home, draw and away), one row a fixture, its latest copy published
  before kick-off, blind-spot and unrated rows out. 6,453 fixtures, 11 Sep to
  7 Dec 2026.
- **The rule**: a single on any outcome where the model's chance times the
  best price is 1.05 or more.
- **Other sports**: the ledger keeps the pick's price only, so the model's
  pick alone, first pre-start price.
- **Handicaps**: no Asian handicap prices are kept. Draw no bet (the level
  handicap) and double chance (a half-goal start) from `markets-record.json`'s
  own value rule stand in.

Level stakes; p(loss) resamples whole days.

## The read

The bookmakers are the better forecaster on these fixtures: log loss 0.9756
against the model's 1.0005. Everything below follows from that.

Football, value 5%+ at the best price:

| Cut | Bets | Won | Model expected | Units | A bet | p(loss) |
|---|---|---|---|---|---|---|
| All, best price | 5,409 | 1,349 | 1,796 | -653.5 | -12.1% | 1.00 |
| All, average price | 5,409 | 1,349 | 1,796 | -861.3 | -15.9% | 1.00 |
| Home | 2,117 | 691 | 893 | -170.8 | -8.1% | 0.99 |
| Draw | 1,840 | 383 | 506 | -240.0 | -13.0% | 1.00 |
| Away | 1,452 | 275 | 397 | -242.7 | -16.7% | 1.00 |
| The bookmakers' favourite | 908 | 434 | 502 | -13.6 | -1.5% | 0.65 |
| Not their favourite | 4,501 | 915 | 1,294 | -639.8 | -14.2% | 1.00 |
| Priced 2.00 to 3.00 | 1,009 | 412 | 474 | +7.5 | +0.8% | 0.41 |
| Priced 3.00 to 5.00 | 2,598 | 594 | 810 | -342.8 | -13.2% | 1.00 |
| Priced 5.00 and over | 1,500 | 173 | 313 | -302.9 | -20.2% | 1.00 |

The bigger the value the model sees, the worse the bet: 20%+ value 2,245 bets,
412 won against 685 expected, -17.6%. October -16.1%, November -12.3%,
December -6.8%; September's 257 bets about level.

Other sports, value picks: college basketball 404 bets, 204 won against 300
expected, -15.2% (p(loss) 1.00); NBA 32 bets -27.2%; tennis 30 bets -9.1%;
college football 85 bets +3.8% (p(loss) 0.32, nothing in it); NFL and rugby
too few to read.

Handicap stand-ins, the model 5+ points above the bookmakers, best UK price:
draw no bet 1,417 bets -3.9% (p(loss) 0.99), double chance 1,163 bets -2.6%
(0.92). Of the ten football markets only both teams to score is not behind
(401 bets, +1.5%, p(loss) 0.38: level).

The mirror, the model's own pick at 60%+ by its lead over the bookmakers:

| Model v bookmakers | Bets | Won | Model expected | A bet (best price) | p(loss) |
|---|---|---|---|---|---|
| 5+ under | 205 | 163 | 136 | -3.4% | 0.85 |
| 0 to 5 under | 197 | 145 | 136 | -3.4% | 0.79 |
| 0 to 5 above | 226 | 169 | 158 | +3.0% | 0.21 |
| 5 to 10 above | 225 | 150 | 159 | -3.0% | 0.78 |
| 10+ above | 159 | 93 | 110 | +0.9% | 0.44 |

## What it says

- **Bloom's rule needs a price better than the market's, and the site's is
  not.** Where the model and the bookmakers disagree, the bookmakers are
  right: 1,349 winners where the model expected 1,796. Betting the
  disagreement is betting the model's mistakes. This is the Bookies mark and
  `claude/model-above-market-2026-11-30.md` again, now on every outcome and
  6,453 fixtures.
- **Draws and outsiders are where it loses most.** Nearly all the loss is on
  outcomes that are not the bookmakers' favourite. The site should never tip
  a draw or an outsider on "value".
- **Handicap lines do not rescue it.** The same disagreement on draw no bet
  and double chance loses less a bet, because those prices carry less margin,
  and still loses.
- **The one band not behind is where the model and the bookmakers agree** (a
  60%+ pick, the model no more than 5 points above them): the Edge flag's
  zone, and still unproven on this sample (p(loss) 0.21). The Edge flag's
  five-season read (`claude/edge-accas-2026-11-10.md`) is the evidence for
  it, not this.
- **What the site can take from Bloom is not his rule.** It is the habits
  that need no better price: singles and short slips, the best price on
  offer, bets placed late once team news is in (the context desk), and no
  long accumulators of short favourites.

## What would reopen it

A model that beats the bookmakers' log loss on the same fixtures. That is a
bookmaker blend (the market as a model input), which the standing decision
rules out; it is Douglas's call and not built.

## Not changed

Any Card rule (`CARD_RULE` 14), any model number, the page, any record.
