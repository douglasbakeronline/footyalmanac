# The Card stopped and the slip retired (24 Dec 2026)

Douglas, asked "stop the Card, which is down 53%, take it out of your email and
retire the Slip?", answered yes. The owner's decision: **no session turns either
back on, or changes a Card constant, without asking him.** It overrides every
"the next session acts without asking" trigger about the Card.

## The record it ended on

- The Card: 71 groups settled, 19 won v 26.34 expected, -28% at one unit a
  group. Under rule 14 (from 19 Nov) 5 of 27 v 11.29, -53%.
- The slip: 7 of 27 v 9.6 expected, -10.2%.

## What changed

- `groupings.CARD_ON` False, `CARD_STOPPED`. `main()` calls `card_held` in place
  of `build_card`: a group already published stays exactly as shown (no
  re-check, no withdrawal), locks at its first start, is archived and graded.
  One was open at the stop: the Card 2x of 26 Dec (Boreham Wood, Huddersfield
  Town, Partick Thistle, 2.07). No Card pick asks the context check's API.
- `slip.RETIRED`: `build(retired=...)` builds no day; the archive is still
  graded and `slip.js` still written, with `retired`.
- Bets: neither has a section among the day's bets; a Stopped section holds the
  last group and both records (`stoppedSection`, `cardOn`, `stoppedOn`). The
  Cards board keeps both rows, last, marked stopped. The Card's rule reads "as
  it ran".
- Emails: no Card section in the Daily List email, no Card or slip line in the
  Weekly Record; the week holding 24 Dec says both were stopped
  (`mailer.STOPPED_NOTE`). Past emails on the Mailer tab keep their Card results.
- Pushes: briefings no longer name the Card (`notify.card_on`).
- Analysis: the About block shows the Daily 2x where the Card stood.
- `tools/weekly_report.py` and its PDF lead with the Daily List (the picks the
  emails carried), then the cards in play, then the Card in one line.
- The nightly Card review keeps running (it also reads the Bookies mark, the
  markets and the context calls), says the Card is stopped and raises no
  empty-day alarm.

## Not changed

`build_card`, the leg rules, every replay and the pool archive, the archives and
records, the Daily 2x, the List card, Edge picks and Scale.

## Roll back

`CARD_ON = True`, `slip.RETIRED = None`, and restore the email section from
git; or revert the merge.
