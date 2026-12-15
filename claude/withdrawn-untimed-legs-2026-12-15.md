# Withdrawn Card groups: football legs under an untimed ledger row (15 Dec 2026)

## What was wrong

`tools/card_review_post.shown_results` settles each pick of a Card group the
page published and withdrew (the review's "Withdrawn after publication" line,
the hold-band rows of the decisions table, and the Bets tab's More numbers
through `groupings.withdrawn_record`, which calls `withdrawn_tally`). Where the
publication log kept a leg's start, it took only a ledger row starting at that
exact instant.

A football leg in an untimed league (La Liga, the Süper Lig, Brazil, and any
openfootball row API-Football timed, `whenSrc`) carries API-Football's
kick-off on the Card, but the results ledger keeps openfootball's row: start
`T00:00:00Z`, `timed` False. The two never met, so the leg read "pending" for
good. On the 15 Dec review (#794):

| day | group | leg | leg's start | ledger row | result |
|---|---|---|---|---|---|
| 13 Dec | Hearts, Union Saint-Gilloise, FC Porto (2.50) | FC Porto v Estrela | 20:30Z | 00:00Z, untimed | won 3-2 |
| 12 Dec | Hertha, VfB Stuttgart, Vancouver (2.71) | VfB Stuttgart v Union Berlin | Card time | 00:00Z, untimed | won 2-1 |

The 13 Dec group was withdrawn because Porto shortened to 1.14, under the
Card's 1.15 floor. All three won.

## The fix

When no row starts at the leg's time, an untimed row (`timed` False) of the
same pick dated on the leg's UTC or UK date is read. A timed row at another
start is still never read (a rematch or a moved game), nor a `duplicate`.

## The numbers it changes

Withdrawn Card groups from 26 Nov (`withdrawn_tally`, 15 Dec ledger):

| | groups | settled | won | expected | at the page's stakes |
|---|---|---|---|---|---|
| before | 17 | 16 | 5 | 6.32 | -26.3% |
| after | 17 | 17 | 6 | 6.74 | -15.9% |

So the groups the page withdrew landed about as the model said (6 v 6.74),
where the live Card's own groups over the same weeks landed well under it
(5 of 29 v 11.60 on the 15 Dec review). It is one more group and 17 is a small
sample; the hold-band row's trigger (10 settled at or above the model's
number) still reads under it. Nothing about the rule changes here: a hold band
is Douglas's call and the pool replay cannot test it
(`claude/card-withdrawn-margin-2026-12-08.md`).

## Not changed

The record, every grade, the Card's rule (`CARD_RULE` 14), the ledger itself.
The Mailer tab's own reader (`mail_page.ledger_result`) already matched within
`NEAR_DAYS` and was not affected.

Tests: `tests/test_shown_results_untimed.py`.
