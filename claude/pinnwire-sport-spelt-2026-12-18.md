# Pinnacle's sport ids read through other spellings (18 Dec 2026)

Build session, 18 Dec 04:34 London. The 17 Dec fix (`claude/pinnwire-sport-scope-2026-12-17.md`)
reads the feed's sport id for each board sport from events whose two names
are exactly a board game's (`groupings._pw_sport_ids`). On the 18 Dec 01:35
UTC build that read football, NFL and tennis only (`read as football 1, nfl
5, tennis 2`): no board rugby or NBA game is spelt on Pinnacle exactly as the
board spells it, so the rugby legs' "pinnwire noGame:" reads still named
basketball and hockey events beside them (Stormers v Lions beside London
Lions and ZSC Lions, Cardiff Blues v Dragons beside Rouen Dragons and Jiangsu
Dragons, Sharks v Bulls beside Starbulls Rosenheim). The feed did hold a
rugby game of the board's: Pinnacle's "Newcastle Red Bulls v Bath [Gallagher
Premiership]" is the board's Newcastle Falcons v Bath Rugby, which `pw_same`
already matches (the Falcons' rename in `AS_SPELLINGS`, "Bath" inside "Bath
Rugby").

## What changed

- `_pw_sport_ids`: a board game the exact read misses is read through
  `pw_same`, either order, against the events starting within `PW_SID_H`
  (3 hours) of it (`_pw_spelt`, events bucketed by hour, so a build's 1,540
  events cost nothing). The same names a day away are another game.
- Tests in `tests/test_pinnwire_sport_scope.py`: the spelt read, the start
  guard, and a URC leg named beside a URC event, not a basketball one.

Log only: no price, leg, group or rule changes. `CARD_RULE` stays 14.

## The rugby legs themselves

17 of the 26 Card-reachable legs no source priced on that build were rugby
(URC, Top 14, Premiership, 18 to 39 hours out). Not a new gap: Pinnacle's feed
carries one Premiership game and no URC, The Odds API's active rugby keys are
NRL and the Six Nations only, and API-Sports lists every game with no
bookmaker yet. On the pool, rugby rows from 15 Nov were priced on every past
match day (5 Dec 11 of 11, 12 Dec 12 of 12; 1 of 6 on 28 Nov and 1 of 5 on 13
Dec left as estimates); 19 Dec's 14 are unpriced only because API-Sports
prices late. Watch the 19 Dec rows after the day: if they stay estimates, the
API-Sports cache times (`AS_ODDS_TTL_FAR`, `AS_FAR_H`) are the lever.
