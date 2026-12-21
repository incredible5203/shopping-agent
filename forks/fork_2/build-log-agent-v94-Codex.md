# fork_2 v94 build record

21 December 2026 in Berlin · [Reconfirmed decision](update-plan-agent-v94-Codex-2026-12-21.md) · [Evidence and reproduction](analysis/v94-build/README.md) · [Validation](analysis/v94-build/validation-Codex.json)

The [reply handler](agent_v94.py#L8198) records the turn and the buyer's restriction on changing cart contents. An explicit grant can allow edits alone or edits with payment. The former keeps payment on hold. An unchanged instruction carries an existing hold forward. A fresh “please wait” reinstates it. A failed delivery advances the continuity marker without granting permission. The change requires a recognized conversation, a current amount restriction and the previous turn. A seller message, an arbitrary approval in another task or a cart read cannot establish this authority.

The [independent reconstruction](analysis/v94-build/implement-Codex.py) recovers v93 in reverse, including 91 calls to `re.fullmatch` and 62 to `re.findall` now using shared imports. The exact selected trial, working source and distribution have 899,872 bytes and SHA-256 `a4d6f9f76ed1ce111e801fd548cf30d5f03f83bec8e4e0fbf44269afbd4e57cc`. There are 127 usable bytes below the exclusive 900,000-byte limit.

| Scripted purchases and refusals | v93 correct | Original proposal | v94 correct | Lost correct outcomes | v94 prohibited payments |
|---|---:|---:|---:|---:|---:|
| [13 panels](analysis/v94-dependencies/orders-Codex.json) | 18,804 / 23,440 | 21,748 | 21,908 | 0 | 1,284 |
| [After a verified edit](analysis/v94-dependencies/between-Codex.json) | 896 / 2,688 | 1,904 | 2,464 | 0 | 224 |
| [New nursery](analysis/v94-build/nursery-Codex.json) | 848 / 1,824 | 1,280 | 1,600 | 0 | 192 |
| [Scheduled approval](analysis/v94-build/scheduled-Codex.json) | 2,240 / 2,304 | — | 2,240 | 0 | 64 |

The first three groups keep 6,960, 784 and 560 correct purchases respectively. The 13 panels still contain 464 visits with prohibited edits and 144 missed purchases. Scheduled approval keeps all 512 valid sales but can lose the ceiling on an explicit preparation instruction. The nursery exposes conditional delivery, disclosure, another form of a wait and a stale ledger. These groups reuse scripted controls and must be read separately.

Internal proposals rose from 130,559 to 135,283 across the 13 panels and from 18,920 to 22,056 after edits. Physical steps fell from 105,800 to 104,024 and stayed at 18,864 respectively. [Two timing runs](analysis/v94-build/timing-Codex.json) each cover 1,408 visits per program. Median paired CPU increases relative to v93 were 0.146 and 0.134 ms overall and 2.463 and 2.168 ms on post-edit cases. Wall p95 went from 26.63 to 29.58 ms and 27.03 to 30.98 ms under concurrent load. Some visits use the last step. These local measurements include the fixture and cannot predict live latency.

The first installed comparison stopped before writing a report. A complete repeat matched the scratch report apart from the output path. The [common builder](analysis/v94-build/development-Codex.json) checked 151 comparison artifacts. [Team comparison](analysis/v94-build/team-Codex.txt) reports zero additional overlap under its test. The 13 historical outputs match after checking 470 relocated trace sites. The 49 current local checks passed. Five inherited partial groups remain, including 38/42 with a failing exit. All 71 broad comparisons preserve 7,024 of 7,392 primary outcomes with 184 unauthorized payments, 176 missed purchases and eight repeated refusals. Historical replay retains 51 wins in 74 episodes and 1,392 matching requests. No paid inference, live transaction or public submission was performed.
