# Five core-league clubs rated without their prior season (11 Dec 2026, night)

## What was wrong

openfootball spells some clubs one way in its 2024-25 and 2025-26 files and
another in 2026-27. The build reads the prior season under the old names and
this season under the new ones, and joins them with `sources.match_team`.
Five names did not join:

| league | 2026-27 (and the board) | 2024-25, 2025-26 | why the matcher refused |
|---|---|---|---|
| gr.1 | AEK | AEK Athen | "aek" v "aek athen": under the containment's 4-letter floor |
| gr.1 | Aris Thessaloniki | Aris Saloniki | no containment either way |
| gr.1 | OFI | OFI Heraklion | under the 4-letter floor |
| be.1 | STVV | Sint-Truidense VV | ESPN's "Sint-Truidense" was aliased to "stvv" on 13 Nov; the prior's "VV" form was not |
| be.1 | OH Leuven | Oud-Heverlee Leuven | no containment either way |

Each of the five was rated as a club with no prior season: att / def 1.00
blended with this season's games. The Celtic's Law flag ("no prior season on
file") clears after `NO_PRIOR_GAMES`, so on the CI board, with 13+ games
played, nothing said so. Both leagues are core leagues, so these clubs' games
reach the Daily List bar and the Card (`groupings.card_league`).

## How it was found

The 11 Dec 16:55 UTC build's "unrated sides:" line named `eu.ec`
Sint-Truidense. The tie was refused because its domestic join failed; reading
why led to the prior pool. A full audit of every openfootball league
(2026-27 names against the 2024-25 and 2025-26 files, `match_team`) found
these five and nothing else that was not a promoted or relegated club.

## The fix

`sources.ALIASES`: "aek athen" -> "aek", "aris saloniki" -> "aris thessaloniki",
"ofi heraklion" -> "ofi", "sint truidense vv" -> "stvv", "oud heverlee leuven"
-> "oh leuven". Exact names only: AEK Larnaca and Aris Limassol keep their own
names (tested). ESPN's bare "Aris" stays refused against the prior pool (it is
ambiguous with "AE Lárissa"); it reaches the current file's name, which is
the path the topup uses.

A local fast build (no ESPN, so this season is thin) shows the change:
AEK now reads "2024/25 + 2025/26 so far", defence 0.868 to 0.713, AEK v Volos
68.6%; Aris and OFI likewise. On CI the shift is smaller (this season weighs
more by now) but it is a real prior restored, not a re-tune.

## What was not changed

No model constant, calibration or Card rule (`CARD_RULE` 14). The aliases also
reach `tune.load`'s replays through `_norm`, so the Monday check season reads
these clubs with their prior from now on, as the live build does.

## Tests

`tests/test_prior_season_spellings.py` (5): each 2026-27 and ESPN name
reaches its prior row, namesakes stay apart, PAOK and Gent unchanged. Full
suite 2,150 green; `nametest.py` clear.
