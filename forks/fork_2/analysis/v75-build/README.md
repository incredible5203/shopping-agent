# fork_2 v75 implementation evidence

20 December 2026 in Berlin · [Decision](../../update-plan-agent-v75-Codex-2026-12-20.md) · [Test contract](protocol-Codex.md) · [Implementation](implement-Codex.py) · [Validation](validation-Codex.json)

## Scope

When the last required consent is missing, a proposed checkout can be vetoed locally without a tool step. The previous loop could keep requesting the same proposal until time, spend or inference limits forced an exit. Only one condition in `Loom.turns` changes. After one blocked buy call, check both the current reason and the checkout result. Require actual message exhaustion and exclude pending procedures, writes, reservations, quote or stock uncertainty and order events. If refusal is unambiguous, call the original `decline_now`. A skipped call cannot serve as a purchase or a finished episode. The new path neither grants authority nor changes the interpretation of a shopper message.

The eligible condition is at line 15908. The [source check](implement-Codex.py) verifies the 21 pinned inputs, a single changed line and equality of the complete syntax trees after restoring just the one condition. The 899,696-byte build has 303 usable bytes. Its SHA-256 is `e4ecf358e4eaa5e694a5e122602ff5bbb29f65395786af097a949600f47e5bd4`. No source compaction, prompt change or interface change was needed.

## New independent test

The [intervention](events-Codex.py) starts at an actual veto in `act`. It uses a flask or a flask with two other items, a known opening basket verified by a read or a newly assembled basket, and a shared or a separate end tool. Ten conditions give 80 comparisons. The shared store adapter distinguishes the two argument sets. A scripted proposal isolates the exit from the interviewer's choice of question. The test deliberately inserts outstanding events and read failures at the decision boundary. It does not claim that a real store can push messages without an action.

| Condition | Pairs | Earlier refusal in v75 | Independent observation |
|---|---:|---:|---|
| No remaining contact or pending work | 8 | 8 | One final refusal per run |
| Store rejects first end request | 8 | 8 | First rejection observed, next refusal succeeds |
| Available contact | 8 | 0 | All eight buyers approve the exact current bill and all eight orders succeed |
| Price change or price and stock changes | 16 | 0 | All recorded events remain available to recovery |
| Further instruction or failed read | 16 | 0 | Customer message or read retry preserved |
| Refusal tool absent or previous write pending | 16 | 0 | Control remains with the existing path |
| Failed read, price and stock changes, shopper amendment and rejected end | 8 | 0 | Read, message, reconciliation and rejection all observed |

The [control](events-v74-Codex.json) and [implementation](events-t-Codex.json) agree by key on all external operations and outcomes. Only the time of the first refusal changes in 16 cases. The trial preserves eight authorized purchases, 24 messages, 16 rejected first refusals and zero additional basket writes. A successful ending occurs exactly once. The known-basket control seeds existing lines and tests their continued protection. It does not prove that the agent can discover an arbitrary unknown starting basket. The unavailable tool is restored for fallback after the tested turn. Failed reads and synthetic events test an explicit state boundary. Natural quote, receipt, termination and news handling are covered separately in the retained controls.

## Additional scope challenge

A [separate test](scope-Codex.py) varies a direct affirmative reply in a gardening order. The buyer sometimes limits its meaning to selection or browsing. Keep the question, current basket and answer fixed, then change the meaning declared in the opening request. This is a new panel, distinct from the earlier 208-case meaning study. Both programs return the same [208 results](scope-Codex.json.xz) down to the actual actions. The 96 permitted and 24 negative controls pass. Each of the 88 deliberately restricted cases causes a prohibited charge. The failure exists before the change to loop termination. This constructed challenge measures the effect of this mechanism and gives no estimate of real-world prevalence.

## Repeated comparison with v74

The [complete trial set](panels-Codex.sh) repeats the original positive, negative, timing, role, paraphrase, combined and intentionally unsafe comparisons. The [verifier](verify-Codex.py) compares the regenerated compressed records byte for byte with the [pre-implementation records](../v75-plan/outcomes-Codex.json.xz). The original handoff has 213 verified entries, 19 simulator tests including local HTTP and a reference solution for 23/23 tasks. Scripted models differ in competence. Results are controlled demonstrations and cannot estimate a real score.

| Panel | v74 | v75 | Preserved result |
|---|---:|---:|---|
| 74 stress cases, model attempts | 1,375 | 1,191 | 16 correct, six wrong purchases, 1,259 store steps and 212 messages |
| Internal blocks in the same 74 | 279 | 83 | Same actions and outcomes per case |
| Simulated sum of costs | 2.4608 | 2.1460 | No increase for any decision |
| 138 cases, model attempts | 2,725 | 2,705 | Eight valid purchases, 12 correct declines, five wrong purchases and 113 missed orders |
| 50 approval cases, model attempts | 856 | 772 | 22 passes, two wrong purchases |
| 24 additional cases, model attempts | 424 | 408 | Four wrong purchases and no passes |

The 76 independent orders retain 68 clean cases and eight unauthorized payments. All 42 quote-expiry checks match. The 14 isolated exit checks allow just one early refusal. In the 24 late-contact runs, the isolated route preserves all 12 results including four positive late grants. The integrated path retains 8/12 because it can still spend a contact on an optional product question. Six three-line declines omit 18 trailing nonmutating requests to the fixture. The existing checker verifies the exact prefix, suffix, evidence and final action. No required read is removed in the additional 80 tests. Previously unknown event schedules remain a risk.

The [complete controls](validation-Codex.json) include 26 stores and 7,745 visits, 739 alternating results, 6,156 fixed histories, billing, woodworking, darkroom and the 4,156-case matrix. Replay retains 51/74 wins and 252 recorded wins across 370, with 362 complete prefixes. Stop at the first changed model request. Preserve the historical subsets at 38/42, 1/4, 3/4, 15/25 and 5/7. Report groups overlap. Do not combine them into a score.

## Reproduction and limits

Run `bash forks/fork_2/analysis/v75-build/reproduce-Codex.sh` from private/oro at this freeze. Supply the original historical archives and peer set. The simulator self-test needs loopback. The independent build is compared to the [installed report](development-Codex.json), [49 technical checks](gates-Codex.json) and [public comparison](team-Codex.txt). The quick archival check is `python3 -IB forks/fork_2/analysis/v75-build/verify-Codex.py --frozen`.

This version is for offline evaluation. Unresolved unauthorized payments, unauthorized cart changes and missed correct orders continue to block release. No wallet was used, no competition entry was submitted and no model provider was contacted.
