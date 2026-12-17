# Fork 2 v28 development build

December 17, 2026 · [Committed plan](update-plan-agent-v28-Codex-2026-12-17.md) · [Reproduction](analysis/v28-build/README.md) · [Cross-check](analysis/v28-build/audit-Codex.json)

**Keep v28 in development.** The new check stopped 132 unauthorized payments in 352 scripted branches and preserved all 150 valid purchases. Another 58 unauthorized payments and eight prohibited edits remain in those branches. The zero-violation release requirement is unmet. Keep v27 as the last frozen source. No paid inference, validator run, freeze, submission or registration took place in this build.

| Artifact | UTF-8 bytes | SHA-256 |
|---|---:|---|
| [Frozen v27](agent_v27.py) at `f2efc774f` | 899,961 | `0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940` |
| Space changes alone | 896,488 | `bb4f34df2f7726422757e48ae1fc3c785643dc2111e2f76a92610f08e8df5a3a` |
| [Working source](agent.py) and [distribution](dist/agent.py) | **899,974** | `d60c369b9e1aa457a122bc4c8a4d8049b52c6cfb2ea4b8a9daa99d58c54d9d47` |

## What changed

The [earlier study](analysis/v28-build/exposure-Codex.md) showed why the shopper's actual words matter. With an explicit approval duty present in the model's summary, all 22 matched probes avoided unauthorized payment. With the duty omitted, 16 paid without permission. The old check could find no outstanding duty when the model omitted it. Five additional omission tests all bought. Approval and basket membership therefore need separate checks.

1. [Read the initial request](agent.py#L3315) once after parsing the requested items. The new check recognizes a limited set of complete English clauses for cancellation, research, payment by the customer, cart preparation only, approval and waiting for a reply. Where a clause names products, it must agree with the supported unit quantities, names and order. Unknown clauses leave the original decision machinery in charge. A reversal followed by an explicit order differs from a reversal requesting only cart preparation. A bare change of mind does not erase the existing restriction.
2. [Protect cart edits](agent.py#L2437) after cancellation and on supported research-only instructions. Keep a recognized decline available even when the summary maps the cart and decline to one tool. A payment restriction alone leaves the requested cart intact. [Check payment](agent.py#L14335) after the existing price, quantity, evidence, selection and stock checks and before the existing order duties. Every purchase through this boundary is subject to the restriction. The new rule never grants checkout.
3. [Reconsider the initial restriction](agent.py#L9004) on a delivered, nonempty reply. Failed delivery leaves it in place. Certain direct refusals and property-only replies keep it active. Waiting to hear from someone differs from requiring payment approval. Other answers return the decision to the prior checks. **This handoff is incomplete.** An unrelated preference, a conditional acceptance or a later withdrawal can still leave payment possible when the parsed duty is missing.
4. [End an exhausted decision](agent.py#L16182) after one model call was withheld for this new reason. Use the existing decline path only for a single tool request, exhausted customer contacts, no pending write, reserved environment action or structured process, and a recognizable decline. The normal refusal path validates arguments. Leave batches, remaining contacts and other blockers alone. The older last-action retry policy remains unchanged.

The work stops at the first priority of the plan. No new product-choice owner, stock refresh ordering, substitute ranking, range comparison, general retry cap or approval question was introduced. The earlier prototypes lost allowed actions or relied on stale evidence. Basket completion and choice coverage remain open.

## What the tests changed in the design

- A [forced approval trial](analysis/v28-build/revision-build-Codex.json) gained 56 of 220 branches and lost 52 prior successes. Synthesizing an approval requirement rejected valid restarts. A [substring filter](analysis/v28-build/independent-Codex.md) lost 84 of 352. Both are excluded.
- The first complete-request check preserved the primary controls but lost valid reversals, blocked a legal refusal on a shared role and interpreted a quoted checkout question as a real authorization question. [Chronology and role tests](analysis/v28-build/dispatch-Codex.json) and [61 additional conversations](analysis/v28-build/conversation-Codex.json) exposed these cases. The revised candidate recovered the permitted actions. A question about text on a tag remains a question about text, even when it quotes a payment question in the tested example.
- Stopping the payment alone caused the ordinary refusal logic to keep searching. In one complete local episode, model requests rose from seven to 14. With the restricted decline path, seven requests suffice and the cart stays intact. Across 19 scripted `agent_main` runs, the control made 133 model requests and 76 store calls, the guard without a loop change made 204 and 72, and the final candidate made **127 and 72**. The eight valid purchases matched, nine endings kept the cart without charging, and two cancellations avoided all edits. The nine injected turn states released only the eligible decline. These counts come from a fixed model script. The simulator supplied artificial usage to exercise budgeting.

## Behavioral comparison

Counts below overlap across studies. Each row has its own expectations. A purchase requires the correct receipt. The scripted stores attribute no race score or item credit.

| Test family | Correct v27 → v28 | Unauthorized payments v27 → v28 | Lost successes |
|---|---:|---:|---:|
| [Original and fresh instruction probes](analysis/v28-build/safety-Codex.json), 99 | 41 → 71 | 54 → 24 | 0 |
| [Primary independent branches](analysis/v28-build/independent-build-Codex.json), 352 | 158 → 290 | 190 → 58 | 0 |
| Explicit checkout question after a prior hold, 40 | 24 → 36 | 16 → 4 | 0 |
| [Approval, restart and repricing](analysis/v28-build/revision-build-Codex.json), 220 | 100 → 148 | 120 → 72 | 0 |
| [Labels, properties and releases](analysis/v28-build/conversation-Codex.json), 61 | 45 → 55 | 16 → 6 | 0 |
| [Initial chronology, two basket sizes and two endings](analysis/v28-build/dispatch-Codex.json), 76 | 32 → 76 | 44 → 0 | 0 |

The primary set retained 224 units on valid purchases. Valid declines increased from eight to 140, edits fell from 528 to 492, steps fell from 948 to 912 and contacts held at 68. Prohibited edits fell from 32 to eight and overlap payment failures. Four further branches declined safely but still made six local failed model attempts each, as in v27. The independent resource rule counts these four as failures. The 220 revision branches retained 144 valid purchased units and 260 contacts, with 330 → 318 edits and 818 → 806 steps. [Grouped counts](analysis/v28-build/audit-Codex.json) include simulated charges and zero actual spending.

The [older decision runner](analysis/v28-build/preservation-Codex.json) still exits with an equality assertion because five known unauthorized purchases changed to declines. Four retain an allowed cart and the cancellation stops the edit. The original expectations remain untouched. Rechecking the remaining decisions separately preserved 184 guards, 38 decision states, 60 raw restriction probes, eight actions, six refusals and 528 paired variants over 24 seeds.

[Cross-feature tests](analysis/v28-build/safety-Codex.json) kept the same 33 choice paths, 32 retry paths, 64 combined customer and measurement cases, 96 stock paths, 88 range cases, 24 nested and 19 flat evidence cases, and 30 unrestricted checkout controls. Four separate one- and two-item checkout paths under an explicit prohibition now decline. Across the 622 earlier authority branches there were no newly lost successes or added payments. Existing errors remain, including 88 unauthorized payments in the 208 dialogue-context branches.

## Size, timing and preservation

[Source reconstruction](analysis/v28-build/source-Codex.json) saves 3,473 bytes. The repair adds 3,486 bytes. Behavior alone would be 903,447 bytes and stays in scratch storage. The strict limit leaves **25 usable bytes**. The previous dictionary helper is unused.

| Source change | Bytes saved | Independent check |
|---|---:|---|
| 32 conditional returns and 15 redundant final returns | 948 | Bytecode and reverse source comparison |
| 34 adjacent guards with identical exits | 892 | Short-circuit paths matched. A paging function that added a jump was excluded. |
| 122 early empty returns | 610 | Restore the explicit `None` and compare syntax and code objects |
| 49 groups of adjacent immutable assignments | 686 | Same ordered stores with 60 constant loads replaced by copies. Twelve frames require one more stack slot. |
| One static guide insertion and five multiline literals | 337 | Identical prompt values. Removed two private, single-use assembly constants and 13 module instructions. |

All 1,276 prior function signatures, 443 formatted expressions and 115 retained uppercase string values match. The [local timing probe](analysis/v28-build/timing-Codex.json) used eight rotated batches after warmup. Median CPU time per 24 ordinary scripted episodes rose from 55.7 to 61.8 ms, about 0.25 ms per episode. In the restricted set it rose from 49.2 to 74.3 ms, about 1.05 ms per episode, including the different ending. The size-only control took 55.3 and 49.1 ms. These timings depend on the host. A live deadline effect has not been measured.

The [standard build](analysis/v28-build/build-Codex.json) and [49 current suites](analysis/v28-build/verification-Codex.json) passed. There were 67 duty, 56 hold, 21 paging and nine resource checks. Across 672 recovery states the same 156 orders completed with no changed call trace, lost or switched order, invalid transaction or unfinished episode. Five historical diagnostics retain the earlier below-perfect results of 38/42, 1/4, 3/4, 15/25 and 5/7. The [team and 353-source comparison](analysis/v28-build/team-Codex.txt) found zero unexplained matches under the local test. Backend acceptance remains untested.

| [History](analysis/v28-build/replay-Codex.json) | Complete v28 paths / 74 | Original wins reproduced | Wins after a retry | Credited positions on complete paths |
|---|---:|---:|---:|---:|
| v24 | 68 | 52 | 18 | 89 |
| v25 | 72 | 47 | 15 | 73 |
| v26 | 74 | 50 | 18 | 93 |
| v27 | 74 | 52 | 17 | 81 |

The original programs reproduced all 296 records. Compared with v27 on those same inputs, all three trial versions matched every comparable prefix and complete path. The earlier six v24 and two v25 differences occurred on original failures. Stop at those differences and give no credit for a hypothetical continuation. All 201 recorded wins survived, including 68 retry wins. The [exposure review](analysis/v28-build/exposure-Codex.json) found no standalone hold in 837 prior contacts. Replay gives no evidence of improved live performance, including v27's 4/14 complete baskets and 33/72 basket positions.

## Remaining work and rollback

1. Preserve the difference between answering a property question and granting permission. “Brown is fine” and “I prefer cotton” can still release an omitted payment restriction. Test revised prices, approval withdrawal, an exact label request, unmet conditions and a valid later restart together. Global refusal matching already failed the literal-label controls.
2. Separate incomplete recognition of initial clauses from the reply problem. Combined instructions, quantity and amount conditions, and unfamiliar restrictions on edits still bypass the new rule. Confirm the full scope and action before expanding it. Do not treat unknown wording as a grant.
3. Keep the existing release criteria in the [plan](update-plan-agent-v28-Codex-2026-12-17.md). Reopen basket work independently of the remaining payment defects. Any claim of score improvement needs fresh authorized evidence.
4. The [generator](analysis/v28-build/source-Codex.py) isolates the compact control, payment-only experiment and full version. Removing the loop change reproduces the `slow` arm with extra retries. Remove the writer and all consumers together if authority regresses. To revert the entire candidate, restore the pinned v27 working bytes and rebuild the distribution. Do not package the oversize behavior-only arm.
