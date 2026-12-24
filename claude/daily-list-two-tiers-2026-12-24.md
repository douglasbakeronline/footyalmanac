# The Daily List in two tiers again (24 Dec 2026)

Douglas, 24 Dec 2026: "I need some visible differentiation on the daily list
between what the real daily list picks are and the reserve picks. Let's go back
to having the two-tier system of the daily list of where we have a very high
confidence, and then the reserve daily list."

It reverses the single run he asked for on 27 Nov
(`claude/daily-list-bands-2026-11-27.md`). The confidence bands and Group A / B
stay gone: the two tiers are the pipelines' own `list` and `reserve` flags.

## The record behind it (results ledger, 24 Dec)

List 1,256 of 1,404 (89.5%, quoted 88.6%), reserve 2,180 of 3,157 (69.1%,
quoted 71.1%).

## What shipped

- `dayTiers` draws a day as `LTIER`'s tiers in order: Daily List (yellow
  heading), Reserve (grey heading and rail), and, with the Edge filter on,
  From the board. Each is numbered from 01 and ordered by `dayRows` as before.
- Each heading quotes that tier's live record over every sport
  (`listTierRecord`). `build.record_summary` now carries the tennis and sports
  reserve records, so the number is whole on first paint.
- A day with no list pick keeps the Daily List heading and says there is none to show.
- Past days (`listPastDay`) and How it went's day (`reviewRows`) match.
- At a glance and Days at a glance: large dots are list picks, small dots the
  reserve (`glRes`, `GL_TIER_KEY`). Dots and rows still show the same picks.
- Starred stays one run with the Reserve mark.

## Not changed

Which picks are list or reserve, the 80% testing bar, the filters and their
70%+ default, any grade, the email (it has only ever carried list picks).

## Open

The 24 Dec review's idea of splitting the reserve by whether the bookmakers
agree is a separate change, not built here.
