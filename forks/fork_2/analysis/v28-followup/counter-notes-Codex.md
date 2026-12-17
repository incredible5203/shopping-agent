# Read audit for three internal counters

The v28 control has SHA-256 `d60c369b9e1aa457a122bc4c8a4d8049b52c6cfb2ea4b8a9daa99d58c54d9d47`. A potential size saving concerns three tallies whose only apparent reads are their own increments. A competing explanation is that accounting, a copied object, or an external caller reads them indirectly. These five statements can save 157 bytes only if their removal preserves the public output and every remaining consumer.

- `_EnvLane.grouped` counts batches accepted by `keep_group`. The next retained observation, completion state, proved tools, and environment request count must stay intact.
- `_EnvLane.unused` accumulates discarded prefetched observations in `drop`. The `ahead_unused` event must still report the count of this drop. Preserve tool blacklisting, step synchronization and the remaining cached items.
- `Interview.list_asks` increments in `count_ask`. Keep the transition from probing to list questions, plus all message limits, assignments, delivery handling and traces.

Before any disposable change, check explicit and reflective reads and the public output path. Compare ordinary and failed calls, accepted, skipped and exhausted groups, delivery and non-delivery, repeated shopper questions, and complete loops. A negative control should suppress telemetry or alter the probe transition and fail even if the purchase remains correct. Reject any changed response, trace, guard, contact, charge, completion or action. Removing private object attributes inherently changes direct external inspection. Do not equate that change with identical object state.

## Results

The [counter-only transformation](counter-Codex.py) removes exactly the five statements at the following locations. Each attribute is initialized once and incremented in one place. The augmented assignment reads the previous count only to store the sum again. All 15 `getattr` calls, the one `hasattr` and the three direct `__dict__` lookups have fixed, different names. The remaining syntax matches after those five statements are omitted. Reinserting them restores the exact source.

| Private field | Initialization | Increment | Independent source of emitted data |
|---|---|---|---|
| `_EnvLane.grouped` | [open_groups](../../agent.py#L2021) | [keep_group](../../agent.py#L2120) | The environment request count is incremented by the actual dispatch. Retaining and consuming later observations does not increment it. |
| `_EnvLane.unused` | [open_groups](../../agent.py#L2021) | [drop](../../agent.py#L2039) | The `ahead_unused` event reads the number of skipped observations in the current call directly from `len(gone)`. |
| `Interview.list_asks` | [Interview._state](../../agent.py#L8236) | [count_ask](../../agent.py#L8625) | The list-mode transition, `msg_used`, current per-item lane counts, stored contacts and real action records remain. |

[The public entry point](../../agent.py#L16207) emits crash records if needed and a call summary based on `episode.env.count`, `len(episode.model_rows)` and `len(episode.step_rows)`. Its export list contains only `agent_main`. There is no counter read in its return value.

[The trace check](counter-check-Codex.py) compares the original, counter removal alone, the initializer reserve alone and both changes together. [All four observations](counter-Codex.json) have the same digest, `f200bcd1dccbc7fe9612c3edc22c8b86f14ee7ae9bbec684c3af760ace996702`.

- Seven grouped-observation routes preserve dispatch payloads, returned values, steps, remaining cached observations, proved and excluded tools, closed state and trace events. Two consecutive one-item drops each emit one skipped step. Dropping both together emits two. A completed group does not submit another call. The 422 retry and 402 refusal retain their separate counts and error events.
- Four local interview routes cover two successful deliveries, an undelivered first reply, single-question mode and no contact allowance. The real question, contact, cart and checkout functions run against a local store. The response interpreter supplies an empty record to isolate list accounting. The mode after every contact, complete event trace, shopper words, remaining allowance, request count, steps, actions and receipt match. A fixed clock makes the targeted trace comparisons deterministic.
- Nineteen full scripted agent loops compare emitted records, model calls, writes, shop calls, simulated costs and terminal receipts. The existing dispatch fixture asserts the exact exported call summary on every route.
- The intentionally broken alternative removes the skip event and keeps the interview in probe mode. Four group comparisons and two interview comparisons detect those changes.

| Trial | Bytes | Usable space below 900,000 |
|---|---:|---:|
| Initial v28 | 899,974 | 25 |
| Remove three counters | 899,817 | 182 |
| Numeric initializers | 899,310 | 689 |
| Both changes | 899,153 | 846 |

The counter removal adds no helper or branch and does not change observed telemetry. It does remove three private diagnostic attributes. A separate observer inspecting raw internal objects would see that difference. No inference about new paid performance follows from these local probes. Prefer the smaller intervention that gives the repair enough room. If any future code reads a counter, restore that field's initialization and increment together.

Reproduce from the checkout root with

```bash
B=forks/fork_2/analysis/v28-followup
T=$(mktemp -d)
git show 1573798d73c5242af2b608c280a4c4bcafa6ada8:forks/fork_2/agent.py > "$T/current.py"
python3 -IB "$B/counter-Codex.py" "$T/current.py" "$T/counters.py"
python3 -IB "$B/counter-check-Codex.py" "$T/current.py" > "$T/results.json"
cmp "$B/counter-Codex.json" "$T/results.json"
```
