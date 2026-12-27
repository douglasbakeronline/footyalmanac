# Pool legs without a bookmaker price, read on 27 Dec 2026 (Oscar)

Task: price more Odds tab legs. Result: nothing to add; no code changed.

## Measured on `groupings-archive/pool-2026-12-27.json.gz` (55 legs)

- 36 legs carry `est` True, which reads as "unpriced" but is the pool's first-written copy.
  Every non-football `est` leg but three has a real `priced` block from a later build
  (ESPN DraftKings 14, Pinnacle 6, The Odds API 1, API-Sports 1 of 21). Only Montpellier v Bayonne,
  Stade Toulousain v Toulon (Top 14) and Duquesne v Cleary University (NCAA) have no price at all.
- Truly unpriced today: 15 football legs and those 3, so 18 of 55.
- All 15 football legs are leagues no UK book lists: Tunisia Ligue 1 (af.202), Cameroon Elite One
  (af.411), Jamaica (af.322, af.1048), Cambodia, Malaysia (af.278), Trinidad (af.591), Zambia
  (af.400), Costa Rica (cr.1). `noOdds`, not a spelling or date miss: API-Football lists no odds
  for them and The Odds API has no key for them.
- Pool size and estimate share on 20 to 27 Dec: 207/136, 63/52, 92/86, 75/64, 31/28, 28/19, 65/17, 55/36
  (legs / `est`), dominated by first-copy estimates.

## Decision

No free, automatable source prices those leagues (same finding as `claude/football-unpriced-2026-11-14.md`
and `claude/data-expansion-plan.md`). The three unpriced rugby/college legs start 13:00 to 20:05 UTC; nothing
says a different source would have had them. Prices never feed a model, and an estimate must not be passed
off as a price, so the unlisted leagues stay estimates and stay off cards (the Card is stopped anyway).
Reading `est` on pool rows as "unpriced" overstates the gap by about 2x; read `priced` first.
