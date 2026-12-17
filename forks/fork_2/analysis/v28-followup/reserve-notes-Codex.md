# Follow-up reserve for fork 2 v28

## Pre-trial decision

The working and distribution agents are 899,974 bytes at SHA-256 `d60c369b9e1aa457a122bc4c8a4d8049b52c6cfb2ea4b8a9daa99d58c54d9d47`. There are 25 usable bytes below the strict limit. This constrains independent authority trials. Storage changes have no score claim. The earlier helper-based reserve added calls on frequently exercised paths. A competing explanation for a faster local result would be timing noise or omitted initialization.

The candidate is confined to [the limit constructors](../../agent.py#L1681). Only adjacent direct numeric assignments of identical type are eligible. Group two through four in their original order with ordinary parallel assignment, retaining each descriptive field. Leave mutable values, formulas, chained assignments, annotations, and all prompts untouched. Initialization occurs when [the episode starts](../../agent.py#L2154) and when [limits are read again](../../agent.py#L2610). Consumers include request processing, search, messaging, checkout and final-step reserves. Any changed value, type, field order, or evaluation of a skipped expression is a failure even if aggregate outcomes improve.

Before recommending this reserve, require exact source restoration, equivalent expanded syntax, and the original stores on every ordinary branch. Reject new calls, conditions, extra decoded instructions on a completed path or extra runtime tuple construction. Record stack changes and compare interleaved CPU samples independently of instruction counts. Trace original and proposed stores, including long and short tasks, re-entry and interrupted writes. Deliberately swap values to show the checks reject a bad mapping. Independent full-agent replay and release gates are separate.

## Results and limitations

[The numeric initializer trial](reserve-Codex.py) saves **664 bytes** and leaves **689 bytes** of room. Its 899,310-byte SHA-256 is `0a0953068e9b68e49a42bb7769ee83d7788c16ed4feb9d55bdb9a36b1a38a091`. Apply `change(source)` to the initial v28 source or to an arm retaining the same limit constructors. It does not replace the working miner.

[The independent check](reserve-check-Codex.py) and [recorded results](reserve-Codex.json) cover 37 groups of 120 stores. Each becomes a load of one compiler-created immutable tuple and one unpack, with the original field names and store order. All 29 branches in the five affected methods have the same normalized destinations. The other 2,080 code objects retain their instructions, constants, signatures, exception tables and stack capacities. This comparison excludes source locations. No helper, conditional or runtime tuple builder was added. The full initialization sequence has 46 fewer decoded instructions. Two-field groups execute the same number. An interrupted write may have loaded a later constant sooner. No dynamic expression is moved.

The local store loader found all 115 uppercase strings unchanged. All 180 object fields and 100,172 ordered writes matched across 316 initializations and re-entry sequences, including short, long, zero, negative and boundary step limits. A forced interruption at each store for four task lengths matched the original write prefix and partial state in all 720 tests. Swapping the first two assigned values failed the source expansion and instruction comparisons, and all 316 independent state checks detected it.

Three methods use larger evaluation stacks. `set_times` and `set_sweep_limits` go from two slots to five. `set_routine_steps` goes from three to five. The other two stay at five. On CPython 3.12.15 the 60 alternating, warmed 1,000-constructor batches measured median process CPU of 12.733 µs for the control and 13.257 µs for the trial. The median paired increase was 0.493 µs per construction. Fewer decoded instructions give no guarantee of reduced elapsed time. The absolute cost is small and confined to initializing limits, but it is measurable. Keep this reserve optional and reject any missed deadline or change to a completed path. Roll back by omitting the transformation and rechecking the byte ceiling. Charged results and race performance are unknown.

To reproduce from the checkout root with the initial v28 development source, use

```bash
B=forks/fork_2/analysis/v28-followup
T=$(mktemp -d)
git show 1573798d73c5242af2b608c280a4c4bcafa6ada8:forks/fork_2/agent.py > "$T/current.py"
python3 -IB "$B/reserve-Codex.py" "$T/current.py" "$T/reserve.py"
python3 -IB "$B/reserve-check-Codex.py" "$T/current.py" > "$T/results.json"
```

The timing samples can vary. The file hash and structural and state checks must reproduce.

## Optional dictionary helper protocol

Keep this fallback independent of the initializer proposal. Earlier global shape helpers consumed extra CPU on repeated catalog ingestion. The different proposal confines reuse to request decoding, shopper dialogue and preparing cart-tool arguments. Exclude general schema walking, observations, row or detail processing, approval checks, payment parsing and the purchase decision. A helper still adds a Python call at each selected test. Require no invocation during the existing repeated ingestion, enum and checkout probes and show call counts during active conversation and cart preparation. Check exact inverse, type subclasses, booleans, a deliberately wrong exact-type test, all 352 original authority routes, both arm orders and timing separately. Reject any changed action or control outcome. Keep this arm optional even when the offline probes match.

The [measured variants](reserve-dict-Codex.json) preserved all 352 outcomes. Replacing 45 checks saved 301 bytes and added 8,000 calls, including 7,168 during cart argument preparation. Restricting the helper to request and dialogue processing saved 197 bytes and added 832 calls. The initializer change provides enough room for both selected behavior changes, so the plan excludes both helpers.
