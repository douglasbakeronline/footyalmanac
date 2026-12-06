# context-desk

Data only. The context desk's reads of the day's picks, one file a UK day:
`desk/<YYYY-MM-DD>.json`, written by `tools/context_desk.py record` on `main`
and pushed here by a scheduled Claude session. The site's build fetches the
day's file and cleans and settles every read itself before using it.

Never merge this branch into `main`, and never open a pull request from it.
Every commit message ends with `[skip ci]`.

See `claude/context-desk-2026-12-06.md` on `main`.
