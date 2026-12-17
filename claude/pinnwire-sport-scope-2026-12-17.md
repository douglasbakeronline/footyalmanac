# Pinnacle's miss reads kept to the leg's own sport (17 Dec 2026)

## What the log said

The 17 Dec 11:39 UTC build (run 50044261525) left 32 Card-reachable rugby
and NBA legs unpriced by Pinnacle (matched 3 of 175 legs, 1,421 events).
Its "pinnwire noGame:" line read them against the whole feed, every sport at
once:

- Premiership: Newcastle Falcons v Bath Rugby (81%): "its competition:
  Coleraine v Bangor [Northern Ireland - Premiership], Crusaders v Glentoran
  [Northern Ireland - Premiership], Dundee United v Kilmarnock [Scotland -
  Premiership] (+9)", twelve football games, so the line could not say
  whether Pinnacle carries the rugby Premiership at all.
- NBA: Boston Celtics v Utah Jazz (88%): "near: Aberdeen v Celtic".
- NBA: Brooklyn Nets v Orlando Magic: "near: fnatic v magic" (esports);
  Spurs v Bulls "near: BUL FC v Maroons"; Pelicans v Kings "near: St. Pryve
  St. Hilaire v Orleans, Pelicans v TPS"; URC: Zebre v Benetton "near:
  Treviso v Carpi".

The feed numbers its sports (`sport_id`; "events by sport: 1 684, 4 241, 3
234, 2 96, 5 53, 10 46") and nothing mapped them to the board's sports.

## What changed (log only)

`groupings._pw_sport_ids` reads the feed's id for each board sport from the
events whose two names are a board game's (either order, any day), every
leg the build holds, football's included: Pinnacle is never asked to price
football, but the board's football games name the feed's soccer id. Each
board sport takes the id most of its matched events carry.

`_pw_of_sport` then keeps the `near` names, the "its competition" read
(`_pw_in_comp`) and the same-start sample (`_pw_same_time`) to events of the
leg's own sport where that id is known, else to events of no id another
board sport holds (so a rugby leg with no matched rugby game still leaves
out football and basketball). An event with no sport field, or a build with
no ids read, is named as before. The same-start `leagues` count keeps every
event at the start, as it was.

The "pinnwire misses:" line now says what it read: "events by sport: 1 684,
3 234 (read as football 1, nba 3)".

## What to read on the next build

- "(read as ...)" after "events by sport:" names football and the NBA at
  least. If rugby is named, Pinnacle carries some rugby and the unpriced
  Premiership and URC legs are a spelling or a timing; if rugby is not named
  and "its competition" is empty for Premiership legs, Pinnacle does not
  carry the rugby Premiership, and its prices must come from API-Sports or
  The Odds API.
- Nothing is priced differently: the matching itself (`pw_same`, the
  kick-off) is untouched, and no Card rule moved (`CARD_RULE` 14).

Tests: `tests/test_pinnwire_sport_scope.py` (the 11:39 build's shapes).
