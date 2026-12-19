# fork_2 v61 evaluation freeze

December 19, 2026 in Berlin · [Implementation](build-log-agent-v61-Codex.md) · [Frozen source](agent_v61.py) · [Metadata](agent_v61.json) · [Gate record](dist/gate-v61.json) · [Independent results](analysis/v61-build/README.md)

**Evaluation only. Remaining unsafe payments and writes block submission.** Source, distribution, approved trial and version file agree at 899,439 bytes with 560 bytes of available space. SHA-256 is `8d19aa93a3545414b6234173d8b2e3dc4f239e732ea9f0749ef489e5ac237a55`.

The [decision](update-plan-agent-v61-Codex-2026-12-19.md) at `790ed16ab25ba9083c74a1e0ee77e82e498bd417` was implemented at `08fd187b1c01282a9b6b4a6c2b20081cf4c52180`. The builder recorded `08fd187b1c01282a9b6b4a6c2b20081cf4c52180` as the repository revision at freeze. Source and distribution were checked at that revision. No earlier version file or record changed.

The bakery test improves from 150 to 156 correct decisions out of 168 and the ceramics test from 112 to 140 out of 164. The 108 valid purchases on these two tests stay intact. The independent yarn store preserves the same 304 correct decisions and 46 valid orders in 440 trials. It avoids four repeated approval questions and 36 unsupported inventory explanations. Eight charges still bypass a required notice in this store. The tests overlap with the original decision evidence.

The [development builder](analysis/v61-build/development-Codex.json) compared 94 peers. The freeze compared 94 and the [team check](analysis/v61-build/freeze-team-Codex.txt) covered 354 public sources. All 49 current checks pass. The original manifest and 17 complete regression reports match. They retain 3,531 passes across 4,156 cases, all 1,318 preservation cases, 252 replay wins, 362 completed histories and eight prior divergences in 370 attempts. The separate 672-dialogue study retains 132 unauthorized payments, 24 prohibited edits and 24 missed purchases. Historical test exceptions remain listed in the [check record](analysis/v61-build/gates-Codex.json). No new paid evaluation, qualification, submission or live competition took place.
