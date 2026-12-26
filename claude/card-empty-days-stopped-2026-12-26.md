# Card empty days, 26 Dec 2026

The HQ planner (25 Dec) flagged 22 of 53 Card days with no full-rule group
and suggested fillers: opposition 7+ (`m7opp7`), short legs (`m7short`),
Championship-tier leagues.

**Decision: nothing built.** Douglas stopped the Card on 24 Dec 2026
(`groupings.CARD_ON` False, `slip.RETIRED`; `claude/card-stopped-2026-12-24.md`).
CLAUDE.md forbids a session changing a Card constant or acting on a Card
tripwire without asking him, so the empty-day count is moot: the Card builds
nothing new on any day.

If it is ever restarted, the existing reads already answer the suggestions:
- `m7opp5` / `m7opp7` lead mostly by sitting out
  (`claude/card-lead-split-2026-12-09.md`), so they empty days, not fill them.
- `m7short` and `m7cap160` are behind live on both football-data seasons
  (`claude/card-m7cap160-2026-11-18.md`).
- Fillers were measured and switched off on 11 Nov
  (`claude/card-filler-off-2026-11-11.md`; `fillwide` 2 of 12 v 4.14 expected).
- `m7wide` (more leagues) gave more groups at a lower return
  (`claude/card-m7wide-2026-11-11.md`).
Loosening a rule to fill days has no support in any of these. No new test was
run; Rule 1 bars fitting on the live record that located the gap.
