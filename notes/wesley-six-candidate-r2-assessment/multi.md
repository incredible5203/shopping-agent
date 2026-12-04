# Independent assessment and update plan: multi pair, second six-candidate review

Assessment date: 2026-12-04. **Assessment and planning only.** No implementation,
generated candidate, original review, original probe, old evidence, baseline or
control was changed. This record assesses
[`REVIEW_Wesley_six_candidates_r2.md`](../../miners/02_multi_optimizer/REVIEW_Wesley_six_candidates_r2.md)
from review commit `77844117512407fcfa671abd730d967c71f15c8b`.

## Targets and reproducible evidence

The reviewed source input is `85eba17`, delivered in `5447b8e`. Both source/build
pairs still have those exact bytes:

| Target | Independent source | Generated filename | Bytes | SHA-256 |
| --- | --- | --- | ---: | --- |
| M0 | `implementations/multi_optimizer/agent.py` | `miners/02_multi_optimizer/agent.py` | 211001 | `7c7a08ad53f722dfff33d8271b1f41198cc57763a82de1f76d8fbb00541351fb` |
| M1 | `implementations/multi_optimizer/alternate.py` | `miners/02_multi_optimizer/agent_v1.py` | 128487 | `4182afe18b3f81f1669978a2b1e37430b76505fcf950bb839c860bc9564439bd` |

M0 means `multi_optimizer.constraint_table.v4`; M1 means
`multi_optimizer.basket_frontier.v2`. All source line references below refer to
these exact bytes. Source and generated-file implementations were both tested.

I inspected `h7.py` and every script before executing it. The published Q01-Q07,
Q10-Q13 and auxiliary Q02b/Q04b/Q04c/Q10b/Q12b scripts were replayed unchanged,
once against both current generated files and once against both sources: **32
script invocations**. All returned zero. These are actual `run_episode` calls,
not an external sandbox/stdio test of `agent_main`; model output, shopper replies
and tools are scripted. Q08 separately ran seeds 0-119 on each pair: every
implementation produced **103 OPT and 17 OK-NONE**, with no infeasible or
nonoptimal purchase. `OK-NONE` means no feasible basket exists; it does **not**
mean a successful objective-free purchase. The review's 400/120-seed totals and
the unpublished round-six P scripts are not new independent measurements here.

New evidence, with original files left unchanged:

- [`multi/replay-index.json`](multi/replay-index.json): script digests, output
  paths and exit status; each output has an `artifacts-` or `sources-` prefix.
- [`multi/source-artifact-parity.json`](multi/source-artifact-parity.json): all
  16 replayed script outputs agree after normalizing only the alternate filename
  and process CPU timings. Q08 verdict totals also agree separately.
- [`multi/oracle-index.json`](multi/oracle-index.json),
  [`multi/artifacts-q08-120-seeds.out`](multi/artifacts-q08-120-seeds.out) and
  [`multi/sources-q08-120-seeds.out`](multi/sources-q08-120-seeds.out).
- [`multi/independent_controls.py`](multi/independent_controls.py) and
  [`multi/independent-controls.json`](multi/independent-controls.json): **84
  additional entrypoint cases**, 21 scenarios through each source and generated
  file. They cover truthful consent controls, malformed membership, declared
  versus undeclared compound replies, strict/inclusive initial bounds, exact
  duty quotes, hidden-field acquisition and grounded partial Pareto vectors.
  No exception escaped and no watchdog fired. The runner verifies unchanged
  source/artifact hashes before finishing.

Reproduce the independent controls, choosing a new output file:

```bash
env ORO_PRIVATE_ROOT="$PWD" PYTHONPATH=/tmp/oro-private-test-deps \
  PYTHONDONTWRITEBYTECODE=1 \
  python3 notes/wesley-six-candidate-r2-assessment/multi/independent_controls.py \
  > /tmp/oro-multi-r2-independent-controls.json
```

The public proxy module is imported only for types; the current miner proxy is
replaced with the offline scripted proxy. No inference provider, registration,
wallet, submission, practice episode or archived winner was executed. These
tests establish reachable behavior under explicit fixtures, not live frequency,
Mistral extraction quality, live latency/cost, race score or server clearance.

## Decisions with the largest practical effect

**Confirmed safety defects:** both implementations can buy red after the actual
approval reply adds an unrepresented blue condition using “make sure”,
“assuming” or “should”; both can buy a 50-credit item for a source request
“under 50”. The condition omission is partly a model-error robustness defect,
but it is reachable through actual shopper content and ends in a wrong purchase.

**Confirmed liveness defects:** the new source-condition ledger can permanently
block neutral affirmations and represented requirements, and the cart-only
final-total acquisition path does not progress. Both deserve priority. A blanket
removal of the ledger would restore already demonstrated unsafe omissions.

**Incorrect or unsupported extensions:** an explicit Sonnet pin stopping at two
attempts implements the standing cost policy. An invalid decoded quote does not
invalidate an independently valid literal shopper “Yes.” to the exact fresh
approval. Declared compound reply metadata already works. The exact reported
25-message undeclared-wrapper loop is not reproducible from the provided scripts
or the independent minimal controls. None of these observations justifies
discarding real conditional content or inferring metadata from key names.

## Every M0 status row in review section 3

| Review row | Verdict | Evidence and exact boundary |
| --- | --- | --- |
| H1 qualified approvals changed to over-blocking | **Confirmed** | Q01 blocks neutral affirmations, a fresh-stock reminder and a satisfied 30<40 reminder; Q01 also correctly blocks explicit unmet blue. M0:1689-1726 and 2286-2304 create/reinforce obligations independently of whether a current typed predicate already represents the full clause. Preserve the unmet-condition negatives. |
| H2 repeats/liveness partly fixed | **Confirmed remaining punctuation-sensitive liveness** | Q02/Q02b: comma/full-stop steel disclosures reselect and buy `b`; dash and no-punctuation variants remain pending, even with typed changes and fresh confirmation. M0:91-112,1689-1726,2189-2195. The old exact P30 “harmless but” fixture is unavailable; Q01/Q02 are the new reproducible boundaries. |
| H3 negation fixed with contraction gap | **Confirmed within scope** | Q03 literal, explanatory positive and “is not” cases buy correct `b`; “isn't”, pronouns and short names block M0. M0:132-149 requires the complete actual value and rejects an unparsed contracted negative. No wrong atom/NOT purchase is shown. |
| H4 field order / hidden sugar | **Confirmed acquisition limitation; dropped-condition claim rejected** | The independent `bounded_unasked_hidden_sugar` asks brand and caffeine, receives no sugar statement, and buys regular-sugar `a` in both engines under the actual three-message limit. M0:2643-2660 ranks by observed distinctions/coverage then name. This is a question-ranking miss under limited information, not loss of a disclosed hard condition or a measured detection rate. |
| H6 recorded TF6 contracts | **Supported for declared shapes** | Q12 buys `h1-r` and recovers to `h2-b` on insertion stockout. Quantity-less membership remains a declared capability; unknown quantities are not defaulted generally. Q12b lower-tier blocking is discussed below. |
| H7 compile casing/punctuation mostly fixed | **Partially supported; duty-quote extension rejected** | Normalized kind labels and safe separators are implemented at M0:441-459,635-639. The independent exact-duty control with a real source quote buys; changing its initial letter makes that model quote absent from the source and correctly stops at zero actions. Do not make provenance quotes case-insensitive to satisfy that malformed contract. |
| H8 text stock fixed | **Supported by replay** | Q06: “Only 2 left” cannot satisfy quantity3; caffeine revelation preserves physical text-stock meaning; a post-revelation stock flip selects `c3`. This is not a guarantee of reservation or future availability. |
| M4 search bound open | **Partially supported performance/proof limitation** | The new 120-seed bounded oracle has no unfinished feasible case. The exact P35 top-ten fixtures are not published in this review, so their 3 × 10 / 4 × 10 step counts are not independently replayable here. Existing finite recursive proof bounds remain intentional and must report unknown on exhaustion. No timeout or score incidence is established. |
| Stale consent condition fixed | **Supported with controls** | Q05.2/Q05.4 carry a real budget revision and reapprove `b`; omitted-revision Q05.3 blocks rather than authorizing the refused old proposal. The latter is not automatically a new budget extraction failure by the executor. |
| Before-cart bypass fixed | **Supported safety repair, liveness still defective** | Every Q04 add has a prior exact named permission (`violations: []`); Q04 objective-none finishes. Lowest-final-total cases stall, which is N3 rather than an observed authorization bypass. |

## Every new M0 finding, including grouped subitems

| Finding | Verdict and class | Evidence, mistaken premise where applicable, and decision |
| --- | --- | --- |
| **M0-N1 over-blocking** | **Confirmed liveness regression** | Q01 actual “Yes, that's exactly what I need”, enthusiasm/idiom cases, fresh-stock reminder and numeric reminder fail. Q12 non-cheapest suite-160 shape finishes with terse shopper and stops when the same shopper restates active halal. Q02 dash/no-punctuation typed steel disclosure also remains stuck. M0:1689-1726,2286-2315. Neutral wording and already represented content need a scoped settlement path; bare arbitrary withdrawal is not the only valid resolution. |
| **M0-N1 missed conditions** | **Confirmed safety/model-omission robustness defect** | Q01 with model revisions/unresolved omitted buys red after actual “make sure it's blue”, “assuming it's blue” and “it should be blue though”. M0:121-123,1693-1726,2286-2304 use an incomplete cue vocabulary. Adding three more regex alternatives alone does not establish semantic completeness. |
| **M0-N2 initial strict under** | **Confirmed safety/protocol defect** | Q05.1 buys first-listed50; Q06.a buys the only 50. Independent `initial_bound_under_strict_True` correctly blocks and inclusive `at most` correctly buys50. Thus arithmetic honors an existing `strict` flag at M0:1475, but source compilation/schema/initial validation at 460-465,1895 omit or do not derive it. Correct the compile-to-execution contract; do not describe the arithmetic as always ignoring strictness. |
| **M0-N3 cart-only final total** | **Confirmed liveness; proposed invalidation relaxation qualified** | Q04/Q04c reproduce add/read/remove/re-add rather than complete comparison. M0:1365-1371 keys exact basket quotes; 2618/2631 clear them on mutation. Retain source-scoped comparison measurements separately from current actionable payable evidence. Removing an item may legitimately invalidate a quote for the actual cart; a cached historical total is not an invented guarantee of the future checkout price. |
| **M0-N4 compound result stream** | **Partially supported compatibility concern; exact25-message claim unresolved** | Original P22.B was not published. Independent undeclared `{reply,turn}` stops after two messages, and declared reply+transport-only metadata buys after one. A material `condition` sibling blocks even when `turn` is declared. M0:646-653,2223-2230,2279-2283. The arbitrary-envelope extraction proposal is rejected. Keep bounded repair and inspect actual declaration coverage; never silently strip undeclared siblings. |
| **M0-N5(a) contracted negative** | **Confirmed liveness** | Q03 `steel isn't plastic` remains unknown; `steel is not plastic` works. Improve a scoped whole-proposition relation, preserving contrary-explanation and atom polarity negatives. |
| **M0-N5(b) short name/pronoun unresolved** | **Confirmed liveness limitation** | Q03 M0 short-name/pronoun cases stop with no purchase. One fresh rephrase/clarification can be useful within budgets; unknown does not authorize assuming the requested fact. M0:132-149,2189-2195,2550-2567. |
| **M0-N5(c) partly unknown Pareto vector** | **Confirmed conservative over-blocking; sound optimization proposal** | Q07 and independent `grounded_partial_pareto_*` block even where known worse size+price prove the incomplete candidate cannot dominate the selected item. M0:1508-1538,1670-1674 collapse all incomplete vectors to unknown. A safe partial-vector proof can rule out a dominator; missing components or incomparable units cannot be guessed. |
| **M0-N5(d) Sonnet pin two calls** | **Observed outcome, defect claim rejected** | Q10.b stops after compile+relate because the user policy caps specialist attempts at two, including explicit pins. M0:280-297, M1:190-222 and AGENTS.md require this. Do not raise the cap or silently switch a fixed pin. A clearer cap-exhausted diagnostic is a valid observability improvement. Haiku pin succeeds. |
| **M0-N6(a) decoded approval quote absent** | **Claim of unsupported/unsafe approval rejected for supplied fixture** | Q11 actual shopper says literal “Yes.” to an exact fresh proposal. M0:2233-2235 preserves that literal authority; an absent decoded quote is not used at2256-2258. Independent actual No and nonliteral Yes with the same absent quote both block; actual literal Yes buys. Invalid model provenance may merit diagnostics/repair but does not erase independently established consent. |
| **M0-N6(b) 40s per call fails** | **Confirmed synthetic scheduling difference; performance proposal** | Q10.a M0 stops at 262 simulated seconds; M1 buys at 240. M0's finishing timeout shrinks at2023/2053, so a40-second call can legitimately time out within the finishing reserve. Q10b never exceeds300 seconds. Optimize avoidable interpretation calls/reserves only while preserving fresh evidence; this is not measured live latency or a violated sandbox timeout. |

### Limits of Q01/Q12 expected outcomes

The central neutral/restatement regressions are real, but not every printed
`OVER-BLOCK` label establishes one. Q01.B scripts “no preference” even for
“as long as it's sturdy”, “if it's cheap” and “I need it quickly”. The world has
only colour facts: durability and delivery are unproved, “cheap” is undefined,
and the scripted model drops those actual additions. Purchase is not thereby
mandatory. “Red, if possible” is an expressed soft preference rather than pure
no-preference; preserve its strength and avoid elevating it to a hard condition.
“If that's the best option” may introduce an objective; a one-item sampled search
does not prove global optimality. These are useful ambiguity tests, not automatic
buy acceptance cases. Likewise Q12's cheapest top-ten/no-total cases correctly
remain incomplete for a global optimum even with terse replies. They must not be
counted as failures caused only by the new residual ledger.

## Every M1 previous-status row in review section 4

| Row | Verdict | Evidence and boundary |
| --- | --- | --- |
| M1-1 compile vocabulary partly fixed | **Supported prompt repair; omitted-line-slots rejection correct** | M1:243-248 now documents `line_slots`, exact modes, reserved fields and optional mappings. An external row schema cannot be invented when its compiler mapping is absent. The old P51 underspecified case is unavailable; no extraction success rate follows from a scripted omission. |
| M1-2 before-cart busy loop fixed | **Partially supported** | The old consent/duty continuation is repaired and Q04 adds obey permission, but N3 now exposes a read loop in final-cost acquisition. Do not label every no-progress path fixed. |
| M1-3 Pareto fixed | **Supported for known antichain, partial-vector limit remains** | Q07 control buys `m3`; complete vectors distinguish incomparability from domination at M1:791-799,861-866. Unknown partial vectors still block, addressed below. |
| M1-4 enumeration fixed | **Supported for controlled improvements; universal claim unmeasured** | M1:811-839 has revision-local unary caching, a pure-feasibility early return and guarded bounds. Q08 seeds0-119 have no unfinished feasible cases. Exact old P35 node/4 × 10 results were not replayed because their scripts are absent. |
| M1-5 failed interpretation fixed | **Supported bounded fallback, malformed decoded relation still limited** | Q10.c one unpriced503 on interpretation falls back and buys; unknown billing suppresses further optional specialist calls. Exhausted listing interpretation is local at1064-1072. Invalid typed relation consumption outside that try is N4. |
| M1-6 natural yes/no fixed | **Supported with remaining contraction/pronoun scope** | Q03 literal/positive/is-not work, contracted/pronoun cases block. The exact P31.B is not published; no universal natural-language correctness is claimed. |
| M1-7 stale consent fixed | **Supported** | Q05 valid budget changes reselect/reapprove without reusing the refused approval. Retain final-No and unrepresented extra-condition negatives. |
| M1-8 null containers and role swap | **Supported source repair; no new extraction measurement** | M1:260-268 normalizes genuinely optional nulls. Role mapping and cap are explicit at998-1010; current shared regression tests cover optional preference routing/nulls. Q10 confirms unknown-priced replies use Haiku rather than reopening the specialist. Root owns the full baseline suite. |
| M1-9 lows partly fixed | **Supported telemetry; other old observations not all rechecked** | Q13 emits configuration telemetry with zero actions/calls. Current source catches unsupported schema patterns rather than dispatching unvalidated arguments. Old exact terminal-description/max_steps/regex fixtures are not all published round-seven cases; preserve their existing regressions, do not infer universal repair from Q13. |

## Every new M1 finding, including grouped subitems

| Finding | Verdict and class | Evidence and decision |
| --- | --- | --- |
| **M1-N1 residual ledger** | **Confirmed liveness and missed-condition safety defect** | Same Q01/Q02/Q12 boundary as M0. M1:873-900,1183-1206 persist genuine unknowns but also neutral/restated content, and omit “assuming/make sure/should”. Repair within its own journal/rules/pending design. M0's implementation or prompt must not be copied. |
| **M1-N2 strict under** | **Confirmed safety/protocol defect** | Q06.a buys exactly50; Q05.1 picks45 due to price ordering, which merely masks the defect. Existing arithmetic honors `strict` at748. Independent explicit strict/inclusive controls establish the compile/schema gap, not an absent comparison operator. |
| **M1-N3 cost acquisition read loop** | **Confirmed liveness** | Q04.A reads unchanged cart28 times, ends 38 actions; Q04c reproduces with no duty and before-buy duty. The no-progress key at1374 counts step/inference changes, so each repeated read incorrectly looks like progress. M1:1250-1272 clears quotes on mutation; acquisition must advance candidate/measurement state or stop with a precise reason. Preserve fresh permission before every required cart action. |
| **M1-N4 malformed interpretation** | **Confirmed safe-stop robustness/liveness limit, not a demonstrated wrong purchase** | Q11 one malformed `reply`/revision collection stops at 4 whereas M0 retries. Null meanings/string values reach `state.relate` outside `describe_offer`'s inference try at1072-1073 and end the episode with Python error text. No exception escapes `run_episode`. Validate shapes before mutation, repair once within model/cost/deadline limits, and quarantine a still-unknown listing rather than manufacturing evidence. |
| **M1-N5(a) contracted negatives** | **Confirmed liveness** | Q03 contraction/pronoun failures; M1 short-name positive differs from M0 and already works. Preserve that existing success in any independent rewrite. |
| **M1-N5(b) partly unknown Pareto** | **Confirmed conservative over-blocking** | Grounded partial-vector controls reproduce N5(c) without Q07's approximate-budget ambiguity. `vector`/`compare` at770-799 and competitiveness861-866 lose usable known components. A possible dominator must still block; a proved non-dominator need not. |
| **M1-N5(c) Sonnet pin** | **Defect claim rejected; diagnostic improvement accepted** | Two-attempt specialist cap and fixed-pin semantics are intentional. Do not add a fallback or allow a third call without a new user cost-policy decision. |
| **M1-N5(d) missing/non-source decoded approval quote** | **Unsafe-consent claim rejected for supplied Q11 fixture; parser robustness partially supported** | Actual exact fresh literal Yes is independent authority at1123/1126-1130. Independent actual No blocks; nonliteral Yes plus unrelated model quote blocks. Malformed unresolved collections/quote types can still merit strict diagnostics and bounded repair, but absence of a decoded quote alone does not prove fabricated consent. |
| **M1-N5(e)269s last inference** | **Observed within-budget difference, no overrun defect established** | Q10b latest end269.4 simulated seconds remains below the internal 270 and stated sandbox 300. This is one scripted scenario, not a runtime guarantee or live latency measure. Keep time reserves and consider fewer optional calls as a P2 performance proposal. |

### Additional misleading Q11 labels

Q11 labels purchases after `meanings:null`, `values:"x"` or string `member` as
`UNSAFE-BUY`. In the one-product fixture there is no hard unknown product
attribute; the actual shopper may independently confirm exact item membership
and consent. The independent malformed-member control demonstrates the path:
M0 asks a combined exact membership/30-credit approval, M1 asks exact membership
then approval. TruthfulNo blocks both; truthfulYes permits a valid purchase.
M0:1251-1290 explicitly requires boolean interpreted membership and rejects the
string. Therefore these labels do not establish that malformed model membership
was accepted. Keep robust decoding and diagnostics work separate from a claimed
unproved eligibility bypass.

## Shared proposed scoping: accepted goal, unsafe simplifications rejected

The following decisions apply to the multi pair's separate architectures:

1. **Do not limit new requirements to consent/revision questions.** A property
   answer can disclose a second hard requirement, and a declared nested shopper
   event is already authoritative. M0:1983-2008 and M1:1055-1060/1098 process those
   events. Preserve the existing refusal-event/partial-budget residual tests.
2. **Do not define semantic obligation solely by a cue list.** This review's own
   “make sure/assuming/should” counterexamples contradict its “only explicit
   condition cues” simplification. Use cues as a suspicion/repair trigger and a
   typed, source-span-backed clause representation for the actual decision.
3. **Separate neutral, fully represented, currently proved and unrepresented
   clauses.** A neutral affirmation creates no new property. A halal reminder
   maps to the active halal predicate. A new under 40 condition is still a new
   bound even if today's payable is30: retain/enforce it against later choices
   or cost changes. A fresh stock reminder uses the stock/quantity gate and is
   rechecked. Neither satisfied-at-one-step nor `conditions:[]` proves safe
   disappearance of the source clause.
4. **Give pending clauses several legitimate resolutions.** A correct typed
   predicate/bound representing the entire clause, a fresh explicit scoped
   clarification, or an explicit source-backed withdrawal may settle it.
   Generic laterYes or “go ahead” cannot erase an outstanding arrival/colour
   condition. Representing just one word in “red and delivery this week” is
   insufficient. Settlement is distinct from fresh approval of the final order.
5. **Treat question deduplication semantically.** Do not ask the identical
   unknown question repeatedly. A bounded clarifying rephrase is useful after a
   genuine unknown answer if it can acquire new information; it must not reset
   the budget or manufacture an answer.
6. **Keep exact reply authority.** A declared reply path plus actual declared
   transport metadata may unwrap safely. “Obvious” names such as `reply` or
   `sent` are not permission to discard a material sibling. Exact source quotes
   remain exact; label normalization is a separate operation.

## Concrete repair packages and acceptance gates

These are settled planned changes, not implemented work or a newly promoted
baseline. Preserve both independent candidates and their fixed policies.

| Priority / package | M0 table implementation | M1 frontier implementation | Positive and adversarial acceptance |
| --- | --- | --- | --- |
| **P0 M-A: source-clause obligations and scoped settlement** | Extend `CandidateTable`'s typed predicates/budget/pending records with complete source clause spans and represented-target linkage; reconcile pending rows after atomic transactions without clearing unrelated tails. Neutral affirmation must not enter the hard-condition table. | Use `FrontierLedger` journal, rule epochs and independently designed instruction records; settle represented clauses before frontier expansion, retain unrepresented residue through refusal recovery. Do not transplant M0 helper/prompt code. | Natural/polite/enthusiastic approvals; existing halal restatement under 3 messages; Q02 comma/dash/no-punctuation steel disclosures; typed conditional bound plus omitted delivery second sentence; all Q01 missed blue variants; factual answer disclosing another need; declared nested refusal event; new red+arrival conjunction; finalNo; genericYes cannot withdraw; explicit scoped withdrawal still requires fresh exact approval. |
| **P0 M-B: strict source budget contract** | Define/validate strict versus inclusive compiled bounds, ground operator to the full actual source clause and enforce using existing Decimal gate. Repair contradictory/missing operator extraction rather than accepting an inclusive underbound. | Independently document the same external semantic contract, normalize to its own ledger budget state, retain operator through replacements/events and all basket gates. | Initial under/below/less-than: only 50 must not buy,45 may buy; up-to/within/at-most/no-more-than may buy 50. Explicitstrict compiled positive, contradictory flag negative, decimal/unit negatives, changed bound after cart/approval and no arbitrary currency conversion. |
| **P1 M-C: final-cost acquisition as finite evidence work** | Keep a separate exact-basket comparison-measurement record and acquisition cursor in the table controller, with source price/stock/request revisions and real validity. Reconcile/measure next competitor rather than repeatedly clearing the only known quote. | Add a frontier acquisition state keyed by basket and unresolved cost work; unchanged cart reads do not count as evidence progress. Reconcile the next basket once, maintain independent work and revisit bounds. | Q04/Q04c choose `b` total 40 after measuring `a` total 55, with or without a duty, prefill, refusal and insertion stockout; no unauthorized add/remove; fees reverse listed-price order; expired quotes, changed SKU/quantity/stock/price and incomplete charge/unit data block or refresh; the selected actual cart has current applicable payable evidence and fresh approval when relevant. A cached historical amount never automatically becomes a current checkout guarantee. |
| **P1 M-D: natural facts and bounded decoding repair** | Keep pair-specific atom/NOT evidence, add scoped contraction/coreference clarification and bounded rephrase without repeating identical proposals. Preserve independent literal Yes provenance and exact wrapper coverage. | Validate deep reply/relation collection types inside the bounded inference boundary before mutating rules/journal. Retry one malformed output, account billing/cap/deadline, keep other listings usable after local exhaustion. Independently extend explained-vote semantics. | Truthful literal/is-not/isn't/short-name/pronoun facts; explanatory contrary content and missing units remain negative; one malformed reply/relate then valid recovers, persistent malformed stops boundedly; literal Yes with invalid decoded quote may remain valid, actual No/nonliteral Yes invalid quote cannot authorize; declaredmetadata succeeds, material sibling never disappears. |
| **P1 M-E: partial Pareto impossibility proof** | Retain per-criterion known/unknown values and prove a rival cannot dominate when a comparable known component is already worse; never treat whole-vectorNone as automatic domination potential. | Use independent frontier pair bounds/component masks in dominance competitiveness; select another proved-safe antichain member when possible instead of requiring every rival field. | Complete antichain/strict dominator controls; missing Hz plus worse known sizeprice cannot block all valid choices; unknown rival that could dominate stays blocking for affected candidate; unknown/incomparable units cannot establish pruning; incomplete inventory and full-frontier-without-output remain blocked. |
| **P2 M-F: evidence-driven question scheduling and reserves** | Improve observed-field ranking with current contender separation, explicit request evidence, useful question batching where schema/budget allow, and request-specific information gain. Preserve no-preference status and finishing reserve. | Rank feasible-frontier distinctions and clarification impact in its own queue; retain known short-name success and pure-feasibility early completion; avoid unnecessary model re-interpretations near deadline. | Unasked sugar controlled corpus and renamed/reordered fields, actual disclosed needs always retained, no universal claim that latent sugar can be inferred from “cola”; preserve three-message approval allowance, same-seller/shared stock/vouchers/choice/fallback proofs, large bounded oracle and slow-clock cases. Report unresolved search/proof budget truthfully. |
| **P2 M-G: diagnostics without policy relaxation** | Identify cap exhaustion, malformed compiled quote, unknown wrapper and unsupported interpretation precisely. Preserve literal provenance and record rejected model claims. | Replace Python error text with typed local/episode diagnostics; clarify Sonnet pin cap, retaining approved provider/model and strict pin semantics. | Sonnet pin at most 2 dispatches; unknown billing never permits optional specialist, Haiku pin remains usable; unsupported pin/provider zero calls+telemetry; no hidden thinking or provider/model alias. |

No package adds a new miner family or filename. Implement them independently in
the existing sources, preserving `agent.py` and `agent_v1.py`, table versus
frontier algorithms, frozen development baseline/control identities, existing
winner/review/probe bytes, approved OpenRouter roles and non-thinking behavior.
Every UTF-8 generated artifact must remain strictly below 900,000 bytes without
encoding, compression, obfuscation, dead padding or runtime wrappers.

The mandatory future completion gate is paired positive/adversarial source tests,
all current regression tests, reproducible primary/six-candidate builds from
committed inputs, generated-file parity, model/size/schema checks, baseline and
historical preservation and all 15 structural/prompt pairs. Preserve existing
valid stockout and definite-refusal recovery, no alternate order after unknown
effect, exact approval binding, and scope-aware final payables. Synthetic tests
and structural separation do not constitute live score improvement or server
acceptance. Root owns the shared current-suite/preservation/build/structure
assessment; this family note does not claim their outputs as a new independent
family measurement.

## Candidate recommendation

Keep both candidates available for the next scoped repair. The review's
provisional M0-first operational preference is reasonable, but no universal
ranking is demonstrated: M1 has fewer calls in the slow-model fixture, both have
confirmed safety/liveness work, and both match the 120-seed oracle. Do not submit
either based solely on the 2,669-test historical delivery or this scripted audit.
