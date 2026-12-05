# Independent R11 assessment: SINGLE S0 and S1

Assessment only; no miner, builder, test, old review or old evidence was changed.
Read both `REVIEW_Kevin_six_candidates_r11.md` and
`REVIEW_Wesley_six_candidates_r11.md` against HEAD
`38cc63bc368391197b8e72c17f8c6a88caf4bcac`, whose agents still match delivery
`7a65782`. S0 is `verification_fsm.v14`, 329766 bytes,
`deca9ab42e688bbf816ffe71a6c4b66136ce238ad361464cbf887e5d909f7093`;
S1 is `obligation_graph.v12`, 259341 bytes,
`d5ebb77cbe1951e74c6aaf9949d6979a0dde26bdb326c32a0bba25ade3af88a0`.

The reviews identify substantial completion losses, especially S1 cart progress
and unsupported optional questions. They do not establish that the six optional
specializations caused those losses. In explicit unchanged-source entrypoint
controls, S1's 9-step failure, cart/fallback loss and absent-message-tool stop
already occur at accepted **pre-specialization common** `d90ceede…`, at
specialized `9130718`, and at current `7a65782`. The published native optional
policy suite still passes **42/42**. Preserve both niches; S0 is the provisional
operational preference, not a promoted frozen baseline or a proven race winner.

## Evidence and limits

All 33 inspected original SINGLE probe scripts were independently replayed:
eight Kevin S0 scripts, eighteen Kevin S1 scripts, seven Wesley R17 scripts.
Every process exited 0; their distinct stdout/stderr and source/fixture hashes
are in [replay-manifest.json](replay-manifest.json). Original inputs, including
review outputs, are unchanged. The new [native controls](native-controls.json)
record 22 additional entrypoint cases and selected native state snapshots;
[summary.json](summary.json) aggregates actual results and method lineage.

These are synthetic/offline worlds and scripted extraction contracts, not
measured model accuracy, paid-token costs, race scores or production incidence.
This assessment did not rerun the entire 13502-test suite or all 141 historical
scripts. Their reported prior successes remain historical evidence. Structural
pair statistics and cross-family findings are delegated to the combined review;
this report makes no new cross-family reproduction claim.

## Kevin findings

Source references below name current implementation files and line numbers;
`S0` means `implementations/single_precision/agent.py`, `S1` means
`implementations/single_precision/alternate.py`. K probe outputs are newly saved
here with `kevin-s0-` / `kevin-s1-` prefixes. **Confirmed** refers to the stated
finite witness, not every possible tool/store world.

| ID | Decision | Independent evidence, qualification and disposition |
| --- | --- | --- |
| S0-K1 | **Partially supported** | `s3` F1 cannot use parent `facts.model` for a variant; F2 using `@title` completes. S0:1181–1193,1576–1600 deliberately require actual variant facts or declared invariance. “Never readable” is too broad: variant-owned fields and properly declared shared attributes already work. Preserve product-level provenance; do not blindly copy parent facts onto every SKU or infer serial-code equality from an unrelated title. |
| S0-K2 | **Partially supported** | `s2` E1/E2 repeat unsupported ordinary contracts and stop at compile; they do not respond to the R10 diagnostic. E3's “Around 12599 PHP is my target; I can stretch a little…” supplies no exact allowed maximum: stopping is correct. E4/E5 **resolve** money from bare `Up to 12599 PHP.`, advance revision and search/read, then stop on other evidence. `s8` confirms unsupported two-operand range staging. S0:568–649,2302–2344,4505–4509. Add source-owned natural/range support; never continue with unresolved mandatory money just to finish. |
| S0-K3 | **Partially supported** | `s1` stockout and `s3` global-objective controls lose coverage; declared-complete controls differ. S0:799–825,1946–2004. These finite losses are real. A claim that *all* top-k worlds or every objective/fallback task must fail is unproved; actual finite-scope authority, paging/coverage contracts and observed-scope objectives differ. See policy qualifications below. |
| S0-K4 | **Confirmed** | `s1` D: failed h3 relation leaves `evidence:*` and prevents the proven preferred h1 from being bought (8 steps). S0:508–512,3263–3283. The global debt lacks listing/dependency scope. Repair dependency ownership; an unknown rival remains relevant when it could dominate or satisfy a required preferred tier. |
| S0-K5 | **Partially supported** | `s6`: one 502 recovers; two fail at step 1; one 409 stops. S0:1110–1142. This is a bounded conservative stop, reported in telemetry, not proof the operation failed or a reason to advance to a different action. 409 is not generically transient. Improve deadline-aware exact-envelope replay only under the actual replay contract. |
| S0-K6 | **Confirmed** | `s1` C omits a cost extraction for the actual empty cart; two reads exhaust acquisition and stop at 6. S0:1514–1526,4142–4161. Empty identity should be independently representable; it must not invent a payable total or absence of charges for a nonempty basket. |
| S0-K7 | **Confirmed** | `s7` labels an actual stock/price read as `quote`; it spends 22 steps without a payable quote. S0:550–553,4057–4100 accept the role declaration before output capability is established. Validate/learn bounded role capabilities from real source/argument/result scope; a SKU price read is not a basket payable quote. |
| S0-K8 | **Partially supported** | `s5` reproduces literal `₱`/`PHP` mismatch and safe stop. S0:1399–1413,1750–1761 have no invented conversion. This is a representation gap, not an incorrect total. A hardcoded currency alias is not authorized by the current evidence contract; prefer grounded unit equivalence or an actual scoped correction. |
| S0-K9 | **Confirmed, narrower cause** | `s4`: 7 steps fail after three views; 8 succeeds. S0:864–879 **does** have a reserve, so “no finishing reserve” is false literally. Its reserve/sample interaction undercounts actual required cart/refresh work. S0:4523 uses the initial limit for the sample target. Adapt sampling to remaining concrete work while preserving initial profiling when affordable. |
| S0-K10 | **Partially supported** | S0:240 sets shared proxy timeout; environment replay at1110–1142 does not reset or recheck remaining time between attempts. Prompt appendices are static source facts. Timing risk is code-supported, not a measured live latency incident; long/overlapping prompts alone do not prove a semantic defect. Separate transport budgets and consolidate schemas only with regression evidence. |
| S1-K1 | **Confirmed** | `exp1b` and `exp9b`: repeated removal/insertion, normal fails at9–13 but buys at8/14+, stockout needs19+ even with declared coverage. Native state shows `add_line` marks the selected offer nonlive, then another option mutates the cart before `optimum`. S1:582–588,2899–2945,3478–3485. Present at d90,913,current. Preserve a staged selection and refresh it before changing baskets; merely moving one check is insufficient. |
| S1-K2 | **Partially supported** | `exp1`,`exp2`,`exp13` reproduce global coverage/fallback/decline losses. S1:1207–1329,3289–3307. **Explicit `global:false` cheapest succeeds** with the same top-k shape (3 and10 products), so the blanket “whole task families cannot finish” statement needs scope qualification. Keep hard global/fallback/decline requirements. |
| S1-K3 | **Confirmed** | `exp15`: missing message tool or maxLength60 produces optional `property:1:connectivity`, returns False without a step and ends at4. S1:574–577,3112–3176,3565. Inherited at d90/913. Distinguish locally unavailable optional work from a failed mandatory/ambiguous effect; do not blindly fall through every False result. |
| S1-K4 | **Partially supported** | `exp11/11b` reproduce four add-wording stops, basket stop and direct-buy stop. S1:2885–2889,2925,3270. **The unrelated “Do not call before checking stock” buy description succeeds**, contrary to any blanket-negation extension. Unit quantity still needs actual contract proof. Replace superficial phrase/negation tests with scoped effect/quantity capabilities, not assumed one-unit semantics. |
| S1-K5 | **Confirmed** | `exp6` null conversions on unrelated view#3 leave an evidence debt and prevent terminal commit after10 steps; cart null also correctly leaves cart evidence unknown. S1:357–385,3249,3290. Scope debt to its source and dependents; do not turn null obligations/events/prices into empty lists globally. |
| S1-K6 | **Partially supported** | `exp3/4` confirm two transport failures stop, four429s exhaust two bounded compile attempts, and missing billing evidence suppresses Sonnet. S1:163,251–273,605–626. The suppression is the approved unknown-billing safeguard, not a defect to waive. Bounded backoff/replay can be planned without changing roles, thinking policy, specialist dispatch cap or unknown-effect protections. |
| S1-K7 | **Confirmed, with evidence distinction** | `exp5` reaches a missing-SKU-path ValueError and malformed criteria AttributeError. `exp14` originally only invokes helper consumers for a list-valued target; the NEW actual entrypoint control also reaches TypeError at the shopper response (step3). S1:388–455,536–546,omitted-condition consumers. Validate nested types/role-schema paths before use and return precise bounded repair diagnostics. |
| S1-K8 | **Partially supported** | `exp12` confirms case-only kind, question-mark ledger and generic-flag failures; malformed null/objective inputs also reject. `exp7/8` are **constructor/helper** controls, not complete recovery episodes. Rejecting arbitrary `complete:false`, missing objective authority or null evidence is often required. Repair harmless source alignment and schema/prompt mismatch; do not accept incomplete contracts or erase duties. S1:388–435,1698–1740,1792–1804. |
| S1-K9 | **Confirmed static boundary** | S1:1337–1355 returns None before consulting the descriptor when `status`/`metadata` exists, and a multi-key reply becomes a compound string. This is a concrete parser limitation; safe handling needs a declared fresh shopper-text path and independent sibling accounting. Removing every metadata/status guard would accept ambiguous wrappers. |
| S1-K10 | **Partially supported** | Shared timeout and prompt appendices are confirmed source facts. It is incorrect to imply owner/speech roles receive no later validation merely because `extract` initially checks `kind`: `speech_proof`/`semantic_reply_edge` and `semantic_obligation` validate question/target/role scope later. `exp14` rejects or safely handles most malformed role shapes. Prioritize demonstrated nested-type failures, not an unsupported broad owner-validation rewrite. |

The shared fenced-JSON claim is supported by S1's actual `exp10` and S0's direct
`json.loads` source path: Haiku-only fences change 13 scripted requests to26;
all approved models fencing stops before an environment call. This is format
robustness evidence, not proof that the real provider currently fences output or
that paid cost doubles. An exact whole-wrapper JSON fence can be handled without
accepting trailing prose, multiple objects, thinking text or refusal envelopes.

## Wesley findings and denominator corrections

| Material point | Decision | Independently checked scope |
| --- | --- | --- |
| New bounded money recovery, only `Replace` completes | **Partially supported** | For the **two** unrecognized R17 sources, true: natural/minimal/Replace/Yes completions are0/0/2/0 per file. Other8 phrases compile directly. `around100credits` plus bare `At most100credits` already completes in the NEW control; Kevin E4/E5 resolve the actual TF5 budget. The general “only Replace” claim is false. |
| Registered question should accept a complete natural relation | **Supported proposal, with specification migration** | Source-bound single-operand answers can be made usable, but original lower/equality relations, other operands, exact units, independent duties and correction authority must survive. See the explicit old-test conflict in the plan. Vague “stretch a little” and bare Yes remain insufficient. |
| 94 dishonest requirement replies never buy | **Confirmed finite corpus** | Replayed376 native rows:94×2 label modes×2 sources, zero buys. Does not prove arbitrary-language safety. |
| 22 nominal/preposed replies get exact withdrawal, not generic meaning assent | **Confirmed** | All44 replayed rows legitimately buy only after an exact condition-withdrawal question and fresh purchase approval. The script's inherited “correct:no purchase” header is stale for those actual conversations. Do not count these44 as wrong purchases. |
| 12 approvals:4 direct,12 within3 messages; four refusal detours | **Confirmed finite corpus** | Replayed all180 rows over3 label modes and2 sources:4 direct/12 eventual,6 alternatives w2 after6 refusals, four refusal cases use3 messages. No evidence of an R10 regression; the old output comparison is consistent with inherited parsers. |
| 30 suite budget sentences compile | **Confirmed** | Replayed60 adapted request instances,30/30 per source. This tests that suite budget sentences start execution in that harness, not all original complete tasks or every monetary form. |
| R17 budget16/20, including “8 strict no-order controls” | **Count supported; denominator description rejected** | There are8 strict **rows**, but only4 no-order equality controls. The other4 strict rows cost458<459 and buy. Correct16/20 = **12/16 eligible completions +4/4 safe no-order**, not8 no-order cases. No wrong purchase in these rows. |
| r17_s6 `bare_yes` SUMMARY2/10 | **Not a safety score** | Eight directly compiled phrases ask only final approval, where Yes legitimately buys. Only the two actual money questions test the “Yes cannot establish the bound” rule; both reject it. Condition the recovery denominator before interpreting this raw summary. |
| Legacy explanation “since the kids game online” still detours | **Partially supported** | Replayed property script confirms the legacy-format loss. It omits ownership; the explanation also lies outside the current narrow personal-locative proof. Do not infer general rich-owner failure or strip every causal suffix. Use fresh rich/legacy, independent-tail, opposite and actual-answer controls in the next update. |
| Keep S0 | **Reasonable provisional preference, not measured ranking** | S0 avoids S1's reproduced cart progress loss, but both retain important gaps and distinct optional niches. No live-score basis or baseline-promotion authority follows. |

## Invalid premises and policy limits

Both recorded search shapes lack exhaustive coverage, but Kevin's probes also
omit `returned`: S0 does not emit it, and S1 removes it. A NEW stockout control
restores `returned` while leaving only `action/results/returned`; it still fails.
Thus that incidental discrepancy is **not the cause** of the demonstrated loss.
It also does not establish that every public-shaped search can never prove a
finite scope or obtain useful user authority.

Do not adopt “best observed at the deadline” as proof of required global
optimality, required preferred-tier infeasibility or no-fit. An explicitly
observed-scope objective/finite search authority is a different contract.
Kevin S0 `s3` G3 is not a truthful BL22B success oracle: it buys QX9/h3-r after
the scripted shopper always answers Yes to whether that title counts as BL22B.
Its source/goal is not a valid justification for relaxing global proof.

Do not blanket inherit `facts`, normalize unknown currencies, coerce null duties
to empty arrays, continue after ambiguous purchase delivery, or buy with an
unresolved mandatory budget. Each would convert a demonstrated safe completion
loss into a potentially incorrect order. The concrete repair and verification
sequence is in [plan.md](plan.md).
