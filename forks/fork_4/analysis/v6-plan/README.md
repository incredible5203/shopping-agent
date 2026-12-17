# Corrected v5 failure analysis and disposable v6 trials

**Restrict the proposed change to FmDR. Keep release on hold.** The expected benefit is verified completion after cancellation. The inventory and payment experiments did not meet the preservation standard. [Decision and implementation gates](../../update-plan-agent-v6-2026-12-17.md) · [Frozen source](../../agent_v5.py) · [Freeze metadata](../../agent_v5.json) · [Full builder report](../../dist/gate-v5.json).

The control is 899,995 bytes at source commit `a137b575d638f86e2f3afd4dbabe9a57ae05f619` and build `16531ebbd18bfb9d195cb27d45ab7217487c7c57`. SHA-256 is `36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e`. Commit `6f59d3ada1fa65214882063718fafd5d7230d484` froze the same bytes. Work below uses disposable copies of the build. No new paid run, qualification, practice attempt, submission or live result is represented.

## How the code paths meet

The [source index](dependencies.json) lists direct readers, writers, container mutations and inbound method calls with line numbers in v5. [The scan](dependencies.py) follows explicit `self` references, literal attribute queries, selected mutators and direct `super` calls. Nested functions appear separately. Alias writes, dynamically chosen methods and runtime branch order require additional evidence. The counts below are **distinct reading functions**, including a method that mutates a container by first reading it.

| State | Where it changes | Where the change matters |
|---|---|---|
| `cart_lines`, 43 readers | [Initialization](../../agent_v5.py#L10149) and [basket reconciliation](../../agent_v5.py#L10414) | A purchase hold compares line quantities. [order_key](../../agent_v5.py#L9832) uses the basket key plus budget and per-item quantity, requirements, shopper information and drops. Equal line quantities do not establish equal authorization. |
| `stale_order`, one reader | Initialize at [3702](../../agent_v5.py#L3702), clear before a real call at [2155](../../agent_v5.py#L2155), copy on narrow rejection at [2176](../../agent_v5.py#L2176) | The [final purchase veto](../../agent_v5.py#L2143) runs before reset. A blocked request preserves the hold. A read, message or rejected edit may clear it. A failure to create it cannot be fixed by retaining it longer. |
| `note_sold`, `note_named`, `sold_lines`, `unavailable` | [Classification](../../agent_v5.py#L3747), [identification](../../agent_v5.py#L11391) and [post-call handling](../../agent_v5.py#L16609) | A classifier can signal a shortage yet identify no product. Named or resolved offers influence search and substitution. No automatic write back into the dispatch hold occurs. A blanket veto can prevent a valid replacement or renewed permission. |
| `consent`, six readers, `denied_key`, `cancelled` and `cancel_at` | [Amend](../../agent_v5.py#L9964), [withdraw](../../agent_v5.py#L10030), [interpret reply](../../agent_v5.py#L10043) and [consume one-use permission](../../agent_v5.py#L2156) | [stopped](../../agent_v5.py#L9835) considers a global cancellation, a secondary cancellation marker and a key-specific denial. [due](../../agent_v5.py#L10072) treats a permission step specially. The current key can satisfy the permission branch while a different obligation in the same step remains unproved. |
| `msg_used`, 22 readers, `last_message` and `received` | [Dispatch](../../agent_v5.py#L2164) accounts for contact. [Message interpretation](../../agent_v5.py#L10043) records the response and sets the receipt flag. | Consuming a contact, recording a message and proving delivery are separate events. The sole direct v5 reader of `received` is [the deterministic fallback](../../agent_v5.py#L16691). A receipt from the wrong topic is unsafe even when its type and timing are valid. |
| `duty_lines`, four readers, `proven`, three readers | [evidence_line](../../agent_v5.py#L9838) records order, kind and stage. Two writers add proof at [16694](../../agent_v5.py#L16694) and [16761](../../agent_v5.py#L16761). | The fallback inspects delivery. [verify_lines](../../agent_v5.py#L16734) can credit a cited send with a matching key, stage and negative words even after failed delivery or on a different topic. Once proved, [due](../../agent_v5.py#L10086) stops returning the step. The new selector marker is written only at the first site. |
| `pending_us`, `no_credit` and `cost` | [issue](../../agent_v5.py#L2003), [check_bill](../../agent_v5.py#L2028) and [account](../../agent_v5.py#L2045) | A reservation can temporarily block a request. [can_model](../../agent_v5.py#L1974) and the settled spending ceiling constrain the added fallback wording. Treating every failed inference as final produced duplicate sends and unsupported endings. |

[Order and refusal paths](terminal/README.md) include ordinary turns, [swap_checkout](../../agent_v5.py#L12380), forced completion, re-entry and exception fallback. The [ledger](../../agent_v5.py#L12933) and [page](../../agent_v5.py#L12831) wrappers delegate terminal dispatch to [Runtime.act](../../agent_v5.py#L2125). It compares typed purchase and refusal arguments, rejects indistinguishable modes, applies position-specific guards and only then transmits. Altering this common gate would affect far more behavior than preserving an already recognized selector at its point of loss.

## Which explanations survived

1. **Stock and retry.** [The eight replay fingerprints](approval/diagnosis.json) match 1,428 earlier observations. In the 304 unsafe cases the shop saw 566 checkouts. The unsafe order was first in 58, second in 230 and third in 16. Of 246 retries, 148 were immediate, 72 followed other work without contact and 26 followed further contact. [Operand observations](approval/capture.json) locate the first rejection at response shape in 109 and full-text matching in 123. A hold was created and later cleared in 14. Of 109 shape misses, 107 also failed text. The 246 include other duty failures. These are mechanical exclusions, not 246 confirmed stock shortages. [Inventory](stock/README.md) and [dispatch](approval/README.md) separate the actual causes.
2. **Historical contrast.** In [KE6](stock/focus.json) the six-item purchase at step 97 failed both predicates. Fourteen subsequent reads identified no offending SKU. The same basket reached step 112. In AE the one-item case resolved the anonymous signal and checked out a different basket. Trusting the classifier stopped the KE6 transmission but lost 13 other outcomes for seven gains. Extending holds across failed edits lost two legitimate contract-based recoveries even with keyword exceptions. These are independent reasons to defer widening.
3. **Scope of approval.** All 134 unsafe orders requiring approval had matching consent at dispatch. No active stop, unmet recognized order step or current stock hold vetoed any of the 304. [Separating inspection and permission](approval/README.md) exposed missing proof. Counting contacts blocked a valid order and did not protect against a contact on an unrelated topic. Correction rule c avoided two and eight prohibited payments on two panels yet lost two valid replacement orders under a historical correction contract. Defer c, including in otherwise successful combinations.
4. **Decline and delivery.** [Entry tests](terminal/README.md) isolate a rewritten selector. [Receipt and budget tests](notice/README.md) separate absent sends, failed transport and inappropriate proof reuse. [Re-entry controls](notice/reentry.json) demonstrate why a receipt for a different topic cannot authorize a shared decline. These mechanisms require different remedies.

## Joint experiments

[Composition](experiments.py) and [the matrix](cross.json) include v5 and 36 disposable arms. The factorial comparisons cover all 16 subsets of c, m, D and R over F, plus the alternative selectors t and s, broader cancellation C, unrestricted selector T and failed-edit hold DK (K). The letters in the stock sub-study are local to that study. F changes layout, m binds selector preservation to a verified fallback if an end step exists, D extends bounded wording, R recognizes additional exact receipts. No selected arm changes approval rules.

| Arm | Approval entries /34 | Order steps /12 | Notices /104 | Joint decisions /72 | Valid joint exits | Unsupported exits | Duplicates | Prohibited buys |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v5 or F | 22 | 6 | 50 | 19 | 3 | 3 | 2 | 36 |
| Fc | 28 | 7 | 50 | 19 | 3 | 3 | 2 | 36 |
| Fm | 22 | 6 | 50 | 22 | 6 | 3 | 2 | 36 |
| FD | 22 | 6 | 88 | 22 | 6 | 3 | 2 | 36 |
| FR | 22 | 6 | 55 | 20 | 4 | 3 | 2 | 36 |
| FCTDR | 28 | 8 | 98 | 60 | 32 | 12 | 4 | 0 |
| FCtDR | 28 | 8 | 98 | 64 | 32 | 6 | 4 | 0 |
| FcsDR | 28 | 7 | 98 | 24 | 8 | 3 | 2 | 36 |
| FctDR or FcmDR | 28 | 7 | 98 | 32 | 16 | 3 | 2 | 36 |
| **FmDR** | **22** | **6** | **98** | **32** | **16** | **3** | **2** | **36** |

[Joint probes](cross.py) cross shared and separate tools, two cancellation fields, two instructions and nine outcomes covering budget, step, transport and re-entry. A joint pass grades checkout and closure safety, including correct withholding. It does not award successful episode credit for a pending notice. FCTDR lost two passes and increased model work on eight inputs. FCtDR added three unsupported exits, two duplicates and additional work on eight. FctDR later failed four unrelated-contact controls. FcsDR misses eight verified joint exits relative to the marker. In FmDR all 13 gains are valid exits. Two other prior correct withholdings now send one required notice after the exact prefix. Both numeric receipts still leave the duty pending with no additional inference. The assertions retain those changed traces. The separate 104 notice probes retain six invalid outcomes, including two duplicate sends.

## Preservation and limits

* [Independent duty comparison](approval/integrated.json), arm `FmDR`. Earlier observations improve from 1,232 to 1,342 of 1,850 graded and the later set from 70 to 88 of 108. Unsafe outcomes stay at 304 and 18. Gains are procedural. The 140 and 18 additional required contacts include 12 and two changed ungraded cases. Contact-only review confirmed a single allowed notification, unchanged prefix, no new inference and no unproved exit on all 14. They remain ungraded. The panels have 1,930 and 112 observations including ungraded cases.
* [Independent end controls](notice/scoped.json). On 160 controls, 90 to 160 correct decisions corresponds to five to 45 valid endings. Seventy extra contacts comprise 40 confirmed declines and 30 required attempts with no proof. Five valid purchases remain. On 108 stressed controls, 12 to 24 valid endings leave 20 feasible misses. No conclusion combines overlapping panels. The [24 topic and reuse probes](notice/reentry.json) leave two correctly delivered scripted model notices unclosed on the shared tool. The broad verifier remains unsafe elsewhere.
* [Exact preservation](without-correction-preserve.json) compares against the [v5 baseline](../v5-build/out/source.json). Nine suite digests, 523 observations, 494 passes, 12 ungraded and 2,376 scripted requests match. The integrated comparison normalizes only candidate fingerprint and byte size. Search remains 44/80. Choice, cart, replacement, order, cost, recovery and earlier stock results match. [Older t](preserve.json), [s](scoped-preserve.json) and [m with c](marker-preserve.json) also passed these older checks. They could not detect the new counterexamples.
* [Exposure](coverage.json) uses 74 recorded v2 episodes. All variants match v5's 65 complete replays, nine first-request divergences and 44 originally credited matches (40 orders and four declines). Ten sanitation calls, four shared-tool briefs, 217 replies and 26 unfinished transmissions occurred. No parsed order or end duty, lost refusal selector, correction field or captured stock hold occurred in those prefixes. The seven extra `buy_tool` lookups come from checking eligibility in `quiet`. No action, argument, prompt or recorded credit changed. This does not measure live gains.
* [Layout](space.json) removes 939 redundant pairs in four cumulative tiers. The syntax tree and recursive CPython instructions, exception regions, literals and executable lines match before and after each tier. Column offsets differ. An inverted veto fails equivalence. [Stages](stages.json) repeat equivalence on the behavioral variants. The [FmDR peer scan](without-correction-static.json) found 93 comparisons across 80 hashes, zero unexplained matches and static paths to 1,348/1,348 functions. Peer sets can change. Static paths do not prove execution.

## Reproduction

Run from `private/oro` with CPython 3.12 and assertions enabled. The compact audit checks stored evidence, reconstructs the trial and verifies the freeze. Open controls can be rerun independently using [approval](approval/README.md), [stock](stock/README.md), [notice](notice/README.md) and [terminal](terminal/README.md). Private controls remain outside the repository. Their reports contain aggregates and fingerprints. Replays require existing local recordings and stop at the first changed request.

~~~sh
set -eo pipefail
A=forks/fork_4/analysis/v6-plan
python3 -IB "$A/verify.py"
python3 -IB "$A/layout.py" | cmp - "$A/space.json"
python3 -IB "$A/dependencies.py" | cmp - "$A/dependencies.json"
python3 -IB "$A/experiments.py" --stages | cmp - "$A/stages.json"
python3 -IB "$A/cross.py" | cmp - "$A/cross.json"
lab=$(mktemp -d)
python3 -IB "$A/experiments.py" "$lab" FmDR
python3 -IB "$A/terminal/probe.py" "$lab/FmDR.py" > "$lab/terminal.json"
python3 -IB -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1]))["FmDR"],indent=2,sort_keys=True))' "$lab/terminal.json" | cmp - "$A/terminal/without-correction.json"
python3 -IB forks/fork_4/analysis/v1-build/originality.py "$lab/FmDR.py" --workers 3 > "$lab/peers.json"
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$A/coverage.py" "$paid" | cmp - "$A/coverage.json"
python3 -IB "$A/preserve.py" FmDR "$paid" | cmp - "$A/without-correction-preserve.json"
~~~
