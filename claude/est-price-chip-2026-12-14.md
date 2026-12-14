# An Est price on rows no bookmaker prices (14 Dec 2026)

## What Douglas asked

14 Dec 2026, 00:25: "Tennis looks like it's lost its odds", then with a screenshot of the Daily List's Limoges rows: "I'm not seeing any odds". On 15 Nov he had asked for an estimate wherever a price is missing ("If you're missing data on prices, just give an estimate"); only Scale had one (`claude/scale-estimated-prices-2026-11-15.md`).

## Why the tennis rows were blank

Not a fault. The 13 Dec 23:05 build (run 49176522804) carried 15 tennis matches, all the WTA 125 Open BLS de Limoges (14 and 15 Dec), and no source priced any:

- Pinnacle (PinnWire), which priced the Next Gen ATP Finals the week before (final 1.32), does not list Limoges: "competition not on the feed" on the "pinnwire noGame:" line.
- The Odds API keys only main-tour events: "Odds API unread: ... no key WTA Open BLS de Limoges".
- Betfair's login is still refused from GitHub's runners; Matchbook has no key.

Every leg took the build's estimate (`est`), and `board_prices` leaves estimates out by design (11 Nov: "never a made-up number"), so the rows had no chip. Prices return with the main tour at the turn of the year, when The Odds API and Pinnacle list the events again.

## What shipped

- `groupings.board_estimates(L, have)`: `{sport|home|away: {p, o}}` for every leg with `est` and no key in `have` (the real and last-known prices), `o` the estimate already on the leg (`1 / (pModel x MARGIN)`, `MARGIN` 1.05). Written to `groupings-data.js` as `estPrices`, beside `prices`, never inside it.
- `index.html`: `hillChip` falls back to `estChip` only when `prices` has nothing for the game. The chip is dashed and grey (`.bkchip.est`), reads "Est 1.19", and its title says it is the site's estimate, not a bookmaker's price.

Kept apart on purpose: the Short mark, Prime, Upset watch, the college basketball price floor (`itemPrice`), the slips and every card read `prices` or the legs' own `est` flag, so none of them changes.

Coverage: the legs are `groupings.legs()`, every clean pick at 40%+ (`MULT_MODEL_MIN`), so a weak pick below that keeps no chip.

## Later the same night: picks with no tested rate

Douglas, 01:19: "Still not see any odds". Two of the Limoges list picks, Liv Boulard v Mariam Bolkvadze (93%) and Maria Timofeeva v Emma Lene (90%), have no tested rate in their band, so `legs()` keeps them only as context-only legs (`XL`, `claude/context-only-legs-2026-12-10.md`), which are never priced and were not read by `board_estimates`. It now reads them (`L + XL`) and gives them the same estimate from their own number. By then Pinnacle had started listing Limoges (first priced 00:47 UTC), so Monday's three priced matches show a real price, not an estimate.

## Checked

`tests/test_groupings.py` `test_board_estimates_apart_from_prices`; full suite 2,226 OK; `nametest.py` clear. The chip rendered with the page's own CSS at 400 and 1280 wide beside a Hill chip (the local sandbox cannot reach the live data, so the full page was not built here; the first CI build after the merge writes `estPrices`).

## Roll back

`git revert` the merge.
