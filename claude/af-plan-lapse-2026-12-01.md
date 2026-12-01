# API-Football's plan named when it lapses (1 Dec 2026)

## What happened

The API-Football key ran on the Pro plan (7,500 calls a day) through 30 Nov.
The builds' own usage lines (`API-Football: N calls by build.py, M left today`):

| build (UTC) | calls | left today |
|---|---|---|
| 30 Nov 07:07 | 106 | 7,091 |
| 30 Nov 11:08 | 107 | 6,734 |
| 30 Nov 16:08 | 108 | 6,554 |
| 30 Nov 16:56 | 109 | 6,383 |
| 30 Nov 17:00 | 6 | 6,311 |
| 30 Nov 19:55 | refused: "You have reached the request limit for the day, Go to https://dashboard.api-football.com to upgrade your plan" |
| 1 Dec 00:02 | 21 (nametest) | 97 |
| 1 Dec 00:15 | refused again, same words |
| every build after | 0, "allowance used up" |

6,311 calls cannot go in three hours at about 110 a build, and a fresh UTC
day with about 118 in all is the free tier's 100 a day. The Pro plan lapsed
on its monthly date, as it did on 30 Oct 2026 (renewed within the hour that
time, `RELEASES.md`, the `AF_SPENT_TTL` entry). This time it was still lapsed
five hours later. Douglas was sent a push at 03:17 UTC.

What rides on it while it is lapsed: the football board's API-Football
leagues and cups, API-Football prices (`odds.af_odds_day`, most football
Card legs), kick-off times for La Liga, the Süper Lig, Brazil and the
Premier League (`AF_UNTIMED`, `AF_RETIME`), the Czech results (`AF_LAG`),
the markets sweep and half-time scores. The board keeps its last copy, so
the first days look normal; new fixtures then go unpriced and the Card
builds fewer football groups.

## What changed

Nothing said "the plan has lapsed": the log and the page read "allowance
used up", which is also what a busy day says.

- `sources.af_status()` reads `/status` once a run. API-Football documents it
  as not counted against the daily quota, and it is called even when the
  spent marker is set, since it is how a lapse is told from a busy day.
  `af_status_from` reads the body (`plan`, `end`, `active`, `limitDay`, `used`).
- `sources.af_plan_warnings(st, today)` words three cases: the subscription
  inactive; a daily limit under `AF_PRO_DAY_MIN` (1,000), the lapse; the plan
  ending within `AF_PLAN_WARN_DAYS` (3) days. Nothing when the plan is
  healthy or `/status` could not be read.
- `build.py` prints `API-Football plan: <plan>, ends <date>, <used> of
  <limit> calls used today` and each warning as a `::warning::`, and writes
  both to `data.json` `health.apiFootball` (`plan`, `planWarnings`).
- `daylist.py`'s coverage gaps name the warning in place of "allowance used up".
- `notify.py`'s briefings (four a day) end with one `Feed:` line while a
  warning stands.

## What the first CI build should print

With the plan still lapsed: `API-Football plan: Free, ends ..., N of 100
calls used today` and a `::warning::API-Football daily limit is 100 ...`.
Once renewed: the Pro line and no warning until three days before the end
date `/status` gives. If no plan line prints at all, `/status` failed
(network or key) and nothing else changed.

## The first build after it shipped

The push build of #618 (1 Dec, about 03:50 UTC) printed no plan line: `/status`
answered without a subscription block, most likely an `errors` body while
the plan is lapsed. Since #620 the build prints `API-Football plan: /status
gave no plan (<its errors, or its shape>)`, so the next build says what the
API answered.

The build after #620 printed `API-Football plan: /status gave no plan
(requests: You have reached the request limit for the day, Go to
https://dashboard.api-football.com to upgrade your plan.)`: `/status` is
refused once the day's limit is reached, whatever the documentation says, so
during a lapse it cannot name the plan. The refusal is the signal instead:
the builds spend about 800 calls a day (`AF_PRO_USE_DAY`), a tenth of the Pro
plan's 7,500, so a "request limit" refusal of `/status` is read as the lapse
and warned on like a free-tier limit (#621). A real busy day on the Pro plan
would have to spend nine times the usual to trip it. The first build of a UTC
day, before the free tier's 100 calls are gone, still reads the plan itself.

## Not changed

No model, no Card rule, no record. Prices still only veto legs. The renewal
itself is Douglas's: dashboard.api-football.com.
