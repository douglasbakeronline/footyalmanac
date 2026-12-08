# Pinnacle's not-listed legs read against the events at the same start (7 Dec 2026)

Build session, 7 Dec 2026 21:17 London. A log line, no rule or price changed.

## The first read of "pinnwire misses:"

The 7 Dec 17:08 UTC build, the first with #703's line:

    pinnwire: matched 0, legs 90, events 1046
    pinnwire misses: ncaab not listed 80, no money line 2; tennis not listed 8
      | events by sport: 1 655, 3 139, 2 83, 4 81, 10 29, 5 19
      | no money line, feed shape: {... "num_0":["money_line","number","spreads",...],"money_line":"NoneType"}

So the feed has not changed shape: the parser's path (`periods.num_0.money_line`)
is still there, and the two "no money line" legs are listed games whose full-time
line is not yet up (`null`), which is normal for a game a day or more out. The
start times are not the cause either (no "kick-off differs"). Nearly every miss is
"not listed": no Pinnacle event carries both names, while the feed holds 139
events under sport id 3 (basketball). ESPN priced 11 of 93 college legs on the
same build, so these are the college list and reserve picks with no price at all,
which the Daily List hides under its 1.05 college rule.

What the line could not say is whether those 139 basketball events include the
college games under other names (a spelling to map, as `PW_SPELLINGS` does for
Toulouse), lie only within a horizon shorter than the board's (the legs run up to
three days ahead), or are the NBA and other leagues alone (nothing to fix).

## The change

`groupings.price_pinnwire` now keeps every "not listed" leg and reads it against
the events starting within `PW_SAME_MIN` (15) minutes of its start, whatever their
names (`_pw_same_time`, `noGameAt` in `groupings.json` `sources.pinnwire`):

- `leagues`: the same-time events' `league_name`, counted over every such leg;
- `after`: legs starting after the feed's last event, with `lastStart`;
- `sample`: the soonest `PW_SAME_SAMPLE` (4) legs with up to three same-time events.

The "pinnwire misses:" line gains:

    | not listed, same start: NCAA 41, NBA 6; 12 after the feed's last start 2026-12-09T03:00;
      Iowa Hawkeyes v Indiana Hoosiers 08 00:00 = Iowa St v Indiana U [NCAA] / ...

## What the next build should tell us

- A college league among `leagues`, and the sample showing the same games: a
  spelling. Map the board names in `PW_SPELLINGS` (or fix `same_any`), with a test.
- Most legs counted in `after`: Pinnacle's free feed lists college games only so
  far ahead; they will price on a later build, nothing to fix.
- Neither (same-start leagues are other sports or the NBA): the free plan no
  longer carries college basketball; record it and stop asking Pinnacle for it.

## Why it matters for the Card

College basketball never reaches the Card, but tennis does (75%+ under rule 14),
and the same line covers its 8 not-listed legs (the Next Gen ATP Finals on 7 Dec,
which Pinnacle may name by initial). A spelling found here is a Card leg priced
instead of left at an estimate.

## Tests

`tests/test_pinnwire_miss.py` `PinnWireSameTime` (3 tests): same-time events and
their leagues named; legs past the feed's last start counted; no field when
nothing is "not listed". Full suite green, `nametest.py` clear.

## Not changed

Any Card rule (`CARD_RULE` 14), how a leg is matched or priced, any record.

## First read (8 Dec 2026, the 7 Dec 20:59 UTC build)

Neither a spelling nor a horizon. The events starting with the 80 not-listed
college basketball legs are ice hockey (the AHL 46, OHL 43, WHL 25, QMJHL 17),
Colombian and Peruvian football and Brazil's NBB basketball; not one is a
college game (UMBC v Bucknell at 23:00 sits beside Universitario v Alianza
Lima and Basket Osasco v Corinthians). The feed covers the hour and does not
carry college basketball. Recorded, nothing changed: Pinnacle is read once a
build for every sport, so the college legs cost no call, and the line keeps
saying so if the feed adds them back. The tennis legs (8, the Next Gen ATP
Finals among them) were not in the sample; the next lines will show them once
the college legs have started.

## Second read (8 Dec 2026, the 11:05 UTC build)

The first read does not hold. The same-start leagues now include NCAA 42 and
the sample set "UMKC v Denver [NCAA]" beside the board's Denver Pioneers at
Kansas City Roos (8 Dec 23:30): Pinnacle lists college games under short
school names. "UMKC" is mapped; the rest is in
`claude/pinnwire-competition-2026-12-08.md`.
