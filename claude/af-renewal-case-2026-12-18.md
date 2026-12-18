# API-Football renewal case for 2 Jan 2027 (18 Dec 2026)

The office review of 18 Dec (task 2) asked for a renew-or-not number before
the Pro plan ends ("Pro, ends 2027-01-02, 7,500 calls a day",
`claude/confirm-odds-api-events-2026-12-11.md`). Read on the committed
archives only (pool, results ledger, `predictions/`); no call was made.

## What rides on it

| | API-Football | everything else |
|---|---|---|
| Core-league Card-reachable legs (60%+, `core_league`), first real price, 10 Nov to 21 Dec, `pool_rows` | **197 of 218 (90%)** | ESPN 15, Betfair 1, estimate 5, The Odds API 0 |
| Football Daily List picks, 17 Nov to 17 Dec (results ledger) | **90 of 109 (83%)**, AF wider leagues; 79 settled, 64 won v 64.7 quoted | 19 core; 18 settled, 15 won v 15.6 |
| Football board rows, 18 Dec archive (`predictions/2026-12-18.json`) | **729 of 1,124 (65%)** | 395 |

The Odds API's football fallback (`ODDS_API_FOOTBALL`, built 1 Dec) has
priced none of these legs first (its country keys turned out to be cups and
UEFA competitions, `claude/odds-api-country-keys-2026-12-01.md`). So for the Card the
answer is almost one-for-one: without API-Football, nine core legs in ten
start the day as an estimate, and the Card admits no estimate.

## The last lapse is not a test of going without

The plan lapsed on 30 Nov at about 19:55 UTC and came back on 2 Dec at about
18:00 UTC (138 API-Football first prices land in that hour, after a day and
a half of single figures). That is 46 midweek hours, covered by cached day
files, the free tier's 40-call Card reserve (`AF_PRICE_RESERVE`) and carried
copies (`ODDS_CARRY_MAX` 36h). A month without it is not comparable: the
builds spend about 800 calls a day (`AF_PRO_USE_DAY`) against the free
tier's 100.

## The date

2 Jan 2027 is a **Saturday**. If it lapses at the same hour as 30 Nov, the
Saturday prices are mostly read already but Sunday 3 Jan's fixtures would be priced from the
free tier's 40 reserved calls. The build warns from three days before the
end (`af_plan_warnings`, 30 Dec) in the log, the coverage line and the
briefing pushes.

## Reading

Renew, and before Saturday 2 Jan rather than after it lapses, if the Card
and the wider-league Daily List are to keep running as they are. That is
Douglas's call (it is a payment); nothing in the code changes either way.
