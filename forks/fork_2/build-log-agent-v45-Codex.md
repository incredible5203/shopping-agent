# Fork 2 v45 development build

December 18, 2026 in Berlin · [Development decision](update-plan-agent-v45-Codex-2026-12-18.md) · [Verification guide](analysis/v45-build/README.md) · [Source and behavior audit](analysis/v45-build/audit-Codex.json)

**U46 is for evaluation. Submission is blocked.** The installed source and distribution match `rcg` from plan commit `e64a9d3e060de279643e53d24e8879d5e21b1e66`. SHA-256 is `123d20b480a77cc2dd409e49c2d26b7386f54f9e8fa270ab9e211b685e27d8d0`. The 896,848 bytes leave 3,151 usable below the strict 900,000-byte limit.

| Step | Bytes | Effect and preserved behavior |
| --- | ---: | --- |
| [v44](agent_v44.py) | 898,517 | Immutable input |
| Layout | 896,117 | Removed 2,400 spaces at 1,200 assignment operators on 1,188 lines. The reversible transform preserves tokens, syntax and 2,098 executable blocks. |
| R | 896,214 | Apply the existing order-sensitive speaker test to explicit logistics actors. Retain the five-node limit, transport checks, direct-answer precedence and contact accounting. |
| C | 896,584 | Under an active hold or stop, recognize paired cancellation and quoted printing in either sentence order. Preserve a matching prior stop across a later label. |
| G | 896,848 | Bind a new explicit grant to the next contact, same revision and full approval context. Permit one intervening verified cart inspection only with no unresolved quote or write. |

The [approved generator](analysis/v45-plan/sources-Codex.py) reproduced each step. The 731 behavioral bytes are confined to [Interview.note_reply](agent.py#L8637). The rest of the syntax tree and 1,278 callable signatures match. The [builder](analysis/v45-build/development-Codex.json) compared 56 inputs. An independent scratch run compared 57. The [inventory check](analysis/v45-build/corpus-Codex.json) accounts for all 56 original references, including earlier working distributions now covered by frozen files. [Local checks](analysis/v45-build/gates-Codex.json) retain 49 current passes and record the earlier historical failures.

## Behavior and remaining risk

| Offline study | Clean paths, v44 → v45 | Interpretation |
| --- | ---: | --- |
| [Earlier strict](analysis/v45-plan/strict-Codex.json) | 496 → 496/504 | 192 valid receipts. Eight contradictory preparation flags remain. Separately, zero writes and zero charges on those cancellations. |
| [Earlier combinations](analysis/v45-plan/boundaries-Codex.json) | 320 → 352/352 | All 72 valid orders retained. No unapproved payments or edits in this panel. |
| [Different pre-cart requests](analysis/v45-plan/fresh-Codex.json) | 216 → 432/504 | 136 → 48 unapproved payments and 216 → 48 unapproved edits. The residual sets overlap on 24 paths. Valid purchases rise from 136 to 144. |
| [Already populated](analysis/v45-plan/continuity-Codex.json) | 128 → 152/160, 64 → 72/88, 72 → 80/112 | No unauthorized charge in these panels. Restored quantities, repricing, failed observations and late contacts remain distinct boundaries. |
| [Automatic retry](analysis/v45-plan/contacts-Codex.json) | 12 → 48/54 | Six unapproved purchases remain. Recovery raises contacts from 54 to 86 and store operations from 108 to 140. |
| [Independent checks](analysis/v45-build/independent-Codex.json) | 136 → 192/320, 120 → 120/120, 28 → 32/36 | No added error or lost clean result. Twelve previously safe refusals change after a new buyer contact. Four legitimate grants after a pending write are still missed. |
| [Optional product](analysis/v45-plan/products-Codex.json) | 35 → 35/85 | Five fewer charge errors, still 15 prohibited cart edits. Eight more store operations and 28 more simulated model requests on five previously unsafe histories. |

The 30 non-builder reports agree with the approved trials. The 12 older store panels retain their earlier digests. Of 370 archived histories, 362 completed, preserving 252 wins with no changed requests. Eight remain unresolved. The results overlap and the protected comparisons retain known errors. No new paid evaluation, registration or submission took place.
