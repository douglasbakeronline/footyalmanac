# "ESPN not listed" says what ESPN lists (10 Dec 2026)

**Trigger.** Every build on 10 Dec (16:05 UTC run among them) printed:

- `confirmed nl.1: 0 ... not moved: FC Twente '65 v Sparta Rotterdam board 2027-02-06, API-Football 2026-12-13 16:00, ESPN not listed` (ESPN returned 8 nl.1 games for 12-13 Dec), and the `unboarded` warning for the same game;
- `confirmed sco.1: 0 ... not moved: Saint Johnstone v Rangers board 2026-12-12 15:00, API-Football 2026-12-13 12:00, ESPN not listed` (ESPN returned 4 sco.1 games).

Both are core-league, Card-reachable games: Twente v Sparta is off the board altogether (the 7 Dec fix, `broughtForward`, waits on ESPN agreeing), and Rangers sits on the wrong day, so the "football moved:" line keeps it unpriced. "Not listed" could mean ESPN has the game on another day, has the reverse fixture, has neither club that weekend, or the name map joined a club wrongly (Rule 6: a wrong match is worse than a missed one). The log could not tell these apart, and the sandbox cannot reach ESPN.

**Change.** `build._espn_beside`: a refusal on "not listed" now ends with what ESPN lists for either club, in the board's names (`(ESPN has: Sparta Rotterdam v FC Twente '65 2026-12-14 19:00)`, up to four), or `(ESPN lists neither club in its N game(s) read)`. `espn_for` in `main` now reads ESPN to a day past the last API-Football date too, as `confirm_moves` already accepts ESPN a day either side and the fetch stopped at the date itself.

**Not changed.** What moves: both sources must still agree within 15 minutes. No Card constant (`CARD_RULE` 14), no model number.

**Next read.** The first CI build after the merge names what ESPN has for both games. If ESPN lists Twente v Sparta at API-Football's kick-off under a pair the board holds the other way round, or on the 14th, the cause is in the candidate rules; if it lists neither club, ESPN has not posted the game and the 7 Dec path will move it once it does; a nonsense pairing is a name-map bug to fix before anything else.

Tests: `tests/test_confirm_moves.py` `EspnBeside`.
