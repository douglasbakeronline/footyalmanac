# The learning loop (9 Dec 2026)

Douglas, 9 Dec 2026, after asking how the context check had performed: "Can we
try to improve the rating we give games based on the accuracy so far? I need
this platform to be able to learn from itself continuously and iteratively
improve the accuracy of predictions." Shown four options and what each was
worth: "Build all and merge and push live."

## What was built

| Piece | Where | What it does |
|---|---|---|
| Tags scoreboard | `learn.py` `tags` | Every tag the ledger can tell apart (list, reserve, each sport family and band, football home and away picks, the blind-spot flag, the context check's calls): landed v quoted, z, and a state (`thin` under 50 picks, `under` / `over` at 2 standard errors, else `on quote`), whole record and last 28 days. |
| Live correction | `learn.py` `learn_offset` | One number per family in the log-odds of the model's pick, damped (`RIDGE` 60), learnt from the family's own graded picks. |
| Bookmakers' weight | `learn.py` `learn_weight` | One weight per family on the bookmakers' fair chance where a game had one before the start (football: the archive's `market`; the Elo sports: ESPN's two money lines). |
| The gate | `learn.py` `gate` | Each correction is replayed walk-forward on the family's own record: every past day is rated from the days before it and scored beside the model's own number. On only when the replay passes the site's gates (250+ judged, gain 0.0005+, day-resampled p(worse) 0.30 or less) on every pick AND on picks the model rates 60%+, today AND as the record stood a week ago (rule 5's two passes, read from the record itself). It switches itself off the same way. |
| The hook | `learn.rate`, `sports.rated` | `sports.py` rates every Elo-sport game through it. A row the loop re-rates keeps the model's call (`model`) and what moved it (`rated`: `by` is `bookmakers` at full weight, `blend` at a part weight, `model` for the correction alone). |
| The cards | `groupings.model_p`, `rated_bits`, `rated_p` | A leg is the published pick with the model's own chance for it (`pModel`), so the Card's value demand never compares the bookmakers with themselves; it also carries the page's rating (`pRated`: what the briefing prints and the context check's floors read) and `turned` when the model backs the other side, and no card takes a turned leg. |
| The ledger | `ledger._model_conf`, `slip.py` | A re-rated row keeps the model's chance for its pick (`model`); the slip's "model above the price" veto reads that, not the rating. |
| Fail-safes | `learn.load`, `learn.hold` | A `learning.json` older than `STALE_DAYS` (3) is not applied, so the loop stopping hands every rating back to the model; the file is written whole or not at all; what the first build of a day decides (on or off, the offset, the weight) stands for that day. |
| Weekly refit | `sports.py --refit` | Football's Monday rule for the Elo sports: fitted on the last completed season, judged against the live `sports.json` on this season's games, same gates and honesty guard, written only on a second pass at least `REFIT_DAYS` (5) after the first (`sports-pending.json`). A candidate that would move the sport's Daily List bar, and a sport the site does not publish, are left to `--tune`. `tune.yml` runs it. |
| The page | `ratedChip`, `ratedLine` | A re-rated row shows "Model NN" (what the model alone made the pick) when the two differ by 5+ points or the pick turned round; the open row says where the rating came from. |

`learning.json` is written every build after `ledger.py` and committed with
the archive; `sports.py` reads it on the next build.

## What the record said on 9 Dec

Walk-forward, each day rated from the days before, against the model's own
number (gain is log loss saved a pick; + is better):

| Family | Live correction: all picks / 60%+ | Bookmakers' weight | Priced games judged: all / 60%+ | Verdict |
|---|---|---|---|---|
| College basketball | -0.0006 / -0.0005 | 1.00 | +0.0645 (806) / +0.0693 (639), p(worse) 0.00 | bookmakers' weight ON |
| Football, core leagues | +0.0014 (p 0.07) / +0.0035 (p 0.08) | 1.00 | +0.0269 (3,536) / +0.0361 (512), p 0.00 | both pass, no hook yet |
| Football, wider leagues | +0.0009 / +0.0000 (p 0.48) | 1.00 | +0.0197 / -0.0002 (p 0.50) | off: nothing at 60%+ |
| Football, cups | +0.0007 / +0.0019 | 1.00 | +0.0871 / +0.0166 (132 judged) | off: too few at 60%+ |
| NBA | -0.0008 / -0.0007 | 0.55 | +0.0206 on 39 judged | off: waits for 250 |
| College football, NFL | worse or too few | 0.25, 0.05 | 21 and 0 judged | off |
| Tennis (ATP, WTA) | -0.0011 / about 0 | no price at source | | off |

So one thing changed on the page on day one: a college basketball game with
a money line is rated at the bookmakers' fair chance. That evening's slate,
model against line: New Haven v NJIT 86% to 51%, Michigan State at Maryland
81% to 60%, Toledo 76% to 59%, Fresno State 73% to 54%, Georgia Tech 76% to
90%, Pepperdine 78% to 93%. The top third of 60%+ college picks by the
blended number landed 92.5% against 87.3% by the model's.

Tags off their quote (2+ standard errors on 50+): the reserve (68.9% v 71.2%
on 2,716), college basketball 75-85% (74.2% v 80.0%) and its reserve picks
(68.9% v 73.6%); football core leagues over their quote at 55-65% (64.6% v
59.3%), home and away, and football away picks in the wider leagues. The
context check's calls are all thin.

The weekly refit's first read: no sport's candidate beats what is live (NBA
+0.0003, college basketball p(worse) 0.34, college football and baseball
worse, NFL and WNBA already the fit, rugby's candidate short of beating the
home side on this season's games). Nothing changed, which is the gate doing
its job.

## What I got wrong first

I told Douglas a weekly refit for the other sports "breaks no rule". It does
need one: `sports.FIT` and `CHECK` never move, and `CHECK` was capped at the
first archived prediction on 25 Oct so a refit could never read the live
season. A rerun on fixed windows learns nothing. The refit therefore rolls
the windows (the last completed season, the season being played), which is
rule 3 as football applies it and Douglas's exception to that cap. `--tune`
and its windows are unchanged.

## Douglas's decisions this rests on

- **Rule 1** stands for every model constant. `learn.py` is the stated
  exception: a damped, gated correction learnt from the published record,
  applied on top of the model. `learn.LIVE = False` turns it off.
- **No bookmaker input into any model** stands for the models. The rating a
  reader sees may take the bookmakers' number where the record shows it is
  the better forecast. `learn.MARKET = False` turns it off.
- **Rule 5**: `sports.json` may now move on its own, on two Monday passes.
- Those two constants, or a revert, are the roll-back. Deleting
  `learning.json` is not: the next build writes it again.

## What a reader will notice, beyond the number

- **The rating arrives late.** ESPN shows a money line close to the start:
  graded college rows with one were last published a median 1.3 hours
  before tip-off, and on 9 Dec 6 of 200 games twelve hours or more away had
  one against 32 of 38 inside six hours. So the 07:00 email and the morning
  briefing still carry the model's college numbers, the page re-rates each
  game during the day as its line appears, and the record grades the last
  copy before the start. A college pick can leave or join the list in the
  afternoon. The evidence is for exactly that late line; it says nothing
  about an early one.
- **The Bookies mark and Upset watch go quiet on a re-rated row.** They show
  the model's lead over the bookmakers, and a row rated at the bookmakers'
  number has none left; "Model NN" says the same thing from the other side.
  On a blended row the lead that is left is smaller than the model's.
- **Tallies that read the published number now read the rating** for
  re-rated rows from 10 Dec: `sports.by_side` and its away and neutral
  tripwires, `collegeTiers`, the trust map, the team record, the Bookies
  row of the nightly review. Each is still "what the site published against
  what happened"; none is the model alone any more for college basketball.
  The college tier chip and its key no longer say the model's number is
  unchanged (10 Dec 2026: "the tier changes no number on the row").

## Not built, and why

- **Football has no hook.** Core leagues pass both tests, so this is the next
  piece, but two things made it wrong to rush: the football build hangs
  about fifteen rules off the confidence number (list bars, tiers, the cup
  curve, Edge, the value tag, the markets grid), and the correction is
  uniform in the log-odds while the over-performance is all in one band:
  55-65% landed 64.6% v 59.3% quoted on 737 picks, but 65-75% and 75-85%
  are on quote (71.7% v 69.3% on 276, 80.2% v 79.2% on 91). A uniform lift
  would raise numbers the record says are already right. A football hook
  should move the band the record supports, not every band.
- **Football's bookmaker weight is 1.00**, as `claude/model-improvements-2026-11-30.md`
  found: once the price is known the model adds nothing measurable. Applied
  to football it would make the Daily List the bookmakers' favourites and
  empty the Card's value demand. That is a product decision, not a hook.
- **Tennis has no hook**: nothing passes, and no price reaches its build.
- **A spread with no money line** (the biggest college mismatches) is not
  turned into a chance. Those games keep the model's number.
- **No page panel** for the tags scoreboard. `learning.json` is published
  beside the site and the build log prints the read.
- **Tested-rate chips** on a re-rated row still quote the model's backtest
  at that confidence level; since 10 Dec 2026 the chip's tooltip and the open
  row say so (`ratedRateNote` in `index.html`). A record of the rated
  numbers themselves needs graded re-rated picks first.

## What to watch

- The build log's "sports: N games rated by the learning loop" line and
  `learn.py`'s read, every build.
- College basketball's list and reserve from 10 Dec: the list bar (85%) is
  now a bookmakers' 85% where a line exists. Read the reserve's z again at
  200 picks rated this way.
- The NBA reaches 250 judged priced games in about a month at seven a day;
  its weight is 0.55 so far.
- A family switching on and off from day to day means the gate is too loose
  for it: raise `WEEK` before touching anything else.
- The refit picks fitted-against-defaults and whether to use a calibration
  curve on the same season's games it is then judged on. Two passes and the
  gates stand between that and `sports.json`, but a candidate that passes
  narrowly deserves a look before trusting it.

## Files

`learn.py` (new), `sports.py` (`rated`, `build`, `tune_sport(fit, check)`,
`season_windows`, `refit_verdict`, `refit_sport`, `consecutive_passes`,
`refit`, `--refit`, `--dry-run`), `groupings.py` (`model_p`, `rated_bits`,
`rated_p`), `notify.py` (`_rated`), `ledger.py` (`_model_conf`, `model` in
`KEEP`), `slip.py` (the veto), `daylist.py`
(pinned rows keep `model`, `rated`), `index.html` (`ratedOf`, `ratedChip`,
`ratedLine`, `.flagged.rated`), `.github/workflows/deploy.yml`,
`.github/workflows/tune.yml`, `learning.json` (the first read, committed so
the first build applies it), `tests/test_learn.py`,
`tests/test_sports_refit.py`, `tests/test_sports_learnt_build.py`.
