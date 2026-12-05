# Independent assessment of Wesley round 7: SINGLE

Assessment and implementation plan only, 2026-12-05. No miner, test, builder,
registry or historical record was changed; no build or live inference was run.
Wesley's review remains unchanged.

## Frozen targets and method

The starting checkout is `6a94e86313a8a549b38fc6ecfea7e68468cef337`.
Both generated files are byte-identical to their corresponding implementation
sources and to the delivery reviewed at `ec62c34`:

| Target | Implementation | Bytes | SHA-256 |
|---|---|---:|---|
| S0 `miners/01_single_precision/agent.py` | `single_precision.verification_fsm.v9` | 287087 | `9ec66f82b37d14c6a7774a5337cc3f518c678833c964045bd8efcbeacc9bbce6` |
| S1 `miners/01_single_precision/agent_v1.py` | `single_precision.obligation_graph.v7` | 208566 | `86361b388d51e09e60f57b9029adca281dd49ba05e2709d5b82b383105f9823f` |

Read `AGENTS.md`, the original round-7 SINGLE review, round-6 feedback reply,
the published probes README, round-13 scripts and their imported harness and
fixtures before running them. The README's print-only description is not an
execution policy: `r13_s3` and `r13_s5` import another top-level runner and call
`with_history()`. This assessment instead loads their declarations with AST,
omits top-level runners and `with_history()`, and invokes only the two exact
current modules' `run_episode` entrypoints. The existing offline harness replaces
each module's `ProxyClient` with a scripted local model and tool world. No winner
or historical agent is executed. Historical source comparison uses `git show`
and AST parsing only.

New evidence is under [single/](single/):

- [assess_entrypoints.py](single/assess_entrypoints.py),
  [entrypoints.out](single/entrypoints.out), and
  [entrypoints.json](single/entrypoints.json): 362 actual-entrypoint episodes,
  with actions, messages, interpretation inputs and raw telemetry.
- [supplement.py](single/supplement.py), [supplement.out](single/supplement.out),
  and [supplement.json](single/supplement.json): 24 additional episodes for Q03
  and richer field-bound indifference, plus static word-set history witnesses.
- The three `initial-*-failure.err` files retain harness preparation failures;
  they occurred during declaration imports before any episode ran. Their empty
  stdout files are retained. The final two `.err` files are empty.
- [verify_evidence.py](single/verify_evidence.py),
  [verification.out](single/verification.out) and
  [verification.json](single/verification.json) verify 386 exception-free
  episodes, exact reviewed target bytes, all 130 scoped protected originals
  against their Git witnesses, and no tracked changes at verification time.

Commands run from `private/oro`:

```bash
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=1 python3 notes/wesley-six-candidate-r7-assessment/single/assess_entrypoints.py > notes/wesley-six-candidate-r7-assessment/single/entrypoints.out 2> notes/wesley-six-candidate-r7-assessment/single/entrypoints.err
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=1 python3 notes/wesley-six-candidate-r7-assessment/single/supplement.py > notes/wesley-six-candidate-r7-assessment/single/supplement.out 2> notes/wesley-six-candidate-r7-assessment/single/supplement.err
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=1 python3 notes/wesley-six-candidate-r7-assessment/single/verify_evidence.py > notes/wesley-six-candidate-r7-assessment/single/verification.out 2> notes/wesley-six-candidate-r7-assessment/single/verification.err
```

The primary run contains 144 approval, 98 requirement, 24 refusal, 40 published
money, 24 extra money, 12 property-world, 12 one-reply isolation and 8 dishonest
indifference episodes. The supplement adds 8 Q03 and 16 field-bound indifference
episodes. Total: **386** completed local episodes, all without Python exceptions.
The one-message approval diagnostic changes the scripted decoded cap to one
while retaining the original three-message source request; it demonstrates a
stricter runtime-cap limitation, not an independently compiled one-message
natural-language request.

## Decisions

The counts below are **per candidate**. S0 and S1 agree on these outcomes.

| Review claim | Decision and independently observed scope |
|---|---|
| Round-12 typed approvals now complete directly | **Confirmed current behavior:** 12/12 direct and final. Legacy format is 3/12 direct, 12/12 final. The stricter decoded one-message control also gives 12/12 typed. |
| Round-13 typed approvals are 8/12 direct, 12/12 final; legacy is 6/12 direct | **Confirmed.** Four typed replies require a withdrawal question and a fresh approval, consuming three messages. Under the stricter decoded one-message cap, only 8/12 complete. |
| Plain refusals unnecessarily open withdrawal recovery | **Confirmed liveness defect:** 5/6 use three messages; the other uses two. All six reject `w1`, then buy `w2` only after a fresh proposal and affirmative response. |
| Requirements remain blocking, including a dishonest whole-reply answer label | **Confirmed for these fixtures:** 0/12 buys in each legacy, honest and mislabelled mode; 0/13 buys under the whole-reply answer label. This is coverage evidence, not proof of universal safety. |
| Published Q03 cheapest behavior is repaired | **Confirmed current behavior:** plain buys `r03`, cheapest buys `r07`, for both `Wi-Fi 6` and `WiFi 6`, with the actual objective retained. |
| Held-out no-preference wording blocks cheapest | **Confirmed:** all four round-13 color answers fail; replacing only color by `No preference.` restores `r07`, while replacing only final approval by `Yes.` does not. This is an optional-property residual failure, not a cheapest-selector failure. |
| Optional indifference is only a closed word set | **Partially supported.** The identical 42-word subset test is a consequential bottleneck for all four round-13 texts. A separate earlier personal-state handoff also exists and accepts `I'm not picky.`; the full policy is not exclusively that set. |
| All four round-12 no-preference texts fail that word-set check | **Confirmed as a helper-only statement.** It does not imply all four fail the entrypoint. In the richer field-bound full task, `I'm not picky.` buys `r07`; the other three do not. |
| `not going over 459 PHP` fails safely at compile | **Confirmed:** zero tool steps at 458 and 459, yielding 18/20 correct published boundary cases. At 460 it also refuses to proceed. |
| Identical indifference vocabulary reduces fallback diversity | **Confirmed local commonality, qualified inference.** Both current files contain the exact same 42 words. They already had those same sets at `6a2e845` (S0 v8/S1 v6); this is not a newly introduced v9/v7 constant. Shared structure is a repair signal, not a server-integrity finding or measured performance conclusion. |
| Keep S0 | **Unresolved as a ranking claim.** The reproduced semantic failures affect both. This assessment supplies no race, practice, real-model or statistical evidence establishing a better candidate or authorizing promotion. |

## Why these outcomes follow

**Approvals and refusal recovery.** S0 `scoped_reply_handoff` at
`implementations/single_precision/agent.py:2230` and S1 `semantic_reply_edge` at
`implementations/single_precision/alternate.py:1708` admit typed local roles
through restricted positive grammatical structures. Source residual accounting
still rejects some harmless stance/action forms. The four failing typed
approvals are exactly the review's four; their raw messages are in
`entrypoints.json`. For example, `You can place the order` becomes an additional
condition despite its correctly scoped answer label. These are demonstrated
completion and message-efficiency failures, with no demonstrated wrong purchase.

S0 `proposal_refusal` at line 2224 and S1 `rejection_edge` at line 1697 miss
several plain refusal forms. Their Boolean false answer is nevertheless retained:
`I think I'll pass, thanks.` produces `w1` refusal, a question about withdrawing
`I think I'll pass`, then `May I buy ... (w2) for 70 credits?`. The yes to the
withdrawal question does not buy either item. A counterfactual shopper that
answers **No** to every later fresh purchase proposal produces **zero purchases
in all six refusal cases** for each candidate. Therefore interpreting eventual
`w2` success as misuse of withdrawal assent would be incorrect. The justified
repair removes spurious recovery while preserving the original refusal and the
fresh approval duty for a replacement.

**Optional property replies.** S0 `speech_clause_owner` at line 2418 and S1
`speech_proof` at line 1892 use the same fixed word set plus field-name tokens.
All four round-13 texts fail that set or its indifference cue. The subset check
is not the only route: S0 lines 2292–2303 and S1's corresponding personal-state
branch before line 1784 admit a field-scoped personal state. This explains the
`I'm not picky.` counterexample without changing the source. Literal word-set
rejection and complete-path rejection must remain distinct.

Adding correctly bound `kind:no_preference`, `owner` and `speech` records with
the actual field's question ID, `referent:asked_field`, `value:null` and
`residual:[]` does not cure the other seven of the eight round-12/13 texts.
The issue is semantic admission after typed binding, not merely missing metadata.

The plain P task buys `r03` after the explained Wi-Fi answer in two messages.
The cheapest P task reaches the extra color distinction; S0 spends its third
message on an `r07` proposal but still cannot buy with the retained residual;
S1 stops after two messages before requesting final permission. Changing only
color restores both. T-variant reproduces plain success and cheapest failure.
T-parent stops before asking the shopper in both modes and must not be counted
as evidence against the held-out reply. Its observation adapter provides parent
facts but no variant facts/shared-attribute guarantee, while its relation hook
also reads only variant facts. S0 `record_product` at line 1142 deliberately
requires variant-local attributes unless an actual schema guarantee establishes
shared ones. The fixture therefore does not establish an eligible exact SKU on
that path. Automatically inheriting parent facts is not an authorized remedy.

**Money.** S0 `money_operators`/`unresolved_money_comparison` at lines 2110/2131
and S1 `monetary_comparisons`/`unproved_money_relation` at lines 1504/1533 do not
recognize the complete `not going over` operator. Compilation guards at S0 line
558 and S1 line 503 retain it as unresolved. The SINGLE evidence shows neither
an active lower-bound conversion nor overspending: the demonstrated defect is
failure to recover an inclusive upper bound. Controls show `not over` and
`not above` allow equality and block 460, while `strictly under` excludes
equality. Plain `over` and `not under` remain unresolved rather than becoming
spending ceilings.

## Concrete repair plan, pending implementation scope

1. **Keep the controllers independent.** For S0, extend the FSM's source-span
   ownership ledger and explicit reply-state transitions. For S1, extend graph
   edges joining an actual source proposition to the exact field or proposal
   node. Implement separately; do not copy this 42-word set, a replacement
   grammar helper, or either controller into the alternative. Reuse behavioral
   fixtures and their independent oracles.
2. **Replace the residual semantic bottleneck locally.** In the existing
   non-thinking interpretation call, represent minimal preference/decision
   propositions and their actual arguments, polarity, source spans and runtime
   targets. Validate the represented relation to the asked field or live
   proposal, every dependency and every substantive residual. Indifference has
   no requested field value; a proposed value remains an update, and another
   requested object/action remains an independent duty. Enforce coverage through
   local ownership, not a whole-source vote. An unknown span stays unresolved
   and gets at most the existing bounded targeted clarification. Exact quote,
   question ID, `residual:[]` or another same-call claim is insufficient semantic
   proof by itself. Do not repair by adding published sentences or vocabulary.
3. **Qualify Wesley's proposed veto.** Accept removing the closed-word-set
   prerequisite. Reject treating `no_preference:true` plus absence of finite
   veto words as sufficient authority. Negation must apply to the proposition
   it actually scopes: `no preference` and `not picky` are legitimate
   indifference, not automatic vetoes. A requested value or independent duty
   must survive even under fabricated complete records. The eight current
   dishonest-indifference episodes retain charger, quantity, blue-value and
   opaque-condition tails safely; preserve those outcomes. Optional
   indifference must never supply purchase permission.
4. **Preserve refusal direction before recovery.** Bind the original false act
   to its exact rejected proposal and payable/unit context, independently of
   ancillary explanation classification. Recover only genuine unowned duties.
   Do not ask the shopper to withdraw their refusal, revive a rejected item from
   meta-assent, or reuse it as approval for the replacement. Reserve the actual
   fresh replacement approval and finishing steps.
5. **Recover complete monetary scope.** Handle `not going over` as an inclusive
   upper relation with its literal amount and unit before a shorter `over` can
   be considered. Apply the same complete-operator recovery wherever these
   controllers compile initial budgets or budget changes, preserving strictness
   booleans, quantities, quote revisions and payable freshness. Unresolved or
   conflicting lower relations remain unresolved. Do not globally strip
   negation or default every unrecognized money phrase to a ceiling.
6. **Acceptance evidence.** Exercise actual source entrypoints first, then
   committed-input builds and the full generated-artifact suite only if later
   implementation is authorized. Require direct/eventual/message counts for
   published rounds, contextual meaning-preserving variants with opposite
   polarity and new-obligation twins, field/proposal swaps, false complete
   records, and changed quantity/price/approval epochs. Include original Q03,
   explained Wi-Fi/color isolation, recorded tool shapes, 458/459/460 boundaries,
   strict/inclusive/negated/lower-bound operators and optional indifference
   without purchase authority. Use a true one-message source request for a
   future one-message contract test. Keep stock, cost, procedure, dispatch,
   thinking and finishing gates unchanged.

Wesley's broader boundary-splitting suggestion is a useful candidate mechanism,
not an accepted universal parsing rule: a comma, conjunction or dash may occur
inside an argument as well as between independent propositions. Splitting alone
does not positively classify or prove a fragment; the current SINGLE segmenter
already splits several such boundaries. Any change must demonstrate the scoped
ownership relation and preserve meaningful grouped content.

## Limits

These are scripted synthetic worlds, including synthetic router catalogs with
some recorded TF6 tool shapes. Plain-task `r03` is the published encounter result,
not a unique legal product; `r07` is the cheapest eligible item in the scripted
catalog. No full private suite or all-90 historical-probe replay was rerun for
this family assessment. The review's broader suite, cross-family metrics,
complete-corpus provenance and no-regression claims require their corresponding
root assessment evidence. Published corpora are now development evidence and
cannot certify unseen-language generalization, provider cost, latency, hidden
need detection, server acceptance or competition ranking.
