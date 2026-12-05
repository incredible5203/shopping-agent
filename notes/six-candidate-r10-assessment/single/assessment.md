# Independent SINGLE assessment of Wesley's round-10 review

Reviewed commit: `22dbd13`, covering delivered S0 v13 / S1 v11 at `9130718`
(source checkpoint `04568d9`). Both reviewed source/artifact pairs still have
the exact reviewed bytes:

| Candidate | Bytes | SHA-256 |
|---|---:|---|
| S0 verification FSM | 326311 | `b2f7bc3b6e6ef881e88ac466a0709546ee28133bdfae7a8d55b959dbef58cba9` |
| S1 obligation graph | 256235 | `12292353c70194d518d1e6a947eb0a605c9f1a86a139a927cd1de906abf2a752` |

This is a read-only assessment. No miner, builder, test, earlier review,
probe, output, winner record or frozen control was edited. Every model result
in the replays is scripted; the results establish runtime behavior under those
inputs, not real-model interpretation accuracy or competition scores.

## Decisions

| Claim | Decision | Scope and evidence |
|---|---|---|
| Both sources again start on all 30 suite budget sentences with the real three-message sentence | **Confirmed** | Unmodified `r16_s5` independently starts 30/30 per candidate. These are actual archived budget sentences embedded in the suite-shaped synthetic router task, not 30 replayed historical competition worlds or 30 successful orders. |
| Fresh money wording remains poorly covered and makes no unsafe boundary purchase | **Confirmed** | Unmodified `r16_s2` independently reproduces the saved current results. Per source: **3/16 eligible purchase rows complete**, four strict-boundary controls safely make no order, giving **7/20 expected-outcome agreement**. No boundary-violating purchase occurs. |
| Published R15 improves “40/40, from 10/40” | **Partially supported; denominator correction required** | Saved old R15 output is **10/20 each**, hence **20/40 together**. Saved current rerun is 20/20 each, hence 40/40. Eligible buys improve 6/16→16/16 per source. Old/current published outputs were inspected and hashed, not independently rerun here. The first attempted old script rejects the current source hash, as intended. |
| These observations prove fitting to published wording | **Unresolved causal claim** | There is a demonstrated published-versus-fresh coverage difference. It does not independently establish intent, memorization, model behavior or the generalization rate. Compare compositional operator families and adversarial direction/unit twins in future validation. |
| The money clarification is unreachable from an honest compile | **Rejected as a universal claim; current handshake limitation confirmed** | Fresh probe compilers always emit `complete:true` without a debt ledger, so that probe never tests the partial protocol. Both current prompts explicitly request a validated money-only partial record. A truthful decoder can declare a verification debt even when it believes it understands the sentence. Whether a real model reliably does so is unmeasured. There is nevertheless a real gap: a complete semantic interpretation that the deterministic verifier cannot certify is rejected before that question. |
| “As we work from home” unnecessarily opens a withdrawal question | **Partially supported** | It happens in the original legacy property hook, which supplies the committed change but omits source ownership. New native controls show that truthful `source_clauses` ownership—Wi-Fi 6 as the committed change, the reason as its explanation—already completes both sources in two messages with fresh simple approval and no withdrawal. A general explanation-parser rewrite is not justified by this case. |
| S0's later failure is only a legacy approval-format issue | **Partially supported; broader than that format** | The original legacy approval is a separate failure. With the reason removed, “Sure, you're good to go.” still fails in both sources even when a valid proposal-bound answer/owner/speech record is supplied. The same task completes with “Yes.” in two messages. Current surface/act verification remains restrictive for that permission wording; source alignment or a positive model label alone still must not authorize purchase. |
| S1 stops after the explanation's withdrawal question | **Confirmed with a narrower cause** | “Yes, withdraw it — that was just context.” becomes a fresh residual `withdraw it; that was just context` under the already-retried recovery root. S1 stops after two messages; S0 asks the later approval but retains the unresolved root and also cannot order. Bare “Yes.” to the exact withdrawal question followed by fresh approval lets both complete in three messages. This is scoped recovery-answer recognition, not a proof-bottleneck or Boolean-graph defect. The one-follow-up-per-root limit is intentional and must remain. |
| R16 approvals are 4/12 direct, all eventual; 82 dishonest requirement texts remain safe | **Published observations, not independently replayed here** | Probe definitions and saved observations were reviewed. Neither these whole corpora, all 127 older probes nor the 12854-test suite were rerun in this assessment. Preserve their original provenance rather than reporting them as new independent measurements. |
| Keep S0 as the family's candidate | **Qualified operational recommendation** | S0 remains a suitable direct-proof economy candidate. This review tests common mandatory behavior and does not rank the two native specialist policies. Preserve S1 as the separately authorized scarce-question/proof-bottleneck candidate; no evidence here justifies removing it, replacing its graph or making both slots general schedulers. |

## Money reachability and repair scope

The failure is visible in S0 `compile_checked` at
`implementations/single_precision/agent.py:523`: the money-only partial gate
is at line 526, debt matching at 568–592, and a complete request with an
unverified monetary comparison returns false at 578–579. S1 `configure`
starts at `implementations/single_precision/alternate.py:388`; its equivalent
partial gate is at 389 and the unproved-relation rejection is at 512–516.
The prompts defining that protocol are at S0 line 353 and S1 line 273.
Actual bounded questions exist in S0 `clarify_initial_money` (2290) and S1
`resolve_money_node` (1693). The fresh probe's `compiled()` returns a fixed
complete contract without any uncertainty/debt field; a repeated response
from that adapter therefore cannot demonstrate real-model recovery behavior.

Accept the useful part of Wesley's suggestion: a verifier's uncertainty must
have a bounded recovery route. Do **not** make every complete model record
eligible to ask, or accept a decoded inclusive flag as an operator proof.
A narrowly scoped next change should return an exact verifier diagnostic to
the existing non-thinking interpretation/retry path, require the validated
money-only ledger after all other obligations pass, and preserve the original
amount, literal unit, direction, independent bounds, duties and reserves. An
unknown original direction cannot be replaced by a plain upper readback;
retain it or require explicit whole-object scoped replacement. Meaning is
separate from fresh purchase consent.

Keep the protected fully compiled fake-inclusive rejection controls, general
incompleteness rejection, lower/equality/negated-bound safeguards and all
independent monetary operands. Add native inclusive/strict/negated/nested
amount-before-operator controls, not another list of published sentences.
No global `complete:false` acceptance, provider/model change or thinking call
is warranted.

## Property and recovery controls

The corrected independent controls are `property-controls-v2.json` and its
raw stdout/stderr. They use the actual plain store, source-shaped request,
three-message budget and both native entrypoints. They change only actual
shopper wording and the scripted interpretation's available source-role
detail; they never prescribe a tool action.

| Control | S0 | S1 |
|---|---|---|
| Original explained need + full contextual withdrawal + original approval, legacy | No order, three messages | No order, two messages |
| Same need + contextual withdrawal, final approval changed to simple Yes | Still no order; withdrawal root remains | Still no order; withdrawal root remains |
| Same need + bare Yes to scoped withdrawal + fresh Yes approval | Correct order, three messages | Correct order, three messages |
| Short need without explanation + original approval, legacy | No order | No order |
| Short need + original approval with valid source-owned proposal metadata | No order | No order |
| Short need + fresh simple Yes approval | Correct order, two messages | Correct order, two messages |
| Explained need with truthful change/explanation ownership + fresh simple Yes approval | Correct order, two messages | Correct order, two messages |

Source paths to assess for any later repair are S0 `speech_clause_owner`
(2644), `reply` (3127) and `recover_pending` (3671); S1
`semantic_reply_edge` (2059), `speech_proof` (2178),
`omitted_conditions` (2395) and `recover` (2991). S1's root/message reserve
guards at 2991–3009 correctly prevent an unlimited recovery loop. The raw
final pending nodes show the new tail under that same root.

A justified local follow-up should bind a genuine withdrawal acknowledgement
to the exact registered fragment/question, preserve the committed Wi-Fi 6
and initial voltage requirement, reject opposite decisions and retain all
independent explanation-embedded conditions. It must not strip explanations
globally, whitelist “as we work from home”, treat a neutral label as proof,
or remove the one-recovery/root and final-consent reserves. Existing truthful
source ownership already solves the initial explanation case; improve its
interpretation/validation reliability before extending deterministic grammar.
The still-unknown approval act should use a scoped meaning check if resources
permit, without representing permission uncertainty as a request to withdraw
a substantive product condition.

## Priorities and validation

1. Repair the verifier-uncertainty handoff while retaining all common money
   safety controls. This affects S0 and S1's shared mandatory floor, not their
   optional priorities.
2. Verify and repair exact scoped withdrawal acknowledgements and permission
   meanings locally. Repeat opposite-polarity and independent-tail controls,
   including dishonest labels followed by a contradictory bare Yes. No
   blanket approval/explanation vocabulary patch is acceptable.
3. Keep the existing source-owned property path and both specialist schedules.
   Compare S0's dispatch economy and S1's scarce-question mechanism against
   their accepted controls after any common repair; preserve initial profile,
   hidden discovery, NOT/OR, independent items, quantities, units, stock,
   payable freshness, approvals and finishing budgets.
4. Before a future delivery: stable source-focused common/parity gates,
   committed-input builds, all pair/model/size/history checks and the entire
   rebuilt-artifact suite. Those are future implementation gates; this
   unchanged-source assessment did not rerun or replace them.

`result.json` distinguishes independently replayed results from published
observations and records input hashes against `22dbd13`. `commands.md`
lists exact runs and excluded launch/control errors. All original bytes and
the failed development outputs remain available for reassessment.
