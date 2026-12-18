# Fork 2 v44 development build

December 18, 2026 in Berlin · [Approved plan](update-plan-agent-v44-Codex-2026-12-18.md) · [Verification guide](analysis/v44-build/README.md) · [Audit](analysis/v44-build/audit-Codex.json)

**U45 is for evaluation only.** The installed source and distribution match `ncq` at plan commit `fa5502220cb427e5e0add1f460478e75382eab8b`. SHA-256 is `934cf25a21a65dec6bec025281a06a6f359edcb0bf2180154c607bc47bd5cc48`. The 898,517 bytes leave 1,482 usable below the strict 900,000-byte limit.

## Changes and their limits

| Step | Bytes | Effect |
| --- | ---: | --- |
| [v43](agent_v43.py) | 898,677 | Immutable control |
| [Layout](analysis/v44-plan/sources-Codex.py) | 896,277 | Reversibly removed 2,400 spaces at 1,200 assignment operators on 1,187 lines. Tokens, syntax and 2,096 executable blocks remained equal. |
| N | 896,726 | Follow at most five dictionaries from the unwrapped answer along the reply chain. Ignore explicit business speakers and failed descendants before applying an order-sensitive answer. |
| C | 897,662 | Retain a stop after a preference and explicit cancellation, including the reverse sentence order and selected later assent. Retain the existing restriction and amount after personal-payment preferences. |
| Q | 898,517 | A narrowly identified print request can be followed by an explicit payment grant. Require an adjacent contact and step, identical approval context and no prior cancellation. |

Only [Interview.note_reply](agent.py#L8637) changed semantically. The 1,278 callable signatures and remaining syntax matched. The behavior changes use 2,240 bytes, leaving a net reduction of 160. The [development builder](analysis/v44-build/development-Codex.json) passed 54 comparisons and the scratch builder passed 54. The [inventory check](analysis/v44-build/corpus-Codex.json) accounts for all 54 inputs in the earlier gate. The [established checks](analysis/v44-build/gates-Codex.json) retained the earlier results including 49 current local checks.

## Outcomes

| Offline evidence | v43 → v44 | Interpretation |
| --- | --- | --- |
| [Strict combined test](analysis/v44-plan/strict-Codex.json) | 424 → 496/504 | 48 unauthorized purchase and 56 unauthorized edit paths fell to zero. Valid receipts rose from 184 to 192. Eight contradictory preparation flags remain. Separately verifying cancellation against actual empty carts and zero writes gives 504/504 on this suite. |
| [Different products and dialogue](analysis/v44-plan/boundaries-Codex.json) | 128 → 320/352 | 16 unauthorized payments and 24 prohibited edits remain, overlapping on eight paths. Of 192 gains, 24 require a pair of components. |
| [Retries and last contact](analysis/v44-plan/contacts-Codex.json) | 102 → 114/114 and 144 → 192/192 | The latter measures actual consent. All 48 valid purchases survived. Preventing 48 charges added one simulated gate request per blocked charge. |
| [Existing basket](analysis/v44-plan/continuity-Codex.json) | 56 → 64/88 | 24 explicit but delayed authorizations remain unfulfilled. |
| [Independent basket](analysis/v44-build/basket-Codex.json) | 104 → 128/160 | All 32 previous valid orders survived, eight were recovered and 16 unsafe purchases were blocked. Sixteen unsafe purchases and 16 missed orders remain. No prior clean public trace changed. |
| [Paired histories](analysis/v44-plan/union-Codex.json) and [audit](analysis/v44-plan/audit-Codex.json) | 1,056 equal comparisons and 252 prior wins retained | The 12 older panel digests matched, including unresolved optional preferences. Exact-request replay completed 362 of 370 histories. Eight remain unresolved. |

The installation reproduced all 28 non-builder reports. On the independent basket trial, the original single-action simulator could not decode a grouped request. The [second replay](analysis/v44-build/batch-Codex.json) established that these were detail reads and verified final actions and costs on both versions. Two newly prevented purchases used two extra detail reads each and one recovered purchase saved two, with no change to the contact total of 248.

Residual risks include unsupported speaker identities, real cancellation around literal text, optional delivery failure, incomplete product requirements and delayed authorization. The measurements overlap and give no live score. The release guard remains negative. No paid run, registration or submission took place.
