# Card legs with the opposition priced 6 to 9: the third live read (29 Dec 2026)

Task (HQ planner, 29 Dec): live Card legs with the opposition priced 6 to 9
since 6 Nov, 13 of 22 landed (59%) v 15.8 expected (72% quoted), z -1.3. Same
question as `card-opp-6to9-live-2026-12-10.md` (10 of 17, z -1.2). Live record
used only to locate the gap (Rule 1).

## Read

- The live shortfall is the same size as at 10 Dec (59% v 72%, z about -1.2 to
  -1.3), now on 22 legs, far under the 100-leg gate and a quarter non-football.
- The history read stands unchanged (10 Dec table, `card-legs-history.json`):
  football 6-9 legs land 73.3% v 67.5% modelled pooled over 322 legs (p 0.007),
  7-9 land 77.1% v 68.3% (201 legs), 9+ 83.3% v 72.6%. Only the thin 6-7 slice
  (check season, 18 legs) matches the live run. `opp7` (`card-m7opp7-2026-12-12.md`)
  and `m7opp5` / `m7opp9` (`card-m7opp-2026-11-15.md`) are the registered
  variants; none passed the gate on both seasons and the pool.
- The live legs do not agree with the seasons, and 22 legs is within noise of
  them. A floor at 7 would drop legs that landed above the model in both seasons.

## Not acted on

The Card was stopped on 24 Dec 2026 (`groupings.CARD_ON` False,
`claude/card-stopped-2026-12-24.md`); no session changes a Card constant or
acts on a Card tripwire without Douglas. Nothing builds a group for a rule
change to improve. Dredging the live record for a losing class and replaying
a rule that drops it would fit on the scoreboard (Rule 1).

If the Card is turned back on, re-read at 100 pool legs in the 6-9 band
before touching `CARD_MODEL_OPP_MIN`.
