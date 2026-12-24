# Tennis surface: eighth check, nothing to ship (24 Dec 2026)

HQ planner task: ESPN tennis results carry no surface, so every result since June is rated as hard court.

- Sources re-probed 24 Dec: Sackmann `wta_matches_2026.csv` and `atp_matches_2026.csv` 404, tennis-data.co.uk 403 from the sandbox, ESPN has no surface field. No free automatable source.
- A maintained tournament map was tested on history on 13 Oct (`tools/tennis_surface_eval.py`): WTA n=2,686 +0.0024 log loss worse, p(worse) 0.88; WTA clay events n=631 +0.0060 worse, p 0.86; ATP n=1,523 +0.0031, p 0.95. Rule 3 gate (p(worse) <= 0.30) fails.
- The live gap sits in two WTA 125 clay events (33 picks, `claude/wta-below-quote-surface-2026-12-23.md`), too few to fit on (Rule 1). No WTA/ATP clay events until the spring; nothing in the live window would change price from a map before then.
- Not repeated: the clay-only `surfaceWeight` test proposed on 23 Dec needs the Sackmann history cache and is better run when a 100+ pick clay window exists.

No code change. Gates: n/a.
