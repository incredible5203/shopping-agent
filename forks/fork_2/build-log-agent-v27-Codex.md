# Fork 2 v27 development build

December 17, 2026 · [Initial plan](update-plan-agent-v27-Codex-2026-12-17.md) · [Follow-up at a25f6be85](update-plan-agent-v27-followup-Codex-2026-12-17.md) · [Checks and reproduction](analysis/v27-build/README.md)

**Decision.** Keep this as an unfrozen development build. Independent tests found that the planned guard could reject a better tolerance or a valid maximum. The working version requires explicit evidence that the shopper needs the full span. It retained every recorded success and corrected 14 of 51 independent local outcomes without losing a success. The earlier customer authority defects still block release. No new paid evaluation, submission or live qualification was attempted.

| Source | UTF-8 bytes | SHA-256 |
|---|---:|---|
| [Frozen v26](agent_v26.py) | 899,988 | `11dd9b19c0b06ebb5de83baff9fe1bcd2d4bcbc4818a196cdbebe90dd969e221` |
| Planned trial, rejected | 899,816 | `1f31f33a1869f8c3802eba9de6163dded019bdcb1536834c2bf99f63a817a0a7` |
| [Working source](agent.py) and [distribution](dist/agent.py) | **899,961** | `0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940` |

## What changed

1. [Shared type checks](agent.py#L194) replace 34 adjacent numeric checks on simple names and 50 simple list checks in 37 functions. The numeric checks reject booleans. The list helper preserves subclasses. No dictionary or text extraction was applied. All 1,270 original function signatures and 443 formatted expressions were retained.
2. [Temporary comparison](agent.py#L15337) copies the existing bindings and trace before checking the additional rows. Temporary field guesses and diagnostic entries cannot be appended to the live containers. Existing entries are shallow copies. Real store calls and accounting stay on the main path. A blank cache would reintroduce an unrelated example field. Two stale incoming binding cases remain unresolved.
3. [Final range check](agent.py#L14326) runs through [act](agent.py#L2417) at the [purchase boundary](agent.py#L14397) after ordinary cart review. It applies only to one requested product and one held line, which can contain multiple units. It requires an active non-reference range or span, one exact product field, a signed decimal with a recognized unit on each side, and the same base dimension. Integer scaling avoids float rounding at the boundary. A shorter span is blocked only if the shopper text contains one matching signed measurement with affirmative coverage wording. The helper adds no order authority, contact, inference or store read. It never turns an existing negative proof into a positive one.

The proposed raw payment veto, reordered questions, automatic cheapest replacement and broader conversion in shared matching remain excluded. Search, ranking, model prompts, recovery rules, budgets and the comparison allowance were left unchanged.

## Why the implementation differs from the plan

The first version treated “up to” as required coverage irrespective of the property. A maximum error of ±2 mm permits ±900 µm. A meter required to cover ±2 mm cannot meet that request with a ±900 µm range. Both requirements can arrive in the same normalized form. Even a property explicitly named “measurement range” may have a ceiling.

The [independent checkout study](analysis/v27-build/independent-Codex.json) included paired cases with the same normalized need and listing but different shopper instructions. All arms used the same 51 expected decisions.

| Trial | Correct | Gains vs v26 | Lost prior successes |
|---|---:|---:|---:|
| v26, numeric cleanup, private state or list cleanup | 27 | 0 | 0 |
| Original planned veto | 29 | 15 | 13 |
| Require a known range or span property | 37 | 14 | 4 |
| Also search for words suggesting a ceiling | 38 | 13 | 2 |
| **Require positive, matching coverage evidence** | **41** | **14** | **0** |

The negative-word approach still misread “capped at” and “within”. A price cap in a separate sentence suppressed a real range shortfall. The selected version looks immediately before the recorded measurement for a coverage phrase such as “must cover up to”. A conflicting or absent numeric match leaves this additional veto inactive. The test corpus includes explicit ceilings, a separate price limit, revised measurement details, earlier approval, a one-step finish and a second product. It tests interpretation given a scripted brief. It does not measure live brief extraction.

The final build gained eight of the reach decisions and six dispatch decisions. It used the same 110 store steps, 53 edits and six contacts as v26. Local purchases fell from 45 to 31 and simulated charges from 52,200 to 35,700 cents. On two existing successes the internal reason or earlier hold changed. Missing approval still ended without payment. A later adequate revision cleared the earlier shortfall and bought the same item for 1,100 cents. No prior successful action sequence, item, charge, contact count or model attempt count changed.

Nine incorrect purchases and one missed valid purchase remain in this population. These include incompatible dimensions, unsupported notation or prefixes, mixed availability, a multi-product basket, an excessive error and an unidentified property. A valid conversion in the opposite direction can still be blocked by the earlier proof system. The [825 decimal checks](analysis/v27-build/independent-Codex.json) cover only signed values and supported symbols, with 275 insufficient values caught and zero incorrect vetoes.

**Size decision.** The stronger check would take the prior plan to 900,304 bytes. The separately tested list extraction saved 343 bytes, leaving **38 bytes** under the strict limit. [Source reconstruction](analysis/v27-build/source-Codex.json) checks exact reversal, signatures, formatted expressions and transformation order. The list-only and behavior-only arms were compared separately on the same fixtures and all recordings. The oversize arm remains a diagnostic. Removing the measurement helper and its single call restores the 898,510-byte isolated control with list extraction. If list extraction must be removed, also remove the dependent guard until a measured replacement fits. The 898,853-byte prior plan and frozen v26 remain available for rollback.

## Regression evidence

| [Archive](analysis/v27-build/replay-Codex.json) | Same recorded ending | Recorded wins retained | Matched requests / store actions | Repeat-checkout wins |
|---|---:|---:|---:|---:|
| v24 | 68/74 | 52/52 | 1,194 / 2,413 | 18 |
| v25 | 72/74 | 47/47 | 1,502 / 2,549 | 15 |
| v26 | 74/74 | 50/50 | 1,352 / 2,587 | 18 |
| **Total** | **214/222** | **149/149** | **4,048 / 7,549** | **51** |

The working build and both isolated arms matched v26 on all 222 measured prefixes. Six v24 failures and two v25 failures already diverged under v26. Reuse ended at those boundaries and their subsequent outcomes remain unknown. The complete histories retained 612 contacts, 168 orders, 46 declines and 302,454 simulated cents charged. Of 372 requested positions, 332 were held, 295 ordered and 255 credited. The archives overlap in underlying tasks. Matching them does not establish a score gain.

- [Planning fixtures](analysis/v27-build/validation-Codex.json) retained the 16 corrections in 80 combined cases, from 26 to 42 suitable outcomes. All 100 edits and 180 steps remained unchanged. Thirty unauthorized payments remain in these adverse cases. The new veto has no authority logic.
- The narrower test deliberately missed cases without positive raw wording. The 17 measurement dispatches remained at v26's 7/17, below the original trial's 13/17. The 34 final-action probes also matched v26, including two short revisions the planned version blocked. The separate 24 range holds improved from 14 to 15 correct. All six approval probes and 21 original consent checks passed. The 99 instruction cases still include 54 unauthorized payments. All quotation and later-response behaviors were preserved, including their failures.
- All 61 preview cases preserved reads and strict judgments. The one live comparison in the v26 archive kept both existing keys and 78 prior log entries with zero shared containers or live mutations. It produced no new advisory. The type checks matched in 84 comparisons. Accepting booleans as numbers caused six mismatches and requiring exact runtime types caused seven.
- [Historical checks](analysis/v27-build/verification-Codex.json) passed 49 current suites, 67 duty cases, 56 local holds, 21 paging cases and nine resource scenarios. The five historical diagnostics retained their original results, including failures. Across 672 recovery states the same 156 orders were retained with no new or switched orders and no invalid endings. Both transport endpoints retained their retry behavior.
- [Paired branch checks](analysis/v27-build/preservation-Codex.json) retained 184 guards, 38 decisions, 60 raw restriction probes, six refusals, eight action cases and 528 variant pairs over 24 seeds. Existing invitation and subject controls still pass 34/36 and 15/19. All five historical missing-instruction cases remain unsafe.
- [Local CPU measurements](analysis/v27-build/resources-Codex.json) used 31 warmed samples per check. On a shorter-than-required listing the median rose from 0.669 to 0.866 ms with 315 characters and from 0.682 to 1.252 ms with 50,739 characters. The latter peaked at 106,363 traced Python bytes in the working version. These figures vary with the host and exclude network latency.
- The [standard build](analysis/v27-build/build-Codex.json) passed size, entrypoint, static safety, identity, explanatory-text and similarity checks. Worst unpublished structural and prompt Jaccard scores were 0.347346 and 0.730535. The [team scan](analysis/v27-build/team-Codex.txt) found zero additional matching normalized functions or long paragraphs in 46 comparisons after accounting for 353 public sources. These local results cannot establish service acceptance.

Keep the release gates in the [follow-up plan](update-plan-agent-v27-followup-Codex-2026-12-17.md). Customer authorization, context ambiguity and unresolved product evidence require further work. Any paid comparison needs separate authorization. v26 remains the latest frozen version.
