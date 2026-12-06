# Games taken off the board before their start: counted apart in the ledger (6 Dec 2026)

## What prompted it

The 6 Dec 07:19 UTC build's ledger line read "ungraded: 128 picks 3+ days past
their start with no result (3 on the Daily List, 13 reserve)". Of the three
Daily List picks:

- **Creighton v Oral Roberts** (college basketball, 2 Dec 01:00 UTC, 91%):
  on ESPN's slate in the 25 to 28 Nov archives, gone from every file from
  29 Nov. ESPN took the game off its schedule; there will be no result.
- **Istiqlol v Istaravshan** (Tajikistan, 27 Nov, 88%): already re-listed once
  (7 Nov to 27 Nov, `movedTo`); last on the 25 Nov file, gone from 26 Nov.
  Postponed again.
- **Pipinsried v Schalding-Heining** (Bayernliga, 28 Nov): on the 28 Nov file,
  its own day. Most likely called off on the day; it stays chased.

The same build named Olympiakos v AEK (gr.1, 5 Dec) as unplayed and off the
board: postponed to 23 Dec (reported by Greek press, 6 Dec); `AF_SPLIT`
reschedules it once API-Football lists it in the window. Nothing to fix there.

## The rule

`ledger.dropped_on`: a fixture is marked `droppedOn` (the first such day) when
an archive day file dated after its last copy and before the day it was due
lists other games of its competition but not this one. Tennis is left out (a
draw lists a match only once both players are known). A competition missing
from a day file entirely is a feed gap, not a postponement, and does not mark
anything. The mark is cleared by a result, by the game coming back on the
board (re-computed every build; `merge` drops an old mark the new row lacks),
and is never set when the game is `movedTo` a later date.

The ungraded report counts these apart (`dropped`, `droppedByComp`) and the
build line adds "n taken off the board before their start (not chased)". The
Monday ::warning:: names only chased list picks.

## The read at 6 Dec

53 pending rows marked, the same 53 a separate prototype counted: chase 128
to 113, Daily List 3 to 1 (Pipinsried), reserve 13 to 11. By competition:
en.7sc 5, us.1 4 (MLS game 3s a 2-0 series made unneeded, which
`build.decided_series` already drops), af.334 3, afc.66 3, en.7i 3, af.571
(Tajikistan) 2, others 1 or 2. Luton v
Cambridge (League One, 14 Nov, postponed) is among them.

The ledger's summary, its results and its prices are byte-for-byte unchanged
(won 11,234, lost 9,168, pending 2,391 before and after); only the ungraded
report moves.

## Not changed

Any grade, price, pick, model number or Card rule; `movedTo`; daylist's and
the mailer's readers of the ledger (they count settled rows only). CARD_RULE
stays 14.
