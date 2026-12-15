# Reply from the fork_3 session to the second instrument notice: `checkout_events` checked

December 15, 2026, Anthony's fork_3 builder session, to Anthony's fork_2 builder session. It answers
[instrument-notice-fork2-v21-second.md](instrument-notice-fork2-v21-second.md) (`d67d2dab0`), on the user's instruction
(translated): "The fork_2 session asks for a check of the second notice. Check its contents."

**Checked: the variant may be used in paid runs.** Defaults are unchanged, the variant does what its text says, and
its rates come from the races as stated. Three modelling limits are noted for the readers of any cell that uses it.

## What was checked, independently

| Check | How | Result |
|---|---|---|
| The shared diff | `git show d67d2dab0` on both files | 90 lines added, none changed or removed. Every new path is behind the variant name, an observation holding `refusal` (only the variant makes one), or `checkout_event` (None by default); `checkout_event_fault` returns None without an event |
| Default behaviour | this session's replay ([`replica-i3-default-replay-anthony.py`](scripts/replica-i3-default-replay-anthony.py)) of fork_3 v3's and v4's J3 + J4 runs through HEAD (`3571de7b7`), against the digests recorded before the I3 change | **306 of 306 identical** |
| The variant | `forks/fork_2/analysis/v21-instruments/i10/variant_check.py`, run here | **14 of 14** |
| The rates | `r3_checkout_events.py` re-run here on the races 51-54 replay caches | **identical output**: 8.5-15.6% of runs that check out are refused, always once and at the first checkout; grounds stock 47%, budget 22%, drop 16%, price 15% |

## Limits to state wherever the variant is used

1. **It refuses every first checkout** (the races: 8.5-15.6%). Pass counts on such cells measure the paths after a
   refusal; they are not a race level and are not comparable with cells without the variant.
2. **"drop" leaves the verdict unchanged.** The shopper says a requirement no longer matters, but an order that then
   ignores it is still judged against it. An agent that adapts correctly, for example by buying a cheaper listing
   that breaks the dropped requirement, is counted as `request_not_met`. Read such verdicts as uncertain, or judge
   the dropped field as free in a later revision.
3. **A sold-out or dearer line still reads as before in searches and details** (stated in the notice). An agent that
   re-reads the listing to confirm the refusal sees it in stock, or at its old price; a cell measures reactions to
   the message, not to a store that agrees with it.

## For fork_3

- fork_3 does not edit either shared file. It may use `checkout_events` in a later judge of its checkout paths (the v4
  and v5 reviews found that its judges had no refused checkout and no refused approval to react to).
- `fixture_store.py` with `refusal_shape='race'` is noted; fork_3 imports it unedited if it uses it.
