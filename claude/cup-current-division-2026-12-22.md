# Cup sides rated in this season's division (22 Dec 2026)

Douglas, on Barnet v Leicester City (EFL Trophy): "This looks wrong to me."
It was. Leicester showed as a Championship side on 12-16-18, no form, no games
played. They were relegated and are 19 games into League One.

## Cause

A cup has no table, so `build.domestic_of` finds each side's division from the
prior seasons, and `rating_for` then looked for this season's games in that
same division. A club promoted or relegated in the summer is not in that
table, so every one of its cup ties was priced on last season alone. League
fixtures were never affected: they carry their own division and
`transfer_rating` moves the prior across.

## Change

`build.cup_division` (pure, tested) finds the division a cup side plays in now:
only when its old division's table has started without it, and exactly one
other division of the same country holds it. Anything unclear stays as before.
`cup_side` then sends it down the league-fixture route: prior carried across,
this season blended in. The row's chip and team sheet name the current
division, and "came up from / down from" is judged against it, not the cup's
tier. `cup_replay` uses the same division (`CUP_REPLAY_VERSION` 6).

## Evidence

Graded cup ties 2 Oct to 20 Dec 2026, each repriced as of its own morning, old
code against new: 518 priced, 48 changed. On those 48 log loss 1.0817 to
1.0539, p(worse) 0.18; right picks 21 of 48 both ways. The other 470 are
identical. Shipped on that as a bug fix (the data was missing), under the
250-fixture gate. Offline build: no football-data
prior fill, no API-Football leagues, cup calibration not refitted.

Read again after the deploy on the live build's own cup replay, before and after (`current/af-cup-replay.json`, versions 5 and 6): 2,995 ties, 576 changed,
log loss 1.0419 to 1.0200, p(worse) 0.04, right picks 281 to 293. That clears
the gates (250 fixtures, p(worse) 0.30, gain 0.0005).

Barnet v Leicester, live: 45 / 26 / 29 to 47 / 26 / 27 (offline, on one set of
data, 42 / 27 / 31 to 43 / 27 / 30). Leicester now read 1.53 points a game over
19 with the last five shown. (This note first set the live number before
against the offline one after and called it a fall; it rose.) The bookmakers make Leicester
about 56%; that gap is the model's, not this fault.

## Seen and left

`sources.match_team`'s containment match reads "Bury" as "Shrewsbury Town" (a
FA Cup tie was priced on Shrewsbury). The matcher serves every feed, so a word
boundary guard needs its own audit.
