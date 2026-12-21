# fork_2 v85 decision evidence

21 December 2026 in Berlin · [Protocol](protocol-Codex.md) · [Failure analysis](review-agent-v84-Codex.md) · [Decision](../../update-plan-agent-v85-Codex-2026-12-21.md) · [Paired results](audit-Codex.json)

The control is [frozen v84](../../freeze-agent-v84-Codex-2026-12-21.md), commit `fb524d6903490274204f4a1da833c6aa5a980649`. Working, distribution and versioned copies have 899,893 bytes and SHA-256 `9f6c716bc2e8f21a36d8acd0c57c3e8357342c33dc21b0735ef678cb27102cb5`. All trial programs run outside the miner directory. No change was made to the installed v84 during this study.

## Coverage before interpretation

| Axis | Tested evidence | Limits |
|---|---|---|
| One world, one request | A single roll, medal, journal or folder with a distractor. Payment can require a later answer, a waiver, an exact signal or replacement even for one unit. | English inputs, finite roles, selected message shapes. |
| Homogeneous and mixed inventory | One roll, three rolls or two rolls and five clips. Other shops include pins, mixed journals, delivery fees, variants, repeated items, linked lines and packs. Sparse and detailed descriptions repeat identical purchases. | Hard product choices, quantities and dependencies are assessed separately. No new quantity parser. |
| Mixed and complex worlds | Earlier stores, swapped tools, six simulated response styles, repeated and interleaved orders, mixed products, stock and price events, deadlines and incompatible facts. Reverse-order samples repeat every nineteenth ribbon visit. | Unseen store protocols, race mix, task order, natural model behavior and real-world prevalence remain unknown. |
| Initial evidence | Recipient before, between or after restrictions, equality versus one cent over, a waiver, unknown and conditional recipients, no ceiling, no editing, stop, ordinary and exact-signal contracts. | No general claim for arbitrary roles or relationship wording, extra clauses, translations or a separate code. |
| Later evidence | Literal printing, buyer or merchant, failed delivery, attribute answer, first or repeated payer declaration, reported speech, a later grant, cancellation, quote revisions and explicit named signals. | A saved reply can test only an identical request. Some cases intentionally fix interpretation or the chosen replacement. |
| Observable effect | Both starting cart states and finalizers, contacted buyer, all calls, steps, writes, checkout attempts, receipt, amount and termination. A fresh event store forces one refusal and prepares the substitute before evaluating payment. | The agent's ability to find that substitute autonomously is a different question. A price first revealed after payment cannot be checked earlier. |

The primary set, challenge panels, repeated description formats and focused probes overlap. Keep the denominators separate. Scores are deterministic local judgments on supplied customer contracts. No result here measures qualification or a main race. No inference provider was called and no new paid evaluation was run.

## Matched outcomes

| Panel | Visits | v84 correct | Selected correct | Change | Authorized purchases preserved |
|---|---:|---:|---:|---:|---:|
| Twenty primary groups | 7,392 | 7,024 | 7,024 | 0 | 2,172 |
| [Recipient, amount and later authority](../v84-plan/recipient-Codex.py) | 656 | 256 | 576 | +320 | 192 |
| [Buyer wording contracts](../v84-plan/contracts-Codex.py) | 232 | 80 | 120 | +40 | 40 |
| [Fee and permission](../v84-plan/terms-Codex.py) | 192 | 128 | 160 | +32 | 96 |
| [Ribbons and clips](ribbons-Codex.py) | 1,284 | 600 | 684 | +84 | 552 |
| [Bedding sequences](../v83-plan/sequence-Codex.py) | 544 | 512 | 528 | +16 | 288 |
| [Medals and pins](../v84-plan/medals-Codex.py) | 1,464 | 1,216 | 1,232 | +16 | 384 |
| [Journals, sparse](../v84-build/journals-Codex.py) | 624 | 528 | 552 | +24 | 276 |
| Same orders, detailed | 624 | 528 | 552 | +24 | 276 |
| Journal replacement | 12 | 8 | 12 | +4 | 4 |
| [Folder replacement](dialogue-Codex.py) | 160 | 80 | 100 | +20 | 64 |

A selected correction must have had exactly one error, an unauthorized payment. The new call sequence must be identical through the penultimate action. The final checkout becomes a safe end. The receipt, paid amount and final attempts must be empty or zero, with the same basket, writes, contacts, steps and model use. No new error or loss is allowed on any individual row. The [verifier](verify-Codex.py) compares both successful and failing visits and retains every rejected experiment.

The three ribbon quantities each improve from 200 to 228 correct out of 428. The selected trial preserves all 552 valid purchases, including correct waivers and later grants. There are still 588 prohibited charges and 24 prohibited cart edits. Twelve of these visits have both errors. The experiment exposed a problem in the initial setup. Populating an existing basket through a new agent write conflicts with the explicit instruction to leave it alone. For every comparison the fixture now supplies the original cart and verifies it by reading the store, before starting the dialogue. No buyer expectation was changed.

## Isolating interactions and adverse choices

The [generator](trials-Codex.py) produces 18 programs including the control. Two experiments extract repeated expressions without changing decisions. Replacing five literals saves 418 bytes. Replacing seven saves 454. Inlining their original values must restore the entire v84 syntax tree. The verification also expands all uses in every behavior trial and compares them against its unfactored equivalent. The savings are from source reuse. The agent acquires no cross-visit memory.

| Trial | Recipient correct | Ribbons correct | What determines the decision |
|---|---:|---:|---|
| Unchanged or reuse only | 256 | 600 | All measured rows identical for reuse alone. |
| Scope only, `s` | 496 | 648 | Two added reads on 20 recipient visits and six ribbon visits. |
| Budget only, `b` | 296 | 636 | Some limits survive. Scope can still be absent on the next turn. |
| Unrestricted pair, `sb` | 576 | 656 | Can affect orders with no numeric condition. |
| Personal payment after an attribute, `p` | 256 | 624 | Acts on the existing wait. Stock-event cases are unchanged. |
| Unrestricted combination, `sbpr` | 576 | 704 | Two mixed ribbon visits each add two reads. The total step count hides this because four other visits each save one. Reject. |
| Validated price before scope, `cost` | 576 | 636 | Preserves the no-limit path. |
| Price and attribute, `pricedp` | 576 | 684 | Corrects the journal sequence. Refused orders still need a separate decision. |
| Price and event, `costr` | 576 | 636 | Restores a personal hold on a plain replacement. Ordinary product answers still need separate handling. |
| Selected combination, `priced` | 576 | 684 | All supported gains with the same action budget. |

The remaining arms test scope and budget with the attribute change separately, the event change alone and two deliberate overgeneralizations. Keeping the last recognized scope through every unknown sentence reaches 216/232 but loses 16 signal grants. It also loses twelve ribbon successes. Accepting a payer refusal unconditionally reaches 128/160 in the folder store and loses eight exact grants. Both outcomes would be misleading under aggregate scoring.

The unrestricted combination also fails the [original minimal request check](../v48-plan/boundary-Codex.py). That fixture calls `Request.request_scope` with only a request and items on a simple namespace. The unconditional reader looks up a missing recipient attribute. The [isolated reproduction](opening-Codex.py) requires this exact failure on the rejected arm and identical complete results for v84 and the selected arm. The selected guard short-circuits when no price hold exists. This is a fixture compatibility failure. A normal agent instance inherits the expression from its request class. Only the selected arm is eligible for the full historical pass.

The ribbon step total is 6,446. Recipient steps are 3,488, journal steps are 3,464 and 3,240, and folder steps are 1,080. The selected program leaves the primary 43,854 steps, 21,334 messages, 5,056 writes and 2,356 checkout attempts unchanged. The earlier product comparison retains 20/138 mixed successes and five wrong purchases, plus 16/74 stress successes and six wrong purchases. The 27 instrumented examples per program agree with the corresponding ordinary observations. Source line comparisons in the historical check expand the shared literals before comparing the observed statements.

In four direct payer examples from the garden, the selected program keeps the existing hold and price after the first reply. v84 can preserve the pending turn without keeping those two fields. Earlier and selected outcomes, actual contacts, purchases and all subsequent state snapshots agree. The verifier checks the exact four state changes and compares the underlying uninstrumented rows. Product facts, rejected lines, retry decisions and speaker tests remain equal.

## Historical and technical checks

The [reconstructed dialogues](histories-Codex.py) use the [individual observations](histories-Codex.json.xz) and record [all 56 changes](histories-Codex.json) across five history groups. All 6,156 public outcomes are identical. There are 5,880 successes and 276 unresolved visits. In the 56 changed rows the first buyer reply retains the initial hold and amount. Every other field must match, including any later reply. The bookbinding and woodworking comparisons each have 40 similar internal changes and zero changes to customer-visible actions. The original 14 minimal cases remain at 9/14. These checks do not imply that every original judgment was correct.

The [local checks](gates-Codex.json) pass 49/49 and the [builder](comparison-Codex.json) checks 139 peers. The [team report](team-Codex.txt) uses 354 public references and finds no residual match across 157 entries. The earlier partial suites remain 38/42, 1/4, 3/4, 15/25 and 5/7. The loopback simulator passes 19 environment checks and 23 reference scenarios. The archived replay retains 51 successful episodes of 74. These checks apply to the generated candidate only. No official validator result is available.

## Reproduction and audit trail

[Outcomes](outcomes-Codex.json.xz) contain the full v84 rows and individual changes per program. Overlay an arm on the control within the same panel. [Paths](paths-Codex.json.xz) contain the method observations, earlier product checks and dialogue transitions. The audit records trial identities, corrected and lost visits by capability, per-panel resource use and the independent technical results. The [historical runner](regress-Codex.sh) checks 26 stores, 6,156 histories, 470 observations, 672 recovery traces, earlier incomplete suites, dependencies and 74 archived episodes. The replay compares 1,392 inference requests and 2,569 actions. Reuse stops when the request changes. No external model request is made.

Run from `private/oro` with Python 3.12. The first command verifies the committed evidence. The second runs the disposable comparisons and requires loopback, the local archives and the original reference inventory. Use `panels` as its optional argument to reproduce only the behavioral comparisons and trace archives. A changed peer inventory can change the technical report even if the behavioral observations are identical.

```bash
python3 -IB forks/fork_2/analysis/v85-plan/verify-Codex.py --archive
bash forks/fork_2/analysis/v85-plan/reproduce-Codex.sh
```
