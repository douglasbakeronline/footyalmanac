# The context desk went quiet, and the build now says so (20 Dec 2026)

**Finding.** The context desk (the claude.ai scheduled task "Almanac context desk", 06:40, 12:40 and 20:40 London) pushed its last read to the `context-desk` branch at 19 Dec 06:57 UTC. Every run since (19 Dec 12:40 and 20:40, 20 Dec 06:40 and 12:40) failed on the plan's usage limit (`ROUTINE_RUN_FAILURE_REASON_USAGE_LIMIT_REACHED`), as did the Super Human sessions on the same model. The build only ever printed "0 from the desk", which a quiet day prints too, so nothing flagged it for 33 hours.

**Effect.** List and reserve picks at 70%+ that the API key does not read (it spends 8 units a day, Card picks first) went unread, so an avoid the desk would have found could reach a slip.

**Change.** `context_review.desk_freshness` reads the UK day's desk file and the day before's (the same fetch `desk_load` makes, cached per process), takes the newest read stamped at or before now, and calls it stale at `DESK_STALE_H` (14) hours or with no read (the desk's longest planned gap is ten hours). `groupings.py` stores it as `context.deskFresh` and prints "context desk: newest read ... (Nh old), N read(s) on file", plus a GitHub `::warning::` when stale. On 20 Dec 16:30 UTC against the live branch: newest 19 Dec 06:57, 33.8h old, 61 reads, warning.

**Not changed.** What a desk read does, the API's allowance, the scheduled task itself (its model and schedule are Douglas's, in the Claude app).

**Tests.** `tests/test_context_desk_fresh.py`.
