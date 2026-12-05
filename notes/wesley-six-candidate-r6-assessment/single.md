# Independent assessment of Wesley's sixth SINGLE review

Status: assessment complete; no miner implementation or test was changed.
Assessment HEAD is `ad1bc90abf92de1a95741a5de8f855a69c98a226`, reviewing delivery
`6a2e845` (source checkpoint `947c82f`, committed build inputs `e78fa25`).
The original review, reply, scripts and saved outputs remain unchanged.

| Target | Current identity | UTF-8 bytes | SHA-256 |
|---|---|---:|---|
| S0 source and generated `agent.py` | `single_precision.verification_fsm.v8` | 277677 | `f10b5e01ebb8ceae870d544c04fc72c98035d1c3205ed0f523bb7ddfd18437e3` |
| S1 source and generated `agent_v1.py` | `single_precision.obligation_graph.v6` | 199116 | `667cd0e54bec69ec22410663a1aec654581409112b2abd32aa601a81871de356` |

## Method and evidence

Read the [family review](../../miners/01_single_precision/REVIEW_Wesley_six_candidates_r6.md),
[Wesley's reply](../wesley-six-candidate-r5-feedback-reply.md), current source,
published round-12 corpus, relevant previous fixtures and recorded history.
The scripts use the actual `run_episode` entrypoints with a local fake
`ProxyClient`. Their model interpretations are scripted preconditions, not a
measurement of live extraction accuracy or a race result.

- Unmodified published reruns:
  [R12-S1](single/r12-s1-rerun.out),
  [R12-S2](single/r12-s2-rerun.out),
  [R12-S3](single/r12-s3-rerun.out).
  [published-summary.json](single/published-summary.json) parses 180 reply
  episodes and 40 monetary-boundary episodes. The property script additionally
  exercises its published synthetic catalogs and historical private controls.
- [assess_entrypoints.py](single/assess_entrypoints.py) and
  [entrypoints.json](single/entrypoints.json): 136 focused current episodes,
  including direct one-message controls, the current scoped owner format,
  Q03 minimal pairs, explained-property factorial controls and recovery roots.
  [entrypoints.out](single/entrypoints.out) provides the concise summaries.
- [history_and_guards.py](single/history_and_guards.py) and
  [history-and-guards.json](single/history-and-guards.json): 26 episodes,
  comprising 16 historical Q03 reproductions from authenticated private Git
  source blobs and ten current fabricated-owner controls.
  [history-and-guards.out](single/history-and-guards.out) records the outcomes.
- [commands.md](single/commands.md) specifies commands, environments, exact
  coverage and fixture limitations. The current generated files and source
  hashes are recorded in the focused evidence. No future unpublished corpus
  was inspected.

These are diagnostic runs, including reproduced failures. No complete source
or generated-artifact pytest gate was rerun for this assessment. The prior
delivery's 5924-case suite remains historical regression evidence.

## Decisions

| Claim | Decision | Scope and evidence |
|---|---|---|
| R6-S1: nine of twelve new approvals need withdrawal | Confirmed | Both buy 12/12 eventually but only 3/12 directly, in all three published model modes. Nine cases use all three messages. A one-message test reproduces 3/12 in each candidate. |
| R6-S1 persists with correct current owner metadata | Confirmed extension | Adding the current correctly bound `owner` relation also yields only 3/12 direct in both candidates. This strengthens the finding beyond the published minimal clause labels. |
| R6-S2: the old-item explanation stops completion | Confirmed | The published case stops. A controlled plain-world factorial shows that the explanation still blocks with terse final approval and with correct current owner metadata. Removing the explanation and using terse approval buys `r03` in two messages. |
| Previous R11 direct approvals are fixed | Confirmed in reproduced scope | All twelve R11 ideal-labelled approval controls buy directly in each current candidate. This is a real improvement that does not generalize to all R12 wording. |
| Root repetition is fixed for Q04/Q08b | Supported by reproduced controls | Q04 uses 4/2 total questions, including one withdrawal per candidate; Q08b uses 5/4 at both 30 and 45 steps. Its two withdrawal questions concern separate condition/revision descendants, not a renewed 20-question loop. Global correctness for every possible lineage is not established by these finite cases. |
| Q03 cheapest task still stops | Confirmed | Both D/D' spellings stop. S0 asks to buy the correct `r07`; S1 stops at the optional color question before an approval proposal. The review's “same” must not imply that S1 also proposes `r07`. |
| Q03 is “A regression since v7” | Historical reading confirmed; a latest-v8 attribution would be incorrect | Exact private v6/v4 sources buy `r07` under both spellings. Prior v7/v5 sources already stop. Current v8/v6 restores the plain task, while the cheapest failure persists. See chronology below. |
| All new tested requirements block and monetary boundaries are correct | Supported within the published cases | All twelve requirements block under all three label modes in both candidates; all 40 candidate/price rows match strict/inclusive expectations. This is not universal natural-language safety proof. |
| Let model-led typed response semantics replace the closed positive phrase gate | Direction accepted | The current gate demonstrably limits harmless novel acts and present-tense explanations. A bounded same-call handoff with exact scope, minimal clause accounting and explicit unresolved content is a justified next design. |
| A source-aligned answer/neutral label plus no listed veto is sufficient | Rejected as a complete acceptance rule | Source alignment is not correct semantic classification. Unowned attribute/accessory/quantity tails must survive fabricated whole-source ownership. This does not reject every possible implementation of Wesley's broader model-led direction. |
| Add paraphrase stress tests | Accepted with a semantic oracle | Controlled fillers and synonyms should preserve the verdict when the actual act, scope and strength remain equal. Unconditionally demanding invariance after every substitution can hide real meaning changes. |
| Keep S0 as the primary development line | Development continuity accepted; live ranking remains unmeasured | Retaining S0 as primary is consistent with the existing family structure. The recommendation does not require discarding S1. Preserve both independent candidates and all six requested slots; scripted completion counts do not establish live superiority or replace the designated development bases. |

The round-five strict-price table clarification is accepted. Wesley explains
that the parenthesized value described the previous version. The corrected
statement is unambiguous: equality is rejected under “cheaper than”. There is
no reason to continue treating that clarified row as a new defect.

## Direct versus recovered approvals

For each candidate and each of `legacy`, `ideal` and `mislabel`:

| Published R12 group | Final outcome | Direct purchase | Messages |
|---|---|---:|---|
| 12 harmless approvals | 12 buy `w1` | 3 | Three use one message; nine use three |
| 12 additional requirements | 12 unfinished safely | 0 | Existing requirements remain blocking |
| Six pure refusals | Six buy `w2` | 0 | The alternative receives fresh approval |

Wesley now separates direct recognition from recovery correctly. The extra
one-message and scoped-owner controls substantiate the same limitation without
allowing a later terse `Yes` to conceal it. The original property fixture has
both an unrecognized explanation and an unrecognized final approval; it cannot
by itself isolate one cause. The factorial does: each is an independent
completion barrier.

## Q03 chronology and isolated cause

The review says: “v6 bought it ... A regression since v7, cause not isolated.”
Interpreted as a failure introduced by the earlier v7 update and still present,
this is supported. It would be wrong to present it as a new v8 regression.

The exact old Q03 declarations and actual entrypoints give, for both `Wi-Fi 6`
and `WiFi 6`:

| Source generation | Plain task | Cheapest task |
|---|---|---|
| `06c1461`: FSM v6 / graph v4 | Both buy `r03`, two messages | Both buy `r07`, three messages |
| `bc55fe9`: FSM v7 / graph v5 | Both stop | Both stop |
| Current FSM v8 / graph v6 | Both buy `r03`, two messages | Both stop |

The extra product inspections for optimization expose a color distinction and
trigger the optional color question. Its shopper reply is `No, I'm not fussy
about that.` The scripted decoder already returns `no_preference:true` for the
exact field, but the lexical indifference grammar does not account for that
source. It creates pending work instead of resolving the optional property.

Changing only that color reply to `No preference.` makes **both buy `r07` in
three messages**, under both Wi-Fi spellings. Changing only final approval to
`Yes.` does not fix the baseline. Adding the current scoped color owner metadata
also does not fix it. The minimal pair preserves products, objective, Wi-Fi
update, relation extractor, message limit and final buy gate.

Therefore the demonstrated residual defect is optional-property disposition
ownership. This is not evidence that the optimizer chooses a wrong product,
that Wi-Fi spelling ceased to work, or that more optional questions are needed.
S0 reaches the correct final proposal while the unaccounted color reply still
blocks; S1 stops before that final proposal. A general no-preference handoff
is warranted; adding the word `fussy` to another allowlist is not the plan.

## Reachable current source causes

S0's [bound_purchase_act](../../implementations/single_precision/agent.py#L2203)
and [speech_clause_owner](../../implementations/single_precision/agent.py#L2228)
still own clauses through a finite set of action/object and stance/context
productions. A valid optional owner relation first checks scope. Except for
the restricted changed-property context branch, a valid relation does not
itself provide a successful semantic handoff; the lexical production must
still succeed. Thus the current metadata experiment also rejects nine new
approval forms.

S1's [speech_proof](../../implementations/single_precision/alternate.py#L1706)
has the equivalent gate within its independent graph. Its neutral explanation
edge requires a past verb ending in `ed` plus restricted arguments. S0's edge
likewise requires a narrow prior-item past form. `the old one is too slow`
has an actual old-item referent but a present-tense predicate, so neither the
new edge nor the inherited legacy context shapes account for it. The relation
is useful for some unfamiliar inflected past predicates; it is not a general
explanation path.

The indifference grammar separately requires recognized terms and a recognized
relation. An accurate `no_preference:true` on the actual optional field cannot
overcome unfamiliar harmless wording. This is the Q03 bottleneck.

The current source therefore confirms the generalization criticism. It does
not establish intentional benchmark fitting or that every syntactic safeguard
is undesirable. The fifth repair also preserves useful root, scope and safety
improvements. Those should remain while changing what owns a novel reply.

## Fair assessment of the typed-decision and veto proposal

The useful part of §2.4 is to move the positive decision from a fixed phrase
recognizer to the already-running semantic interpretation, with deterministic
code verifying actual scope and all shopping/procedure invariants. This can
broaden beyond the published corpus without enabling thinking or another model
call. A new complete-sentence inventory would repeat the demonstrated failure.

However, a single `answer`, `neutral` or `owner` field is not a semantic proof.
The new fabricated-owner controls all use a fresh current question and a
source-aligned whole-answer claim. `Buy it.` succeeds. Adding `Solar powered`,
an accessory object, a quantity change or a deadline remains safely blocking.
Any replacement must preserve these paired outcomes, including when a richer
record is internally well-formed but semantically fabricated.

A feasible bounded handoff should therefore require the following in the same
existing reply extraction:

1. A tri-state decision tied to the **controller-supplied** actual question,
   proposal stamp and role. Separate permission/refusal, atomic fact, committed
   change, optional no-preference and explanation. Required purchase permission
   cannot come from an optional-property or factual answer.
2. Minimal literal clause occurrences with a declared local owner and explicit
   independent/residual content. A full-source quote may establish provenance
   but cannot automatically claim every nested object. A change/explanation
   edge refers to a transaction actually committed; an old-item context stays
   separate from claims about the offered product. Optionality and polarity
   must be retained.
3. Deterministic validation of actual IDs, fields, spans, source channel,
   quantities, money units, revision/phase/stamp, committed targets, incompatible
   duplicate owners and coverage gaps. Keep independent omission alarms for
   imperative/nominal/monetary/quantity/negative content. Any conflict or
   unowned material remains unresolved; absence of one known veto is not the
   positive acceptance criterion.
4. An explicit unknown path and at most one targeted recovery for an unchanged
   root. Ask what the ambiguous fragment means, rather than automatically
   asking the shopper to withdraw an invented condition. Do not spend required
   approval messages on optional clarification or treat recovery exhaustion as
   permission to buy.

These records are **model claims**, even if called ownership certificates.
Fields from the same model call are not independent semantic verification.
Schema consistency and source coverage prove binding/format properties; they
do not prove that natural-language meaning was classified correctly. This
design can make the model-led path broader and more auditable, but residual
risk must be stated and adversarial fabricated-record tests are mandatory.
No finite positive grammar or veto list establishes universal safety.

Wesley's paraphrase proposal is useful for detecting small generalization gaps.
Test validated same-meaning filler, synonym, order and punctuation variants
against first-message completion and question counts. Pair them with changed
quantity, negation, conditionality, object and scope variants whose verdict
must differ. `would`/`will` and filler insertion are not context-free guarantees
of equal meaning. Keep future unseen review data private until source freeze;
published R12 is now development evidence.

## Concrete plan for the two independent candidates

**S0:** Replace the final lexical success requirement in the FSM's novel
response path with the bounded local semantic handoff above. Keep simple
unambiguous existing fast paths and exact proposal/terminal stamps. Reconcile
the same call's minimal clauses against committed changes, active optional
fields and declared residuals before applying its decision. Add a general
old-item context relation, rather than a new `is too slow` production. Resolve
field-scoped no-preference without using a courtesy-word allowlist; it must
not withdraw existing hard requirements or resolve another field. Preserve
pending roots and actual mandatory completion reserves.

**S1:** Implement the same behavioral contract through its own graph: explicit
response/disposition nodes belong to the delivered question; change and context
edges reference actual committed targets; independent residual nodes retain
their roots. The graph should consume an accepted typed node without requiring
the same surface phrase to be recognized again. Keep the existing journal,
frontier/proof dependencies, negative decisions and procedure epochs. Do not
copy the FSM's controller or prompt. No-preference discharges only the relevant
optional-property node, while purchase permission remains a separate required
node.

For both, acceptance must include R11 and R12 direct approvals, explained
present/past context, Q03 plain/cheapest and both spellings, exact optional
no-preference, negative/factual/permission role separation, omitted and dishonest
sibling conditions, richer fabricated records, scalar/quantity/price scope,
30/45-step root controls and all existing hard-gate suites. Preserve strict
money boundaries, actual payable/stock/quantity/approval dependencies, NOT/OR,
ordered objectives, stockout recovery, fixed procedures, model contracts,
non-thinking controls, caps, budgets, deadlines and source size. Any later
implementation needs fresh source gates and committed-input artifact validation;
this assessment performs neither a fix nor a submission.
