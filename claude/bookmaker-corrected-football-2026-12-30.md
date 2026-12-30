# The reserve's price line, football rated from the bookmakers, the doubt mark and Scale's 1.30 limit (30 Dec 2026, evening)

Three reserve picks lost at midday on 30 December (Svay Rieng 73% v the bookmakers' 62%, Kuching 73% v 67%, Shabab Al Ahli 76% v 60%). Douglas asked for a full investigation, was shown four changes with their numbers, was told the second reverses his rule that no bookmaker number goes into football, and answered "Yes, all four". All four apply to games from UK day 31 December (`agree.PAGE_FROM`, `scale.CAP_FROM`); no past pick, number or grade moves.

## What was found

Picks at 70%+, every sport, latest copy published before the start:

| | Nov | Dec |
|---|---|---|
| Bookmakers 10+ points under the model | 136 of 244 (56%) | 78 of 129 (60%) |
| The page with the reserve line below | 873 of 961 (90.8%, 32 a day) | 713 of 793 (89.9%, 26 a day) |

The page without the line landed 84% in December (34 a day). The 1.30 line was chosen after seeing November and December, so it was read on five past football-data seasons as well: about 83% with it against 79% without. Much of the all-sport figure is college basketball at very short prices. Smaller leagues as a group are not the fault (547 of 690, 79% v 77% quoted), and leaving out "bad" leagues worked only on the season it was chosen from.

## 1. The reserve (`agree.on_page`)

A clean pick off the list is in the reserve when it is priced `RESERVE_ODDS` (1.30) or shorter, or when nobody has priced it and the site rates it `RESERVE_ALONE` (85%) or more. The rest stay on their sport's tab. It is applied to the `reserve` flag itself, so the list, the glance, the emails, the context desk and the record all read one thing; `clean` keeps the old meaning so a later price can bring a pick back. The list's own rule is unchanged and still reads the model's own number (`own`) beside the bookmakers'.

## 2. Football's number (`learn.rate3`, `agree.rate_football`)

League games (families `football-core` and `football-wider`) take the bookmakers' three chances, margin out, at the learning loop's weight: 1.00 for both, on through its walk-forward gate (core 4,686 priced, wider 5,984 priced, +0.0211 log loss on 5,646 judged, p(worse) 0.00). Cups gain on every pick but have only 155 judged at 60%+ (250 needed), so they stay on the model. A row keeps the model's own under `model` and what moved it under `rated`, as college basketball has since 9 December. The learning loop, the markets, the Edge flag, the Card's replay legs and every slip read the model's own number, so nothing learns from its own output; the ledger tools (`market_gap.own_row`) do too. A game priced by no feed the build reads, or with unrated sides, stays on the model. The live correction (the other half of the loop) has no football hook.

Both together, the real code over November and December's archived football (league games, 70%+): the reserve line alone 158 of 193 (81.9%, about 3.4 a day); with the corrected number 275 of 329 (83.6%, quoted 78%, about 5.7 a day), because it also brings in favourites the model had underrated. The weight was learnt on this record, walk-forward, so expect a little less.

## 3. No Strong, Banker or slip leg the bookmakers doubt (`agree.mark`, `doubt`)

Where the bookmakers are 10+ points (`DOUBT`) under the model's own number, any sport: Strong shows and grades as Firm, college basketball's Banker as Solid, the news check's "Checked: clear" as "No bad news found, but the bookies doubt it", no ⭐, and the Daily 2x, the List card, the briefing's treble and Scale's groups refuse the leg (`groupings.book_doubt`). News-check "bankers" with that gap landed 9 of 18; the others 229 of 254.

## 4. Scale (`scale.LEG_MATCH_MAX`, rule 5), on trial

Every group leg must be a pick priced 1.30 or shorter to win its match, and not doubted; an unpriced leg is left out. Legs under the line landed their Scale bet about 76% of the time, longer ones 52%. Whole groups did not clearly improve, so groups under it are tallied apart (`scale.json` `trial`). On December's archive about 25 of 31 days would still have had a group. `BET_RULE` 4 keeps frozen and replayed days as they were.

## Watch

- Page picks at 70%+: under 85% over a full week (all sports) or 75% over a month (football) is lower than chance explains.
- The learning loop switches the football weight off by itself if its gate fails.
- Scale's trial at 30 settled groups.

**Roll back.** Football's number: empty `learn.MARKET_HOOKED`. The reserve line: `RESERVE_ODDS = 99`, `RESERVE_ALONE = 0`. The doubt mark: `DOUBT = 1`. Scale: `LEG_MATCH_MAX = 99`. All: `git revert`.
