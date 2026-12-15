# An emailed Card group withdrawn after the send, settled on the Mailer tab (15 Dec 2026)

## What was wrong

The 07:00 email of 12 Dec 2026 carried a Card 2x at 2.95, two units: Hertha
Berlin (v SV Darmstadt 98, 12:00 UTC), Saracens (v La Rochelle, 17:30) and
Club Deportivo Olimpia (v Real España, 01:00 on 13 Dec). The page withdrew it
at 11:57 UTC, three minutes before Hertha's kick-off, when Olimpia's price
shortened to 1.39 and the model's 61% fell 4.07 points under the bookmakers'
65% (the publication log's `goneWhy` / `goneMiss`). The record never grades a
withdrawn group (`groupings.withdrawn_record` totals them apart), so
`mail_page.from_sent` found no graded group for (12 Dec, Card 2x, 1) and showed
the emailed Card as open for good: the build log's "mailbox 2026-12-12 (sent):
... Card open" on every build since, and Since the first email left it out.

On the results ledger it lost: Hertha 1-1, Saracens 26-29, Olimpia won 4-2.
A reader who placed it from the email lost two units the tab did not show.

## What changed

- `mail_page.withdrawn_group`: an emailed Card group with no graded group is
  settled leg by leg from the results ledger (`ledger_result`, the same pick
  at the pair's nearest meeting within `NEAR_DAYS`), as a bookmaker would: a
  lost leg loses it, a void leg drops out, otherwise the product of the
  emailed prices (Hill's where the email gave one). Marked `withdrawn`.
- `mail_page.same_picks`: a graded group is used only when it holds the
  emailed picks, since a replacement built the same day takes the withdrawn
  group's name and seq (no sent day has had one yet; the guard is for the
  first).
- The Mailer tab says so: the group's line reads "withdrawn from the page
  after this email, before its first start: not in the record, settled here
  as sent", and the slip list "withdrawn after the email".

## Beside it: Scale slips at 1.00

Every Scale group in Since the first email's slip log showed a price of
1.00: `scale_section` set `est` to a flag (estimated or not) over the emailed
estimated price, and `_slip` read the flag as the price. The estimate is now
kept as `estPrice` and shown (12 Dec's double 1.71, 15 Dec's fivefold 10.46).
Returns were never affected: `paid` came from `scale.grade_group`.

## The numbers

Since the first email (26 Nov to 15 Dec, 20 sent): the Card line moves from
2 of 15 settled, -18.80 units, to 2 of 16, -20.80 units. It is the only sent
email whose Card was withdrawn after the send.

## Not changed

`groupings-record.json` and every grade (Rule 1): the record still leaves
withdrawn groups out and the Bets tab's More numbers still totals them apart
(`cardWithdrawn`). No Card rule; `CARD_RULE` stays 14.
