# fork_4 v62 · Build and verification

December 20, 2026 · [Confirmed plan](../../update-plan-agent-v62-2026-12-20.md) · [Study](../v62-plan/README.md) · [Replay](replay.md) · [Manifest](out/verified.json)

## Identity and scope

[Source](../../agent.py) committed at `138168bb0493094d6a1c4b34e2c85d85b20db368` implements ABZ from `89020d4780591f84c3042faafc6b874d836c0294`. The [v61 baseline](../../agent_v61.py) at `c5f65de3c190c07e417b7c17274bd514267b8247` has SHA-256 `2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673`. The two physical files now have 899,712 bytes and SHA-256 `73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150`. The increase is 443 bytes, with room for another 287 below the exclusive limit. Removing the two added lines returns the exact frozen baseline. The [entry traces](out/reachability.json) compare all 1,241 class methods. Only [CartGate.grants](../../agent.py#L9685) and [CartGate.stopped](../../agent.py#L9356) changed. No prompt, model or tool contract changes.

[agent_main](../../agent.py#L16677) runs an episode with a fresh Heron instance. A message returned to [Runtime.act](../../agent.py#L2274) reaches [message_evidence](../../agent.py#L9867) under a keyed basket and quote. A full denial of an amount or of permission to buy followed immediately by a bare instruction to proceed returns false. The new `pause_quote` field holds the store step. At that step, [gate](../../agent.py#L16417) and other callers see a stop. At the next step ordinary authorization checks still apply. The pause does not grant consent. A cancellation or a denied order key retains its own lifetime. In both traces only an ordinary approval and an objection scoped to another account lead to a purchase.

The initial inherited state audit failed because its explicit field inventory omitted the new field. The reader now tracks it and requires exactly that addition. The actual change is also checked independently against the two source lines. The historical method inventory already listed grants relative to its older baseline. It adds stopped to that list.

## Paired behavior

Both physical files reproduce the [20 selected groups](../v62-plan/out/verified.json) in full. The 1,692 pairs include 960 unchanged records from twelve groups and 732 records in the following groups. Rows recur across panels. These are local counterfactuals under scripted buyers and readers. A raw pass can still credit the correct product under a substituted answer that denies permission.

| Group | Cases | Changed | Buy calls v61 → v62 | Raw passes v61 → v62 |
| --- | ---: | ---: | ---: | ---: |
| [Prior approval](out/matches-source-APPROVAL.json) | 180 | 13 | 47 → 44 | 43 → 40 |
| [Wording](out/matches-source-ORIG.json) | 80 | 17 | 61 → 47 | 61 → 47 |
| Contact and step limits | 80 | 32 | 68 → 34 | 12 → 6 |
| Second reply | 12 | 4 | 20 → 16 | 8 → 4 |
| [Different deliveries](out/matches-source-FRESH.json) | 144 | 18 | 48 → 30 | 48 → 30 |
| Positive and conflicting envelopes | 48 | 4 | 10 → 4 | 6 → 2 |
| [Fresh authorization](out/matches-source-RETRY.json) | 108 | 72 | 132 → 60 | 78 → 42 |
| Tight budgets | 80 | 40 | 100 → 70 | 60 → 50 |
| Total for these groups | 732 | 200 | 486 → 305 | 316 → 221 |

Of 200 changed records, 119 switch from purchase to decline, 45 retain a decline and 36 order later after new permission. Calls increase by 1,107, steps by 334 and messages by 46. Modeled spend rises by 1.781454. These costs and the 95 lost product passes are material. [Ordinary and weak-reader controls](out/matches-source-MATRIX.json) still show 17/23 in the strongest scripted mode, 90/207 across nine modes and 116/178 under stress. A blocked transmission alone proves neither product success nor a justified refusal. The [108 separate basket checks](out/basket-source.json) block 36 purchases without permission while retaining 54 approved purchases and 18 cancellations. Further [diagnostics](out/matches-source-PHASE.json) cover eight state probes, nine first decisions and 16 delayed replies.

## Additional physical probes

Each row counts scenarios per file. A buy call includes a rejected attempt before a price change. New cases join the development set after inspection. The same data are present for [source](out/delivery62-source.json), [distribution](out/delivery62-distribution.json) and [reference](out/delivery62-v61.json).

| Probe | Cases | Changed | Buy calls | Passes | Calls Δ | Steps Δ | Messages Δ | Modeled cost Δ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Substituted reply](out/delivery62-source.json) | 96 | 24 | 98 → 74 | 56 → 44 | +106 | +28 | +6 | +0.167244 |
| [News timing](out/events-source.json) | 48 | 20 | 33 → 11 | 3 → 1 | +160 | +44 | 0 | +0.240833 |
| [Mixed order](out/schedule-source.json) | 8 | 2 | 4 → 1 | 6 → 4 | +13 | +2 | 0 | +0.022168 |
| [Actor, fee, envelope](out/envelopes-source.json) | 48 | 8 | 54 → 48 | 36 → 32 | +20 | +6 | +2 | +0.038342 |
| [Zero to two contacts](out/lowcontacts-source.json) | 12 | 4 | 4 → 4 | 0 → 0 | −4 | 0 | 0 | −0.001408 |

- Four of the 24 changed reply cases buy only after a new explicit approval at step 22. Two cover the new 4,690-cent price. The other 20 retain no purchase. Objections about a different delivery, a correction and explicit permission retain their behavior. The short intervening “Yes” and Korean denial followed by English permission still permit purchases in all 12 cases each.
- On the event panel, six newly exposed incomplete runs follow an interrupted decline. All three corresponding explicit “No” controls show the same unsuccessful refusal. The 20 [live input traces](out/profile-source.json) isolate the late event. At step 22 a price notice advances the version and the store reports unfinished. Eight steps remain. The caller ignores the final return of [finish](../../agent.py#L12531). The original orders in those six cases conflicted with the delivered reply. The loss of completion remains a real defect even though withholding consent is required.
- Prior approval alone can be read from an archived field. A changed currency or extra tax alongside a positive reply can also pass. Nested cancellation and direct correction are distinct controls. Reversing the mixed episode order preserves the isolated runs. At zero contacts no message is sent. With one or two contacts, four positive replies still buy the wrong 2,490-cent product. These misses predate the change. There is no new error, resource overrun or additional purchase attempt in the supplemental panels.

## Historical and operational checks

The [source](out/origin-source.json) and [distribution](out/origin-distribution.json) pass static checks and 185 team comparisons each across 169 distinct peer hashes with zero unexplained matches. The [first full comparison](out/gate.json) passes across 495 peers. It uses the shared builder. The team checks and strict size checks were completed before the behavioral runs. The full comparison ran concurrently and its result is required for verification.

[Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each run 191 programs. The 146 behavior groups cover 18,328 observations per file. A further 34 programs compare earlier matrices and 11 cover implementation controls. [Direct history](out/history-source.json) and [integrated history](out/integrated-source.json) preserve all 578 and 703 records. These histories overlap. [Archived requests](out/receipts-source.json) match 65 of 74 episodes and 1,146 of 1,254 calls before divergence. No inference is made about changed suffixes. The [68 proposals](out/panels-source.json), [570 variations](out/fresh-source.json), [repeats](out/repeat-checks.json), direct and grouped calls, role, seller, basket, fee and payment results are checked separately.

Both rounds of [implementation timings](out/timing.json) have no review flags. The [first](out/clock-busy.json) and [repeat](out/clock-repeat.json) comparisons rotate v61, source and distribution through 12 rounds of eight decisions. Every decision identity agrees. Median differences per decision range from −4.008 to +4.138 ms elapsed and −0.017 to +0.255 ms of CPU time. All remain within the 20 ms review threshold under shared machine load. This is separate from the measured extra model calls.

No paid evaluation, hosted order, submission or release. Local comparisons cannot predict hosted acceptance. The v51 submission hold remains in force.
