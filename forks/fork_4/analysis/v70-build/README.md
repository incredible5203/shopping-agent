# fork_4 v70 · Prevent a second checkout at the recorded payment step

December 21, 2026 · [Decision](../../update-plan-agent-v70-2026-12-21.md) · [Control](../../agent_v69.json) · [Reproduction](replay.md) · [Manifest](out/verified.json) · [Archive](../../agent_v70.json)

## Scope and pins

**Local archive only. Release remains on hold.** The store can record a payment and leave the episode open. The retry path previously recognized pending replies but missed positive receipts with an explicit false replay flag. The change withholds another purchase while the same step remains current. A withheld request does not complete the order, perform a required exit or prove that refusing the shopping task is valid.

| Input | Revision or check | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| Frozen v69 | `42899dab7bba61f257419fc9f51c8a2fcdfeef4c` | 899,744 | `0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2` |
| [v70 decision](../v70-plan/out/verified.json) | `a5c8a5c20440159115bd92ce555d0b70cd01fd3e` | 192 evidence files | Reconstructed V, B, I and IB |
| Working source | `07bc924bdebebb3c89a117da10ef73cc118170ca` | 899,829 | `ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc` |
| Distribution | Independent file, equal bytes required | 899,829 | `ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc` |

The exclusive 900,000-byte limit leaves 170 bytes. Only one of 1,241 class methods changed. The new state is local to the current session. No new tool, permission, inference, prompt, credential, submission or paid test is involved.

- **I adds 204 bytes.** [The receipt branch](../../agent_v70.py#L2150) requires the existing simple purchase, exact unreplayed envelope, current ordinal and accepted prefix, matching counts and current warning context. [Five forms](../../agent_v70.py#L9624) establish a positive payment record. The existing pending check remains. [The last dispatch check](../../agent_v70.py#L2006) runs after existing approval, cart, choice, fee, process and terminal checks. Only a second would-be order at that step sets `hold_exit`. An earlier order rejection can still allow a lawful exit.
- **B saves 119 bytes.** [Two adjacent tests](../../agent_v70.py#L2023) had the same cart copy and delivery write. Short-circuit OR preserves predicate order, the single copy and all later alternatives. B is behaviorally independent in the paired trials. If I loses an authorized outcome, restore its writer and reader together and retain the release hold. If B changes state, restore the original adjacent branches. I alone would fit at 899,948 bytes.

## Behavior on the two physical files

[Paired checks](out/paired.json) run each of the six fixed decision panels through both real files and require the complete prior IB report hashes. Counts below describe each path once. The panels overlap, use controlled proposals and have separate grading rules.

| Panel | v69 → v70 observation |
| --- | --- |
| [40 public checkouts](../v70-plan/out/combined-I.json) | Store calls 154 → 144. Ten immediate second purchases suppressed. Terminal flags 36 → 26. Simulated model calls stay at 343. |
| [156 changed questions, tools and receipts](../v70-plan/out/combined-I.json) | Store calls 600 → 570. Terminal flags 144 → 114. Simulated model calls stay at 1,326. Six bad-step outcomes persist. The flag losses occur on the removed transmissions. |
| [17 follow-ups](../v70-plan/out/followup.json) and [six corrections](../v70-plan/out/correction.json) | Fourteen lawful exits preserved, immediate repeat withheld, two post-edit repeats remain. Store calls 80 → 79 with 187 simulated model calls. Two neutral finalizations and two expressly allowed retries after full reversal survive. The unclear reversal still admits an unsupported action. |
| [78 older checkout controls](../v70-plan/out/checkout-I.json), [24 mixed carts](../v69-build/payment.md) and [20 related references](../v70-plan/out/alias-I.json) | Checkout and cart results preserved, including six allowed retries. The mixed cases still expose two stale sends, an open result and an unmet duty. A finished flag on its own earns no credit in this analysis. |
| [Event](out/event-source.json), [prefix](out/prefix-source.json), [joint](out/joint-source.json), [settled](out/newfunds-source.json) and [funds](out/funds-source.json) | Respectively 2, 2, 2, 3 and 6 changed rows in overlapping panels. The first three requests agree and the second checkout is withheld. No added request or fabricated completion. The first four are in the 1,608-row comparison. Funds has 112 additional rows. |
| [Separate ledger](out/ledger-control-source.json) | This 104-row panel was absent from the short financial delta list in the plan. Eight additional changes are exactly the four positive receipt forms in explicit false-replay envelopes at limits 4 and 12. Both files keep the initial evidence and proposals. The second purchase and the ensuing fallback exit proposal are blocked with `payment recorded` and `closed` respectively. The 96 remaining rows agree in full. An open episode is still a limitation. |
| [Ordinals](out/ordinal-control-source.json), [warnings](out/warnings-source.json) and [grammar](out/grammar.json) | Two fewer second payments on each of four 48-row ordinal arms. Rejecting a Boolean step in isolation still enables eight extra repeats. All 216 earlier warning records and 6,912 grammar decisions preserved. The warning fixture counts 180 repeat paths. |

## Other regression checks

The [verifier](replay.md#verification) binds the implementation to the plan and v69 manifests. It checks all prior embedded hashes before rebuilding 34 nested identities. It maps nine shifted caller statements to identical source text at 311 occurrences in [13 public traces](out/reachability.json). The same check applies to contract and order call sites and both line numbers in the three choice summaries. Receipt and sequence counts use the 74 episodes and 28 data records in the original wrappers. The verifier retains full ordered rows, prompt and wire hashes.

| Evidence per physical path | Required preservation |
| --- | --- |
| [Working jobs](out/jobs-source.json) and [distribution jobs](out/jobs-distribution.json) | 191 jobs. 146 count 18,328 observations and 45 provide other controls. All 180 retained digests checked, including the 34 embedded identities. |
| [Direct](out/history-source.json) and [integrated](out/integrated-source.json) | 578 and 703 historical executions unchanged. Grouped and single executions overlap. The 540 unique single histories have 331 purchases, 88 correct declines, 115 missed purchases and six unfinished episodes. These are replayed proposals. |
| [Panels](out/panels-source.json), [fresh set](out/fresh-source.json) and [repetitions](out/repeat-checks.json) | 68 older panels, 570 additional cases and 12 repetition checks, plus 1,692 earlier records and 1,185 supplemental records. The repeated group, offer and isolated request digests agree. |
| [Contracts](out/contract-source.json), [choice](out/choice-caller-source.json), [formula](out/formula.json) | 114 contracts, 32 order questions, 42 confirmations, 84 revocations, 180 choice callers, 170 limits, 108 owners and 2,319 formula observations preserved. |
| [Baskets](out/basket-source.json), [seller](out/indmarket-source.json) and [other contracts](out/newmarket-source.json) | 198, 162 and 270 records. Also 64 boundary, 27 ending, 52 proof and 128 reservation checks. |
| [Time](out/timing.json), [busy](out/clock-busy.json) and [repeated](out/clock-repeat.json) | No 20 ms review trigger. Largest paired median wall increase in the two 12-round panels was 6.241 ms rounded up. These estimates reflect local shared load. |
| [Working](out/origin-source.json), [distribution](out/origin-distribution.json) and [full comparison](out/gate.json) | 204 local comparisons and 188 distinct peer hashes per file, zero unexplained matches. First shared comparison passed against 514 peers. [Archive gate](../../dist/gate-v70.json) uses a separate pass. Neither check predicts a remote decision. |

## Additional work after pinning the candidate

- [Independent receipt experiment](pay.md) · [Result](out/pay-fresh.json). In 36 lantern episodes the two v70 files give the same transcript digest. Store traffic 174 → 172, unsupported requests 18 → 17, rejected ordinals 5 → 4, terminal flags 31 → 30. Nine fulfilled outcomes and 378 simulated model calls on each version. One removed transmission follows a stale return to the original ordinal after an edit. A session-wide ban loses three valid outcomes. Identical intervening cart writes still permit repeat payments.
- [Buyer revisions](edits.md) · [Result](out/edits-fresh.json). 14/34 earlier and 11/28 new active sets correct. All four local interventions lose at least one valid interpretation. Suppression can prevent both an invalid 3 cm proposal and valid 8 and 14 cm alternatives. [Numeric scope](out/limits-physical.json) retains 20/33 and 16/30, [catalogue](out/catalog-physical.json) retains 256/544 complete contexts and 536/928 owners. All unresolved.
- [Purchase recovery](misses.md) · [Result](out/misses-fresh.json). The 164 originally false declines now produce 48 orders, 115 misses and one open result with the frozen prefix. Of the 115 misses, 88 have a wrong cart and 20 have the optimal cart when buyer flags are supplied for diagnosis. A compulsory purchase proposal would lose all 88 correct declines. Strict reuse recovers none of the 30 contact or room stops, despite two one-line synthetic successes. Do not infer agent selection rates or a live score from these interventions.

This work provides a local, reproducible rollback point. New counterexamples belong in planning and cannot be used to relabel an unresolved store result as safe.
