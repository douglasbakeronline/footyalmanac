# Nordic letters in the price match, and `unboarded` after `confirm_moves` (3 Dec 2026)

Build session, 3 Dec 2026 15:17 London. Two leftovers from the 11:05 UTC
build's log, the first build after #646.

## 1. Brøndby IF v Odense Boldklub, noFixture

"football noFixture: 2026-12-06 Superliga: Brøndby IF v Odense Boldklub
(near: Brondby v Odense)". The Superliga is a core league (`core_league`
True), so the game can reach the Card once priced.

Root cause: `groupings.norm` folds accents with NFKD and drops what is not
ASCII. NFKD decomposes é or å into a base letter and a mark, but leaves ø,
æ, œ, ß, ł, đ, ð, þ and ı whole, so they were dropped: "Brøndby" became
"brndby", which `same()` does not match to "brondby". The bulk match
(`odds.name_sim`) reads `sources._norm`, whose `_base` already folds these
letters, so most such legs were priced there: 61 pool legs since 30 Oct carry
one of these letters, all priced. The miss is in the one-fixture fallback
(`price_football`, `af_same`), which reads `groupings.same`. It is one leg in
this build, and it is a Card-reachable core-league game.

Fix: `groupings._NFKD_KEEPS` folds those letters before NFKD (ø o, æ ae,
œ oe, ß ss, ł l, đ/ð d, þ th, ı i, ħ h). This only turns a dropped letter
into its plain form, so two names that differed only in such a letter, and
were equal before, are now told apart. Nothing makes a match looser. `norm`
keys are built fresh on both sides in each run (settlement, the dead-fixture
set) and are never stored, so no archive key changes.

## 2. False "no row on the board" warnings in pt.1 and sco.1

The same build warned: "sco.1: API-Football fixture(s) with no row on the
board: Hibernian v Rangers 2026-12-07 (board 2026-12-05)" and the same for
Sporting v Marítimo in pt.1. Then, a few lines later: "confirmed sco.1: 2
fixture(s) moved", "confirmed pt.1: 5". `unboarded` ran inside the
`fill_untimed` loop, and pt.1 and sco.1 are in `AF_RESCHEDULE` as well as
`AF_CONFIRM`, so it ran before `confirm_moves` had moved the rows.

Fix: `build.unboarded_after_confirm(c)` is True for an `AF_CONFIRM` league
that `confirm_moves` reads (not `AF_UNTIMED` or `AF_RETIME`). For those
leagues the check now runs after `confirm_moves`. It now also runs for the
`AF_CONFIRM` leagues the first loop never saw (fr.1, fr.2, it.2 and the
rest), so a game moved where neither rule reaches is named there too.

## Checked

`tests/test_football_unpriced.py` `NordicLetters` and
`tests/test_confirm_moves.py` `UnboardedAfterConfirm` both failed before the
fix. Full suite 1,758 OK; `nametest.py` all clear. The fast build runs; the
sandbox cannot fetch, so CI is the real check.

## What the next build should print

No "football noFixture" line for Brøndby IF v Odense Boldklub, and no
pt.1 or sco.1 "no row on the board" warning for a game listed under
"confirmed". Académico de Viseu v Arouca (11 Dec, board 13 Dec) may still
be named: it sits past the window `confirm_moves` asks ESPN about.

Not changed: any Card rule (`CARD_RULE` 14), the model, the record.

## Evening: listings past the window (3 Dec 2026, 21:17 session)

First CI read, the 16:05 UTC build: `confirm_moves` moved fr.1 4 (the
Troyes alias works), de.1 3, gr.1 2, pt.1 5, sco.1 2; "football Card
unpriced: 0"; no "football moved:" line. But `unboarded` named whole
rounds of de.2, fr.2 and it.2 dated 11 and 12 Dec as "no row", and the
pt.1 Académico de Viseu v Arouca line above.

Cause: API-Football is read from `start - 1` to `end + 3` (fill_untimed
wants the margin), while `end` is the board's last day (9 Dec on a 7-day
build). The second divisions are filled from ESPN for the window only, so
every listing after `end` has no row by design. The warnings were true of
nothing and buried any real one.

Fix: `unboarded(rows, af, start, end)` leaves out listings after `end`;
both call sites pass it. A game moved across `end` still shows when its
new date enters the window. `tests/test_untimed.py`
`test_listing_after_the_window_says_nothing` failed before the fix.

What the next build should print: no de.2, fr.2 or it.2 "no row"
warnings unless a game in the window is really missing.
