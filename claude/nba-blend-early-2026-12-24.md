# The NBA rated at a blend of the model and the bookmakers' line, ahead of the gate (24 Dec 2026)

Douglas, 24 Dec 2026, on a night of NBA upsets: "The low accuracies all came
through and the higher ratings all were in losing positions." Shown the review
and asked whether to switch the learning loop's bookmaker blend on for the NBA
before its 250-game minimum: "Fine, just for NBA, just for basketball."

**Not a gate pass.** The owner's call, for the NBA alone. College basketball
already takes the bookmakers' line through the ordinary gate.

## The evidence on 24 Dec

`learn.py`, walk-forward, each day rated from the days before (234 priced NBA
games, the first 100 not judged):

| Read | Judged | Gain a game | p(worse) |
|---|---|---|---|
| Every game | 134 | +0.0133 | 0.04 |
| Model at 60%+ | 89 | +0.0061 | 0.24 |

Weight 0.60. Only the sample is short of the gate today; at 60%+ p(worse) also
stood at 0.33 on 22 Dec, over the 0.30 line. Priced picks the model rated 5+
points above the bookmakers: 49 of 88 landed (56%), model 68%, bookmakers 57%.

It would not have saved 23 Dec: the bookmakers had the Knicks at 74%, the
Celtics 79% and the Heat 75%. It moves the Lakers 73 to 65, the Thunder 70 to
62 and the Cavaliers 59 to 72.

## What it does

`learn.EARLY = {"nba"}` and `early_on`: the weight is applied while the
replay's gain is at or over 0.0005 on every game and at 60%+. p(worse) is not
asked while early, so that it does not flick on and off around 0.30. It goes
off on the first day either gain falls under. Once today's read and last week's
both hold 250 judged games, on every game and at 60%+, the ordinary gate
decides alone. `learning.json` marks it `early`, the build log "ON (early, the
owner's call)". A change to `EARLY` is decided afresh, not held to the day's
first decision.

## What a reader sees

An NBA game with both money lines on ESPN is rated at the blend; the row shows
"Model NN" when that is 5+ points from the model, and the open row says how
much is the line. A game with no line keeps the model. The cards still read the
model's own number (`groupings.model_p`). The list bar stays 80%, so a pick can
join or leave the list as its line appears.

## Roll back

Take "nba" out of `learn.EARLY` (the next build's `learn.py` switches it off
and the one after rates from the model), or `git revert` the merge.
