# No leg under 1.10 in a slip, and the Starred run reads a slip's shape (6 Dec 2026)

Douglas, 6 Dec 2026, with a lost £100 eight-fold at 6.47 (Virtus 2-2 Murata
at 1.07 the losing leg, the day after Lens cost him one at 7.44): "This loss
is unacceptable - how can we further change the platform and model and
score here!" Shown the read below and two changes: "Yes and merge".

## The slip

| Leg | Price | On the site |
|---|---|---|
| Struga | 2.20 (in play) | reserve |
| Johor Darul Takzim | 1.04 | Daily List |
| Midtjylland | 1.28 | reserve |
| Ajax | 1.30 | reserve |
| **Virtus** | 1.07 | Daily List, lost |
| Bursaspor | 1.08 | off list and reserve: Celtic's Law |
| PAOK | 1.17 | off list and reserve: below the bar |
| AC Milan | 1.25 | reserve |

Two of the eight were Daily List picks. The three legs under 1.10 lifted the
return from about £535 to £647: a fifth more, for three more ways to lose it.

## Could the model or the research have caught Virtus? No

- The model had Virtus at 91% and the bookmakers at 1.07. San Marino's league
  has almost no team news; the context check would have come back unread.
- Murata had won their last two, both against the model's pick. That was
  tested as a warning sign on every graded football pick at 70%+ on the
  results ledger: where the opponent had beaten the model's pick in both of
  its last two games the pick won 32 of 41 (30.9 expected, z +0.41); in its
  last game alone, 106 of 143 (109.9, z -0.78). No effect. **Not built.**
- San Marino on the record: list picks 10 of 13, 80%+ 7 of 8 (7.0 expected).
  Nothing there either.
- Football picks at 85%+ on the ledger: 102 of 111 (99 expected). About one
  in twelve fails. This was one.

So no model change. The loss was in the slip's shape.

## Why a floor at 1.10

Honestly put: a short leg does not lose more per pound than a longer one.
`claude/the-slip-2026-11-15.md` found short prices hold their value, and the
ledger still says so. What a short leg costs is legs: it adds so little to
the payout that a slip built from them needs many, and each is the margin
again and one more way to lose.

Daily List picks on the ledger, college sports left out (the List card's own
pool), at William Hill's price where read, else the last before the start:

| Price | Won | Back per £1 | Legs to reach 2x | A 2x built from them returns |
|---|---|---|---|---|
| under 1.10 | 49 of 54 | 0.96 | about 12 | 0.63 |
| 1.10 to 1.20 | 60 of 71 | 0.97 | about 5 | 0.84 |
| 1.20 to 1.40 | 47 of 59 | 1.00 | 3 | 0.99 |

Small samples (the last column compounds the third). Every sport's list picks
under 1.10: 348 of 361, 0.987 back per £1. Football picks at 60%+ under
1.10: 73 of 79, £77.67 back for £79.

The site already half-held this line: the Daily 2x has always started at 1.10
(`DAILY_ODDS_MIN`), the List 2x at 1.15, the Card at 1.15, and the context
check reads only picks at 1.10+ (`CX_ODDS_MIN`). The List long alone took any
price, and that day's carried Johor at 1.04 and Virtus at 1.05.

The owner's call, not a gate pass: the List long's own record is four groups
(three won).

## What changed

1. **One floor** (`groupings.SLIP_ODDS_MIN` 1.10; `slip.ODDS_MIN`,
   `mailer.SHORT_PRICE` and the page's `slipMin()` are the same number,
   held equal by `tests/test_short_legs.py`):
   - the **List long** takes picks at 1.10+ (`LIST_KINDS`; was any price). A
     day whose list is all short favourites now has no List card;
   - the **Bets slip** refuses a leg under it (`slip.candidates`, "too short
     for a slip"; `slip.RULE` 2; it rarely reached one, as three to five legs
     must pay 3x);
   - the **briefing's model treble** leaves out a leg with a real price under
     it (`notify._too_short`).
2. **The mark**: the Short chip on a Daily List row moves from under 1.05 to
   under 1.10 and reads "Too short for a slip" (two lines, sized to the
   62px column on a phone). The email's SHORT mark moves with it. Display
   only: a short pick keeps its place on the list and its ⭐. It is still a
   likely winner; it is not worth a slip place.
3. **The Starred run** (`runSlip`, the site's slip checker) opens with
   "Before you place it" (`slipFlags`):
   - the leg count once it passes five (`SLIP_LEGS_MAX`, the Card's and the
     Bets slip's most);
   - the legs priced under the floor, by name and price, with what they
     multiply the payout by together;
   - blind spots (Celtic's Law, an unrated side), by name;
   - legs that are not Daily List picks, by name, the reserve marked.
   A short price never changes a leg's Strong / Reserve / Wary verdict: it is
   not a doubt about the pick.

Checked in Chrome at 400px and 1280px on the day's data with the clock at
13:20: no script errors, no sideways scroll, the chip inside its column.

## Not changed

- The model, any rating, any grade.
- How many legs the site's own slips take: the Daily 2x up to eight, the
  List 2x six, the List long ten. The first reply to Douglas said "the site's
  own slips stop at five"; that is true of the Card and the Bets slip only,
  and he has been told. Capping the others is a separate call.
- Scale's groups (their price is the Scale bet's, not the winner's).
- The Card (`CARD_RULE` 14; its legs already start at 1.15).

## What to watch

- **Empty List card days.** The floor will leave more of them. `cardListLong`
  is read at 30 settled groups (`claude/list-card-2026-11-17.md`); if the
  floor has starved it by then, that is the time to ask whether the List long
  is worth keeping, not to lower the floor.
- **The upset-run idea** stays rejected unless new evidence arrives: it was a
  rule made from one result.

## Files

`groupings.py`, `slip.py`, `notify.py`, `mailer.py`, `index.html`,
`tests/test_short_legs.py` (new), `tests/test_mailer.py`.

## Roll back

`git revert` the merge. `LIST_KINDS`' List long floor back to 1.0 alone
restores the any-price List long.
