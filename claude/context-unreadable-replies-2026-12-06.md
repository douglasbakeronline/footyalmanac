# The context check's replies it could not read (6 Dec 2026)

The first live build after the committed-call rubric went out (#687, the
21:04 UTC build) printed:

    context check: on, 5 reads this build, 4 picks with a verdict (1 off the
    Card, 3 from the desk), 3 banker, 0 doubt, 0 avoid, 9.4 of 8.0 units spent
    today (1.4 of 3.0 on list reads); context: unreadable reply for Denver
    Nuggets; ... Kansas Jayhawks; ... Tennessee Volunteers

Three of the five reads were paid for and could not be read: a refresh of the
Nuggets (a desk banker from the afternoon) and two college basketball first
reads, all on the cheaper model. Nothing stored a miss, so each pick stayed
due and would have been asked, and paid for, again on every build until the
list's share ran out.

## Why, as far as the log could say

The log named no cause, so the three that fit were all met:

1. **Cut off.** The rubric asked the reader to "go through these flags one by
   one", and the cheaper model writes that working out before the JSON; the
   reply had 1,500 tokens. The prompt now asks for no working and no text
   round the JSON, and the room is `MAX_TOKENS` 2,500.
2. **A brace before the JSON.** `parse` took the text from the first `{` to
   the last `}`. It now walks the text and keeps the last JSON object that
   reads as a verdict, so working written out first, a code fence or a brace
   in the prose does not lose it.
3. **Not a verdict at all.** Nothing to parse. The log line now says which:
   `why_unread` gives how the reply stopped (`stop_reason`), how long its
   text was and how it ended.

If the next builds still print "unreadable reply", the reason is beside it.

## The cause, from the next build's log

The 21:48 UTC build, the first with `why_unread`, printed:

    unreadable reply for Denver Nuggets (no text; stop max_tokens; 0 chars)
    unreadable reply for Kansas Jayhawks (JSON cut off or not a verdict;
    stop max_tokens; 154 chars; ends: ...coach Bill Self misses the game
    after a heart procedure and Ty)

Both ran out of room, at 2,500 tokens, one before writing a word. The models
think before they answer whether the request asks for it or not, and that
thinking counts against `max_tokens` with the reply and is billed as output
(platform.claude.com/docs, Thinking and Steering thinking: adaptive and on by
default, "prompt instructions like 'answer directly' don't reliably stop"
it). So cause 1 it was, and asking for no working in the prompt was never
going to be enough. As those pages advise:

- **Room for both**: `MAX_TOKENS` 6,000. Only what is written is billed.
- **Less thinking on the list's reads**: `EFFORT` `{"list": "low"}`, sent as
  `output_config.effort`. The Card's reads keep their model's default: they
  have been landing, and they decide a staked group. Whether the cheaper
  model accepts "low" is not stated on the page read, so a 400 naming the
  field is retried at once without it and the model is remembered for the
  run (`_NO_EFFORT`). A refused request costs nothing.

The Kansas reply shows what the check is for: it had found the coach missing
the game before it was cut off.

**The units are rougher than they looked.** `COST` was estimated from the
reply and the searches, not from thinking. A list read that thinks at low
effort may still cost more than 0.3 of a Card read in money. The Console's
monthly limit is the hard stop and a refusal pauses the check, so the worst
case is that the API's reads stop earlier in a month, not a bill. The desk
(the plan, not the key) is the route that reads every pick either way.

That day's list share was already spent (3.0 of 3.0, on failed reads repeated
by the builds before the miss was stored), so the first list reads under this
are the first build of 7 Dec. Check its context line.

## Not paid for twice

A reply that cannot be read is stored. A refresh leaves the earlier call
standing and re-stamps it; a first read is kept as unread with `err:
"unreadable"` (never a call: no chip, no mark, off no slip). `due` then
brings the pick back only at its next read window (8 hours before the start;
the Card's 3-hour read too), not on the next build. The desk's reads still
take its place whenever they are newer.

## The 9.4 of 8.0 units

A one-day artefact of the switch, not a leak: the day's ledger already held
eight reads made by the old code, which counted every read as one unit and
knew no list share, so the new code's list share (3.0) started from nothing.
From 7 Dec the Card has 5.0 and the list 3.0. The Console's monthly limit is
the hard stop either way.

## Files

`context_review.py` (`MAX_TOKENS`, `EFFORT`, `_NO_EFFORT`, `call`, `reply_text`,
`parse`, `why_unread`, the prompt's last lines, `review`), `tools/context_desk.py` (the brief's wording),
`tests/test_context_unreadable.py` (new).

## Roll back

`git revert` the merge. A stored miss reads as plain unread to the old code.
