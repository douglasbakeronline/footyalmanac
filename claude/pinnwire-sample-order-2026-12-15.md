# Pinnacle's same-start sample, closest-looking events first (15 Dec 2026)

**What the log said.** The 15 Dec 11:05 UTC build's "pinnwire misses:" line
left 13 NBA legs (9 of them Card-reachable, Card unpriced other sports: nba
9), 81 college basketball, 3 rugby and 2 tennis legs "not listed", with
"NCAA 60" among the leagues starting at the same times. The sample beside
each leg named the first three events at its start in feed order: Boston
Celtics v Washington Wizards (88%, Card-reachable) sat beside three junior
and women's ice hockey games, UConn Huskies v Delaware State Hornets beside
three hockey games, Newcastle Falcons v Bath Rugby beside three football
games. So the line could not say whether the NBA game is on the feed under
another name or not there yet, nor show a college spelling for
`PW_SPELLINGS`, which is how Kansas City Roos / UMKC was found on 8 Dec.

**What shipped.** The same-start events are ordered by `groupings._pw_like`
before the three are named: most distinctive name words shared with the
leg's sides first (a 4+ letter prefix counts; "State", "University",
"United" and the like do not, `PW_LIKE_STOP`), then a league sharing a word
with the leg's competition (NCAA, NBA), then the nearest start. The league
counts are unchanged. Log only: nothing is matched or priced differently.

**Card effect.** None directly. NBA legs make up most of the Card's
non-football volume, and an NBA leg priced only by ESPN's DraftKings line,
or by nothing, is the "Card unpriced, other sports" count. The next build's
line says which: the NBA game itself beside the leg (a spelling or a
kick-off) or no NBA game at that start (not on the feed yet, 37h out).

**Next.** Read the line on the next CI build. A college pair named under
another spelling goes into `PW_SPELLINGS` with a test, as UMKC did.

Tests: `tests/test_pinnwire_miss.py` `PinnWireSameTimeOrder` (the 15 Dec
hockey-first sample rebuilt; NBA league before others; common words do not
count). `CARD_RULE` stays 14.
