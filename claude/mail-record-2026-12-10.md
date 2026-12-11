# Every emailed pick and slip tracked from the first send (10 Dec 2026)

Douglas, 10 Dec 2026, after asking which slip on the mailer had done best since
the start: "can we make sure its all fully tracked moving forwards".

## The gaps it closes

1. **List picks went ungraded after a week.** `mail_page.list_results` read
   daylist.json, which keeps `PAST_DAYS` (7). A list pick older than that read
   "to play" for ever. Now `ledger_result` grades it from the results ledger:
   the same pick (the ledger row's `pick` must match), the pair's meeting
   nearest the email's start within `NEAR_DAYS` (3), duplicates and moved copies
   left out. 171 of 171 emailed list picks to 10 Dec match a ledger row.
2. **Nothing totalled the emails.** `mail_record` tallies every sent email
   from `MAIL_FROM`; the carousel and its chart stay on the last `DAYS` (7).
3. **The Scale section was never kept.** `mailer.snapshot` wrote the plain
   variant. It now keeps the Scale picks and groups Scale subscribers got
   (`scale`, by scale-archive key). `scale_graded` settles the day's archive
   with scale.py's own `settle`; `scale_section` grades each emailed pick
   (`SCALE_ST`: "scale" is a win, a winner without its second condition a
   loss) and each group with `scale.grade_group` (paid at the price, else the
   estimate, marked `est`). Emails before 11 Dec have no Scale section kept.

## The record (`mailbox.json` `record`, `#mbRecord` on the Mailer tab)

- `lines`: `list` (settled, landed, quoted, singles at the email's `px` price
  where it had one), `nailed` (the day's first starred pick, as the email's
  "Most nailed on"), `daily`, `card` (at its stake), `edge` (best price),
  `scale` (groups) and `scalePicks`.
- `slips`: every Daily 2x, Card group and Scale group the emails carried,
  newest first, with legs, legs lost on, odds, paid and net units.
- `best`: the `BEST_N` (5) won slips by net units; an estimated price is never
  a best slip.
- Rebuilt days (23 to 25 Nov) are counted in `rebuilt` and left out of every
  total: they are close to what was sent, not the copy.

## First read (10 Dec, 15 sent emails)

List 121 of 153 settled (79%; the model said 86%), 122 priced, -10.52 units
(-9%) as singles at the email's price: the email shows the list at a price of
1.05+ for college basketball, so it carries the priced end of the list, which
lands under quote this fortnight (football 26 of 35, college basketball 57 of
70). Most nailed on 13 of 14. Daily 2x 4 of 14, -4.79. Card 1 of 13, -20.92 at
two units a group. Edge 31 of 46, -3.67. Best slip: 29 Nov Card 2x (Slavia
Praha, Granada, Viking FK), paid 2.54, +3.08 units.

## Not changed

The emails' contents and send, the sign-up form, any record or grade, any card
rule. The Card is still in the email although `claude/mailer-product-2026-11-16.md`
records Douglas dropping it; that is his call to confirm, not touched here.
