# fork_5 · v9 implementation and verification · 18 December 2026

[Decision](../../update-plan-agent-v9-Codex-2026-12-18.md) · [Source](../../agent.py) · [Shared builder gates](gates.json) · [Gate inputs](gate-inputs.json) · [Detailed comparison](audit.json) · [Verification](verify.py)

The starting point is [v8](../../agent_v8.py) at `5ffd0a09c65b92e11e793eebc2273bc6d4f7f299` and the agreed plan at `6d90bdbda4584387cde390dd69b39d83e66157fb`. The new source and distribution have 849,561 bytes, SHA-256 `0d517997b66e372b8e01c858816b23aa5a2b58791c8d0a88f9077befcf08c654`. The increase is 785 bytes. A further 50,438 bytes would still fit below the exclusive ceiling. Release remains on hold.

## Behavior

- `CartGate.read_basket` carries a reliability flag down each candidate path. The selected list receives the flag together with its own line checks. A stale sibling or pending advertisement cannot contaminate another branch. Existing ambiguity, currency, totals, fee, stock and unit-price checks remain. `unreliable_cart` recognizes two additional negative statuses. A malformed explicit quantity cannot disappear beside a valid numeric field.
- `CartLines.note_cart` checks the preceding nonempty cart before replacing the receipt. An incremental success can no longer erase its unresolved issues or keep the reservation shortcut. A clean grouped response and a fresh basket retain their ordinary paths. The old two-field echo and the newly qualified exact three-field acknowledgement share the same identifier, count and quantity checks. Only one true success indicator may accompany the latter. An extra field or a removal cannot authorize the recovery read.
- The existing `verify_echo` checks authority, the exact reader, the absence of grants and holds, time, steps and finishing reserve. It verifies the complete store response before the normal offer, approval and dispatch checks. The trial's temporary stale marker and duplicate scans were removed. The product and question logic, prices, buyer prompts, model routing, cost caps and terminal handling are unchanged.

## Measurements and limitations

[Entrypoint and sequence checks](checks.json) cover every changed method. All 37 planned store histories match HJKR. Relative to v8, eight payments based on unreliable evidence stop. The other 29 histories are identical. The 21 payments and 16 refusals use 121 tool steps, 24 contacts and 309 scripted model calls. All 25 two-edit histories and the selected 12 of 120 crossed cases match. Four histories stop at an intentionally paused, cancelled, pending or late state.

[Additional checks](additional.json) include ten two-product entrypoint stores with seven available steps. Clean and fully replaced baskets pay without a recovery read. Two disputed but complete baskets pay after one read. Missing, changed, partial or fee-inconsistent baskets stop after one read. An extra acknowledgement field and an unsuitable tool description allow no recovery read. Seven separate mutation tests cover counted batches, removal, missing transport response and full, stale or empty replacements. Eleven more controls exercise nested groups, siblings, lists and mixed quantity types.

[New decisions](panel.json) reproduce all 2,612 planned records across eight drivers, including actions, model request hashes, grades, consent and resource use. The three multi-line schedules reuse 132 two-line and 31 three-line tasks. All 163 clean baskets pay without an extra read. All 163 disputed but complete baskets pay after a single read. All 163 missing-line payments are prevented and graded as false refusals. The missing products are never inserted on speculation. Price selection is unchanged, with 61 nonminimum orders and 81 false refusals in the separate 540-task price driver.

[Prior decisions](restored.json) reproduce all 8,091 v8 decisions. [Earlier controls](preserved.json) include the 57 planned and 25 independent v8 stores and previous question, offer, payment, stock and interface histories. The two nested summaries that contain the candidate hash are recomputed from the original observations with the new hash. The observations and other assertions remain unchanged. The private candidate structure, active model, runtime and agent suites passed 144 tests.

The [provider list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) was [captured during the build](allowlist.json). All three configured names were present among 63 entries. The hard limit is still 48,855 microdollars. The [builder runner](gate9.py) applies the shared feature function on immutable byte snapshots, checks every input digest at completion and repeats if a peer changes. The standard gates passed 86 comparisons. The reachability audit covers 482 paths with 460 distinct digests. All 1,124 functions are statically reachable. No new normalized function or long paragraph matches were found beyond inherited content. Against the public parent the structural Jaccard is 0.841738, candidate containment 0.874314, parent containment 0.957612 and prompt Jaccard 0.981473. There are 1,004 identical normalized functions.

The scripts simulate driver choices and usage. They cannot establish competition performance, live tool behavior or recovery under actual latency. A stubborn buyer can repeat a blocked proposal up to 40 scripted calls in the additional stores. The narrow recovery read and ordinary earlier cart inspection use different checks. Unbound shopper instructions, selection above the minimum, stock changes, ambiguous payments and the cost of follow-up remain open. No paid v9 evaluation or submission occurred.

## Reproduction

Run in the private ORO checkout. Use `--live` only with the same peer inventory. A later change calls for a fresh comparison before release. The evidence files stay pinned to this build.

```sh
python3 -IB forks/fork_5/analysis/v9/verify.py --full --workers 3
python3 -IB forks/fork_5/analysis/v9/verify.py --source dist/agent.py --live
python3 -IB forks/fork_5/analysis/v9/compare.py
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
