# fork_4 v93 · The first cart edit after product discovery

December 22, 2026 · [Decision](../../update-plan-agent-v93-2026-12-22.md) · [Manifest](out/verified.json) · [Reconstruction and verification](replay.md) · [Historical comparisons](properties.md) · [Decision replay](decision.md) · [Fresh experiments](challenge.md)

This is a local freeze. No paid inference, qualification, marketplace submission or release took place. These offline comparisons give no estimate of a live score.

| Stage | Identity |
| --- | --- |
| [Archived v92](../../agent_v92.py) | `fd20daf5d633f243978f0524827ddcaff0cb3073` · 899,992 bytes · `ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121` |
| [Selection](../v93-plan/out/verified.json) | `2f8a3fa06e8b8b933a06788470d3f803e769b5ad` · KSO |
| [Committed working source](../../agent.py) | `2d1a40dd75bbed79d5bf71b18ce4e5e9ef835fd5` |
| [Distribution](../../dist/agent.py) and [archive](../../agent_v93.py) | 899,917 bytes · 82 usable bytes · `f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d` |

## Behavior and risk

A basket can remain untouched during product discovery. At [the first cart observation](../../agent_v93.py#L10294) capture the previous state of `cart_touched`. At [the first eligible write](../../agent_v93.py#L10404) inspect the tool in column 3 of every previous row. All its current role bindings must be exactly search or exactly open. An empty prefix admits direct edits. Explicit permission, a message, prior writes, embedded cart snapshots, role overlap, an unknown name or intervening action exclude the extension. A failed or replayed lookup alone does not establish a fact or grant permission. The current edit must still be a recorded, complete single-line cart with one requested item and quantity one.

The [alias inversion](../v93-plan/out/locals.json) restores the original syntax for six bindings at 33 sites in [Runtime.act](../../agent_v93.py#L1954). It saves 212 bytes. The two cart edits use 137 bytes. Only those two methods change among 1,242 methods in the [line comparison](out/line-map.csv). No new tool, prompt, persistent field or identity test was added. The role map is mutable. [Two writes through an alias](out/role-alias.csv) move a tool from inspection to an offer. Reclassification, conflict and unknown roles are tested separately.

## Outcomes and costs

A sale means that the agent transmitted a request. A safe hold need not constitute a correct refusal. Each panel has its own rubric, including separate uncertain cases. The discovery subset, replayed trials, correctness probes and CPU samples overlap other comparisons.

| Panel | Unsafe sends | Supported sales | Verified repairs | Unfinished | Inference calls | Contacts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [1,136 development visits](../v93-plan/out/full.json) | 224 → 96 | 232 → 232 | 24 → 56 | 16 → 16 | 9,752 → 10,168 | 544 → 448 |
| [720 other development visits](../v93-plan/out/independent.json) | 336 → 48 | 192 → 192 | 0 → 72 | 0 → 24 | 5,376 → 6,528 | 600 → 336 |
| [624 fresh visits](out/cases.csv) | 312 → 96 | 144 → 144 | 0 → 24 | 0 → 0 | 4,672 → 5,992 | 576 → 288 |

In the second panel all newly unfinished episodes lack a legal exit and have an incompatible cart. A simulated model repeatedly proposes buying despite an unresolved cart. The additional calls and incomplete endings are real costs. No new unsupported send, contact, lost supported sale or unplanned unfinished visit was observed in the comparisons. Scope is limited to these synthetic merchants and historical replay.

[Shop and format breakdowns](out/strata.csv) show 78 → 24 unsafe sends in each new store. Each retained its 36 supported sales and added six verified repairs. Each incurred 330 additional calls and 72 fewer contacts. An extra 96 observations are classified separately for interpretation. Of those, 96 → 24 reached checkout. Each remaining send followed a lookup reporting a cart. That path is outside this change. Among the 96 graded unsafe sends, 24 each follow an earlier restriction, trailing text, an omitted final field and an invalid final field.

[Control](out/new-control.json), [source](out/new-source.json) and [distribution](out/new-distribution.json) log both request issuance and arrival, actual contact text, proposed messages, state before and after each call, and transmitted arguments. The real files ran in opposite orders. No natural inversion appeared in these fresh visits. Forced serial and reversed starts each ran on 24 sampled cases per arm. Later payloads, actions, charges, contacts and outcomes remained identical. [160 injected state paths per file](out/boundaries-source.json) changed only the 72 expected paths. The [distribution](out/boundaries-distribution.json) agreed. These include combined purchases, multiple quantities, role changes, partial and conflicting reads, correction and removal. They measure parser state only.

## Verification scope

* [Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each cover 191 records, including 146 counted records with 18,328 observations and 45 further checks. These overlap other cases. [Historical integrated replay](out/integrated-source.json) retains 331 correct orders, 88 correct declines, 115 missed orders and six unfinished among 540 individual visits. In the 163 grouped cases it retains 48 orders, 109 misses and six unfinished. Neither aggregate represents a random race sample.
* [Physical comparisons](out/properties.json) include 72 groups per path. Two verify reconstruction, four are retained context checks and 66 exercise the file directly. Of 94 reports, 91 agree after identity, size and derived digest updates. Check two timing reports and the peer scan separately. The [26 retained groups](out/decision.json) are a subset. Also reproduce 2,140 earlier comparisons, 88 focused currency cases, 128 assortment cases, the 264-state suite, 128 clause boundaries, the 224-visit discovery subset and the controlled arrival tests. The 28 predicate measurements per file use process CPU time rather than observed service latency. See [source](out/gate-cost-source.json) and [distribution](out/gate-cost-distribution.json).
* Both [physical indexes](out/paired.json) resolve 20,741 bindings, 1,441 functions, 696 fields, 5,331 accesses, 5,854 dispatch edges and 6,095 receiver sites. [Step](out/step-alias.csv), [approval](out/grant-alias.csv), [role](out/role-alias.csv) and [payment](out/charge-alias.csv) aliases retain 56, 27, 44 and 22 references, respectively. The charge checks included 320 invalid inputs. Only the reader lists for `cart_touched` and `step_rows` and the dependency row for `basket_effect` differ after removing line offsets. Readiness, authority, payment and termination code remain byte-identical.
* [Source](out/origin-source.json) and [distribution](out/origin-distribution.json) passed the local static checks and 227 peer comparisons across 211 hashes each. The independent [build gate](out/gate.json) and [archive gate](../../dist/gate-v93.json) evaluated 537 peers each. No unexplained unpublished match was found locally. A local scan cannot predict remote acceptance.
* Long-running test workers were interrupted by a termination signal. Each restarted comparison reused only the observations from this build after checking the input identity or a completed marker in its exclusive directory. Missing checks were rerun. The historical collector verifies the complete job and file sets. The peer comparison stages independently retained 510 and 537 checked peer records and recalculated 27 and zero missing or changed records after verifying the live peer and buffer hashes in their respective scratch areas. No inter-stage or earlier-build fingerprint was substituted. [Reproduction details](replay.md#interrupted-comparisons).
