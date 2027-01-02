# Office review, 2 Jan 2027 (Luke, Chief of Staff)

Covers `RELEASES.md` from 25 Dec to 2 Jan. A report by nature: no code or model change,
nothing fitted on the record (Rule 1). Follows `office-review-2026-12-25.md`.

## What the office shipped
- **Douglas's calls (26 to 30 Dec):** the Daily List bars raised to 85% (rugby 90%, men's
  tennis 88%); football rated on shots as well as goals in 19 divisions; tennis ratings that
  read how clearly a match was won; past days drawn under today's bar with recorded odds.
- **30 Dec, the big one:** a list pick needs the model and the bookmakers both at 80%+
  (`agree.py`); the reserve takes only picks priced 1.30 or shorter (or 85%+ unpriced);
  football league games rated from the bookmakers' chances with the model's number kept;
  no Strong, Banker, star or slip leg at a 10+ point gap; Scale's 1.30 leg limit on trial;
  the Daily 2x's rule 2. The list's record now counts only the picks shown (85%, 811 of 956).
- **Fixes:** the masthead count matches the list as shown; Jade's office runs (key-branch
  bug) fixed.
- **Reads, no change:** Card legs by sport (tennis 12 of 26, z -3.45; NBA, rugby, football
  inside noise), Card 2x gap (15 of 63 v 24.0, compounding of a small leg shortfall), the
  1.0-1.3 band, leg properties (tenth look), Southern League Premier Central, tennis
  reserve, Card price bands and opposition 6 to 9, backlog #154 (pool replay, done four times).

## What it learned, including rejected tests
- Picks where the model and bookmakers agreed landed 214 of 240 (89%) v 55 of 72 (76%)
  where they did not; five football seasons 176 of 198 v 126 of 164. That is the evidence
  behind 30 Dec's rule.
- Picks with a 10+ point gap landed 214 of 373 since 1 Nov; football 70%+ replayed on
  Nov-Dec 275 of 329 (83.6%) v 272 of 355 (76.6%) for the old page. Replays, not forward.
- Rejected or under-gate again: leg-property rules (under the 250-game Rule 3 floor), tennis
  surface, Southern Central (no history, fitting on live rows would break Rule 1).
- The Card is stopped (24 Dec); the office keeps re-queueing Card tasks from the planner.
  None should be worked.

## Where accuracy stands (record files, read only, 2 Jan)
- Football 20,751 graded: reads 68.05% v 66.69% quoted; log loss 1.0046.
- Football Daily List block: 247 of 299 (82.6%) v 82.4% quoted; reserve 702 of 1,034
  (67.9%) v 68.3%. Both on quote. These are the pre-30 Dec rules; the new list has days,
  not weeks, of forward record.
- Data: API-Football Pro ended 2 Jan 2027 unless Douglas renewed (case in
  `claude/af-renewal-case-2026-12-18.md`); check the build log's plan line first.

## Three tasks for next week
1. **Susie (auditor): the 30 Dec rules' first week, forward only.** List and reserve landed v
   quoted by sport since 31 Dec, each tier separately, and the bookmaker-rated football
   number v the model's own on the same games (`model` v `rated`). Report; change nothing
   before 100 graded picks a tier.
2. **Oscar (odds): life after the API-Football plan.** Confirm from the build log which
   price sources still run, how many list picks are now unpriced (and so hit the reserve's
   85% unpriced bar or lose the agreement test), and the Odds API credits needed. Give
   Douglas one number.
3. **Theo (sports): NBA blend and the new list by sport.** The NBA `learn.EARLY` blend is
   nine days old: landed v blend v model, home picks apart (the last live gap, z -2.25 on
   25 Dec), and flag any sport 2 SE under on 50+ picks against the removal rule.
