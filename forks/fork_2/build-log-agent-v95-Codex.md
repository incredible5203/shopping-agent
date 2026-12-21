# fork_2 v95 implementation record

21 December 2026 in Berlin · [Decision](update-plan-agent-v95-Codex-2026-12-21.md) · [Evidence and reproduction](analysis/v95-build/README.md) · [Validation](analysis/v95-build/validation-Codex.json)

**Evaluation build.** The installed source and distribution have 899,940 bytes, 59 bytes of room under the strict limit and SHA-256 `3f5018a22220de1bc99e9d634c0b8095659ba6b6a90798cfd8f26544cff14f82`. Frozen v94 is unchanged.

## Implementation and review decision

The [independent reconstruction](analysis/v95-build/implement-Codex.py) reproduced `bound95` exactly and rejected it. The helper had displaced the execution decorator on `finish`. Broader trials also exposed avoidable reads, forgotten vetoes and literal card instructions that no longer led to permitted purchases. The revised candidate `proof95` has a separate identity. Each intervention, preserved outcome and remaining cost is recorded in the [implementation study](analysis/v95-build/README.md).

1. `Request.read_budget` and `request_scope` recognize the limited single-approval basket and keep the stricter boundary at an equal price. An amount equal to “at least” blocks payment. Equality under “exceeds” remains permitted when all other evidence is valid.
2. `Interview.note_reply` keeps a wait or total request active on that turn. `CartGate.reply_holds` retains explicit buyer vetoes under the scheduled hold. A complete instruction after a quoted imprint is distinct from words printed on the product. `card_ok` can contribute only to refusal for a matching approval.
3. `Ending.cap_stop` is shared by the main loop and the final recovery path. An exhausted single approval, a current grant, matching live total and limit, no outstanding work and a usable refusal action are all required. `quiet` can give a neutral reason. An independent request for the total is still vulnerable to a later generic approval.

| Paired local checks | v94 | v95 | Limits |
|---|---:|---:|---|
| 22 primary panels | 30,484 / 34,640 | 32,724 / 34,640 | 2,240 corrected, no lost correct row, 10,528 valid orders retained |
| Prohibited charge rows | 3,876 | 1,636 | 464 prohibited edit rows and 144 missed purchases remain. Faults overlap |
| Internal attempts / external steps | 209,071 / 167,608 | 212,037 / 167,560 | +2,966 attempts and 48 fewer steps. No additional primary contact, model request or external step per visit |
| Lighting | 648 / 848 | 792 / 848 | 144 additional blocked-attempt cases. 48 withdrawals and eight changed-stock cases remain |
| Outdoor | 200 / 256 | 216 / 256 | 12 prevented charges and four restored sales. Eight charges and 32 misses remain |
| Literal instructions and attribution | 20 / 34 | 33 / 34 | Seven safer outcomes cost 31 extra local requests and give a false explanation. Three overlap the outdoor study |

The price safety gain justifies keeping the revised file for local evaluation. It does **not** clear the resource and explanation conditions for release. [Stress](analysis/v95-build/validation-Codex.json) still has 256 prohibited charges and 24 tracking failures including 12 unfinished visits. These are targeted synthetic visits with shared inputs, not independent samples of race performance. [796 matched timings](analysis/v95-build/timing-Codex.json) show a median paired CPU increase of 0.130 ms and wall p95 of 13.272 to 14.276 ms. Some visits use the last step.

The [common builder](analysis/v95-build/development-Codex.json) compared 152 artifacts. [Team checks](analysis/v95-build/team-Codex.txt) found zero additional overlap under this test. All 49 current checks, 23 store scenarios and 71 broader comparisons retain their required results. The 13 historical outputs reconcile after the recorded behavioral changes and 470 matched trace sites. Local replay retains 51 wins in 74 recorded episodes with 1,392 matching requests. Five older incomplete groups remain at 38/42 with a failing exit, 1/4, 3/4, 15/25 and 5/7. No live purchase, submission or paid evaluation was run.
