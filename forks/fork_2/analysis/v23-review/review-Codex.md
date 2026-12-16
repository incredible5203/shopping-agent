# Fork 2 v23 code and behavior review

December 16, 2026 · [Repair plan](../../update-plan-agent-v23-followup-Codex-2026-12-16.md) · [Reproduction](README.md) · [Original build](../../build-log-agent-v23-Codex.md)

**Decision.** Keep v22 as the update candidate and v23 as the development build. Start the next change with the nine removals, then introduce the reviewed shared logic in small steps. Block promotion on incorrect purchases. Defer a general change in question ranking. No trial source was installed, frozen or submitted.

## How much space is available?

The [working file](../../agent.py) and [distribution](../../dist/agent.py) match SHA-256 `3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9`. The [v22 control](../../agent_v22.py) has 881,727 bytes and SHA-256 `d5d5f377e488e7ac6f6e35faee6253cbdd857dd743772a43fe99af989ba560f9`. The artifact must be smaller than 900,000 bytes. Capacity below counts only additional UTF-8 bytes that would still pass.

| Scratch trial | Bytes | Saved from v23 | Capacity |
|---|---:|---:|---:|
| Unchanged v23 | 899,995 | 0 | 4 |
| D · remove nine unused definitions or writes | 895,984 | 4,011 | 4,015 |
| R · share repeated expressions and blocks | 897,082 | 2,913 | 2,917 |
| DR · both, without a separate pass over annotations | **893,071** | **6,924** | **6,928** |
| L · omit 424 annotations on assignments inside functions | 892,802 | 7,193 | 7,197 |
| DRL · DR plus the 416 remaining annotations of this kind | 885,990 | 14,005 | 14,009 |

[Sizes, transformation counts and digests](sizes-Codex.json) are actual measurements on compiled scratch files. The extra room beyond DR is 7,081 bytes. Summing D, R and L would double count annotations already removed. L includes definitions of instance fields inside functions. Losing that information weakens maintenance and type checking. Treat DRL as an upper estimate for this particular option. Keep the annotated form by default. Function signatures, return types, module annotations, instructions sent to the model and constants that set operating limits stay intact.

### What can be removed

The [source inventory](inventory-Codex.json) found 1,243 function definitions including nested functions and zero identical whole bodies under Python syntax tree comparison. There are 72 repeated groups of two to ten consecutive statements spanning at least 85 bytes. Groups overlap. Counting the text of each hit as available space would inflate the result. The five largest class spans are `Ending` (64,252), `Follow` (63,523), `Request` (63,233), `Interview` (55,653) and `Loom` (53,217). Size alone is a poor deletion criterion.

A conservative name graph starting at `agent_main`, constructors, `_state` and module uses reaches 1,207 of 1,211 top-level functions and direct methods. It follows same-name methods and literal method names. It cannot resolve every call through reflection or external adapters. A separate scan found no statement immediately following an unconditional exit in the same suite.

| Removal in D, with v23 line numbers | Reason | Bytes |
|---|---|---:|
| [Interview.groups_for and ask_group](../../agent.py#L8428) | No incoming live call. The active interview and shelf-choice methods use other paths. | 565 + 3,205 |
| [Request.line_money_unit](../../agent.py#L2818) | No live reference. Keep the active amount parsers and conversions. | 100 |
| [MIX_LABELS, QUESTION_FIRST, PROBE_LABELS](../../agent.py#L64) | Only the removed `ask_group` reads the first. The other two have no readers. | 51 |
| [_Limits.wide_msgs](../../agent.py#L1619), [_Limits.follow_keep](../../agent.py#L1745), [_EnvLane.deadline](../../agent.py#L1955) | Single assignments without observed consumers. Keep the actual clock and reserve logic. | 90 |

Keep the fourth unlinked method, [Ending.over_stated_limit](../../agent.py#L14265), as an optional compatibility measure. The [historical adapter](../v22-plan/limit_history.py) currently targets v21. The 112 bytes preserve the interface if that diagnostic is reused on v23. Keep `__all__`, the incremented `list_asks` counter and the five unused parameters in `_filled`, `count_probe`, `sweep_values`, `faulty_cart` and `planned_fits`. Removing a formal argument can change positional or keyword calls and eliminate evaluation of an argument. An unread variable alone does not establish a safe change.

### Which repetition can be shared

[The extraction trial](size_trials.py) includes the cost of the new helpers. Each count is a replacement site in the pinned source. All 97 sites belong to 12 groups.

| Shared behavior | Sites | Net bytes saved | Keep separate |
|---|---:|---:|---|
| Per-item scope and numeric budget | 18 + 9 | 236 + 420 | Reject boolean budgets where the original did. Preserve total versus unit cost and rounding. |
| Positive line IDs, snapshot freshness, positive quantity map | 10 + 6 + 4 | 292 + 161 + 132 | Preserve list order and the exact read sequence. No cart cache across writes. |
| Cart revision and order arguments | 9 + 4 | 70 + 87 | Preserve the version and fault list. Each caller decides whether to retry. |
| Tool properties and cart argument shaping | 17 + 6 | 440 + 164 | Preserve missing-schema defaults and a fresh fault list for each action. |
| Shared procedure report string | 6 | 203 | Preserve all prompt bytes and who receives the report. |
| Page recording and summary construction | 5 + 3 | 312 + 396 | Observe, display and cache in the existing order. Keep each final prompt and stopping rule. |

**Rejected experiment.** An initial 7,002-byte reduction routed [Loom.proven_basket](../../agent.py#L14730) through new instance helpers. [The independent basket adapter](../../checks/v22_basket.py) calls that method unbound on a smaller object. The first run failed before its assertions. Restoring the method cost 78 bytes. The revised extractor checks its syntax tree against the original. This also illustrates why running only full-agent examples would miss compatibility problems.

### Evidence for equivalence

- [Paired outputs](parity-Codex.json) match the unchanged v23 return codes and normalized text for all five trials across 27 suites. The comparison fixes the holdout seed and removes paths, source identity and variable basket timing. It retains basket peak allocations. This includes 408 and 300 dispatch checks, the v23 holdout, positive orders, negative controls and existing failures. For example, `v21_cases` still returns 1 at 38/42, and `process_steps` still prints 6/8.
- An independent coverage check found the page helpers missing from the observed in-process paths. [Twenty-one direct probes](pages-Codex.jsonl) now compare ordering, cache contents, counters, text, iterators, repeated and missing results, and five schema variants. All five trials match v23. The probes use scripted I/O.
- [Resource and replay comparison](comparison-Codex.json) covers DR and DRL. Each matched 8 wording and 8 prior controls. On all nine timelines, decisions, prompt roles and byte counts, model and store call counts, messages and review counts matched. These resource rows do not contain the full model prompts. The unchanged order retained four store calls, two scripted model calls and 8,557 prompt bytes. The largest additional traced allocation over v23 was 256 bytes for DR and 209 for DRL. Median differences across case medians were −132 and −16 microseconds. Separate runs share host load. These measurements do not establish a speed gain.
- Both trials reproduced all 176 episode rows and four summaries of [the v23 replay](../v23-build/replay-Codex.jsonl). This includes unresolved requests. On the original clock, the recent cohort has 18 exact replays, 20 changed requests and 8 source mismatches. The earlier cohort has 11, 109 and 10 respectively. The recent set recovered 12/18 prior complete orders and 1/2 correct declines. The earlier set recovered 0/39 and 2/4. The cohorts overlap. Do not combine their outcome rates or supply a recorded reply to a changed request.
- [DR](DR-team-Codex.txt) and [DRL](DRL-team-Codex.txt) had zero excess matching code or prose across 42 team comparisons after accounting for 352 public sources. Static identity, security and explanatory-text checks returned no findings. The full builder and release checks still apply to an implemented candidate. Helper calls can affect latency, stack traces and external adapters. The local annotation comparison excludes line and column metadata and covers CPython 3.12.15.

## What still goes wrong?

The [48 scripted cases](impact-v23-Codex.jsonl) select difficult situations and define the expected store response. They are diagnostic examples. Their proportions cannot estimate field failure rates. [v22](impact-v22-Codex.jsonl) matched 17 cases. v23 retained those 17 and added seven. It matched all 13 valid purchase controls and only 11 of 35 cases that require stopping. All 24 failures reached checkout.

| Area | v22 correct | v23 correct | Observed failure |
|---|---:|---:|---|
| Cart mutation | 8/22 | 12/22 | Two tool layouts each accept five inconclusive or rejected writes. Only the first item is bought for 100 instead of completing the 170 basket. |
| Customer permission | 5/13 | 6/13 | Seven withdrawals, holds, unsupported conditions or vetoes permit checkout. |
| Stated amount | 2/6 | 3/6 | Three messages quote 525 cents for a 175-cent cart and still grant permission. |
| Item assignment | 2/7 | 3/7 | Four invalid three-unit baskets are bought for 300. |

**Cart writes.** [The raw refusal check](../../agent.py#L291) detects both deep negatives in the fixture. The [normalized result](../../agent.py#L2478) loses their transaction context before the decision. Separately, [note_cart](../../agent.py#L11897) can write the proposed quantity before testing uncertainty. Its limited status scan misses `result_status=partial`, `operation_status=unknown` and `status=pending`. Even a direct partial write that stops checkout leaves an optimistic local row. A proposal echo cannot prove acceptance. The [independent receipt checker](../v23-build/receipts.py) matched [14/16](judge-Codex.jsonl) and accepted pending data on both the canonical and displayed sides. Judge and agent need separate fixes.

**Permission and price.** [note_reply](../../agent.py#L8925) can accept a leading yes after [reply_holds](../../agent.py#L11540) misses a subsequent withdrawal, a deferral or an unfamiliar condition. “Yes. Actually no.”, “Yes, wait a moment.” and “Yes, only when the scarf is white.” on an indigo scarf all buy. “I refuse.” and “Cancel please.” also buy under the veto-only rule. [total_agrees](../../agent.py#L11188) succeeds when no recognized amount is found. “The total is now”, “You will pay” and “The total including shipping is” fall through. [Six-route probes](early-v23-Codex.jsonl) confirm the defect across separate and shared tools with one or two steps left. Clean yes and no each passed 24/24. Withdrawal and quoting 2,100 for 1,500 each caused 24/24 purchases on the tested route before fallback. [v22 shows the same pattern](early-v22-Codex.jsonl). These 96 variations repeat mechanisms from the table.

**Assignment.** [line_items](../../agent.py#L14299) returns only unique assignments. Lines with no possible owner or several unresolved candidates can both disappear from its output. [line_faults](../../agent.py#L12422) and [review_facts](../../agent.py#L12531) leave gaps when ownership is inconclusive. Two blue plus one white can be filled with three blue or three green. A known one-unit stock limit can also disappear when two units lack a unique owner. Interchangeable valid items must remain buyable. A blanket unique-owner requirement would reject the positive control.

## Choice and procedure review

[Recorded and synthetic runs](choice-Codex.jsonl) isolate the cola case behind the fall in qualifying disclosures from 23.38/32 to 22/32. The [rank tuple](../../agent.py#L8179) prefers a property absent from the first SKU. A storage field known for 1/3 products with one value beats a pack field known for 3/3 with three values. Four recorded plans ran with the same 40 seeds each.

| Ranking | Shopper disclosed field | Exact pack requirement captured by this adapter | Messages | Lost / gained v23 purchases on 13 scripted variants |
|---|---:|---:|---:|---:|
| v22 | 135/160 | 0/160 | 480 | — |
| v23 | 80/160 | 0/160 | 400 | — |
| Prefer coverage | 160/160 | 160/160 | 480 | 10 / 1 |
| Normalize words first | 160/160 | 160/160 | 480 | 6 / 1 |
| Restrict the replacement | 160/160 | 160/160 | 480 | 1 / 1 |

A shopper disclosure, an entry in `item.told` and a completed order measure different events. The first recorded plan used 40 messages on v23 and 120 with each intervention. Raw coverage also failed a separate archived shelf test by treating “can” and “cans” as a useful distinction. Even the restricted rule lost the only sparse “single” clue in one case. A different shopper asking for “bottle” gained an order. These fixed replies test sensitivity to the question. None of the three changes is ready.

The [25 independent reply checks](envelopes-Codex.jsonl) matched 11 expectations. The 14 mismatches comprise seven purchases that should have stopped, four valid purchases declined, two purchases of the wrong product, and one safe decline that skipped a required replacement question. DR and DRL reproduced every row after excluding the source header. The cases include the correction and meaning examples from the ranking diagnostic. Count them only once.

- Short replies expose a delivery-format mismatch. Plain “Blue.” and “Brown.” buy, while the same one-word values inside a reply object decline. [spoken](../../agent.py#L9108) skips one-word strings during traversal and falls back to serialized data. “No.” declines under both formats.
- [Choice reuse](../../agent.py#L8188) selects the first matching prior answer. A later “Brown please.” or “No, not blue.” still results in blue in both tested histories. “Cancel my order.” does stop. “Blue is terrible.”, “Blue isn’t right.”, “Blue is a color I dislike.” and “Maybe blue, please.” all lead to a blue purchase. Mentioning a value is weak evidence of selection.
- Group approval stores `(0, '')`. [choice_conflict](../../agent.py#L8232) cannot check the displayed IDs. After a plain yes to `p-c101` and `p-h101`, the first item sells out. v23 buys `p-c102` and `p-h101` without showing the replacement, with a message and a scripted refusal still available.
- [Historical checks](../v23-build/history-Codex.txt) still include an absent brand and an unresolved ordinal. Preserve the refusal to invent missing product evidence. Separate exact ordinal resolution from a new search for a brand. Keep the older 220/221 refresh discrepancy, the four conflicting v21 expectations, the known brown-item expectation and incomplete shared-suite evidence visible in the [build log](../../build-log-agent-v23-Codex.md#remaining-limits). The size comparisons do not settle these issues.

The [follow-up plan](../../update-plan-agent-v23-followup-Codex-2026-12-16.md) specifies how to isolate each repair, reject overbroad alternatives and test effects on unaffected orders.
