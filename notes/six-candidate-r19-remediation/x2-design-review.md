# Independent review of the X2 design (R19)

**Reviewed document:** [`notes/six-candidate-r19-x2-design.md`](../six-candidate-r19-x2-design.md),
87,561 bytes, 1,425 lines, SHA-256
`65cb2c64f20108b6c5f51d2528f163fecf8089608746b1eceb1143fe689a906c` (checked
at the start and the end of this review). **Date:** December 8, 2026.

**Reviewer.** An independent design reviewer. I did not write the design. This
review changes no source, test, harness, builder or the design itself. It made
no paid call, used no network and executed no archived winner. The only
programs run were read-only analyses of committed records and of the R16
harness worlds (appendix A).

**Read against:**

- the [R19 plan](../six-candidate-r19-update-plan.md), sections 0, 2, 3, 4.3,
  5, 6, 7 and 8;
- AGENTS.md, "Standing build instructions" and "X-family focus, child agents
  and hotkeys", plus the standing rules the plan carries (R11-R17 sections);
- the [R18 plan](../six-candidate-r18-update-plan.md), sections 1, 3, 5, 6
  and 9;
- the [R19 proposal](../six-candidate-r19-proposal.md), the
  [R18 paid evaluation](../submissions/r18-paid-eval-2026-12-08/README.md) and
  the R19 baseline paid run
  ([run1-baseline](../submissions/r19-paid-eval-2026-12-08/run1-baseline/):
  X0 v24 5/30, X1 v21 0/30, 0 wrong orders, $2.79);
- the structure of X0 (`implementations/mixed_adaptive/agent.py`), X1
  (`alternate.py`), the fork (`forks/venus/dist/agent.py`) and the frozen M1
  (`implementations/multi_optimizer/alternate.py`, ideas source only);
- the R19 tooling: `precheck.py`, `tests/r19_real_replay.py`,
  `tests/r19_mixed_worlds.py`, their tests, `paid_eval.py`, `mixed_paid.py`,
  `prepare_six_miners.py`, `prepare_miners.py` and `candidate_structure.py`.

## Verdict

**Approve with required changes.**

The design meets the plan's central intent. X2 is a frontier-centred event
loop in which code chooses every action and models only read text into typed
facts. That is genuinely distinct from X0's planner-guard loop, X1's
one-call-per-step menu and the fork's tool-calling actor. Its answers to the
measured causes are structural rather than local patches:

- the interface map and the Charter-owned facts are removed from the Brief;
- `named_as` replaces the free `kind` label;
- the D1 route is built in;
- code builds every question;
- there is no actor that can stall.

Its factual claims about the siblings, M1 and the tooling are accurate where
I checked them (appendix A).

Eleven required changes follow:

- six close safety or backstop gaps: R1, R3, R4, R5, R7 and R8;
- one makes the cost bound true by construction and removes a dead path: R6;
- one fixes an internal contradiction that would guarantee a stop on a public
  goal: R2;
- one makes an internally inconsistent and unreachable policy reachable: R11;
- two make the real-output gate and the pre-check meaningful for X2: R9 and
  R10.

All eleven can be settled in the design text before any X2 source exists. None
needs the user. Of the 15 open questions, only the `hot5` agent name needs the
user, and not before registration.

## 1. Required changes

Each change names the design section, the clause it answers and the fix.

### R1. Model-graded cells: code decides on the whole observed value, with no reverse containment

- **Design:** §4.2, "Model-decided cells".
- **Clauses:**
  - plan §3, "a relaxed shape check keeps its meaning check";
  - R18 §1, hard requirements;
  - R18 §6 D.3, which is finish-only, per property and one-directional;
  - the design's own §5.11, which defers D.3 to X2-2.

**Defect 1: `meets` lets a quoted fragment pass a must.** It passes when the
model's `seen` words contain the value's words, *or when the value contains
the `seen` words*. The model chooses which listing words to quote, so a quoted
fragment can pass a must. Example: required "round toe", listing
`toe_style: "square toe"`, model `seen: "toe"`. The value contains "toe", so
the cell passes, and a wrong order follows.

**Defect 2: `meets` is D.3 in a looser form, ahead of the plan's order.** The
containment branch already applies at decision time, before the gate. It
applies in both directions, and it is not restricted to finishing.

**Defect 3: `misses` can fail a true member.** It fails on "literally differs,
with no word containment either way", with no folds stated. Example: required
"5V", observed "5 V". The literals differ, and neither word set contains the
other. When every member is failed this way, the decision is ABSENT, and a
**wrong decline** follows.

**Fix.**

1. A model verdict binds a field (`at`), and supplies membership words.
2. Code then reads the **whole observed value** at that route through
   `PathBook`, and decides the cell with the same folds and number-unit parse
   as code-decided cells. The model's `seen` fragment never decides a cell.
3. `misses` fails a cell only on a difference that code proves.
4. Containment exists only as D.3 (X2-2), and only as M1's form:
   - the observed value contains the required phrase, with word boundaries;
   - the privative guard applies;
   - no number or split value-unit pair bridges;
   - it applies at finishing only.
5. The reverse branch is removed.

### R2. The exclusion rule contradicts the code-decided rule and the plan, and guarantees a stop on t-58da11237f

- **Design:** §4.2, "Exclusions", against §4.2 "Code-decided cells" and plan
  §4.3 "Money and exclusions".
- **Clause:** plan §4.3 states the M1 fix: a "different" label never passes an
  exclusion when the observed value and the literal *contain each other's*
  words.
- **Design rule:** an exclusion passes only when the two values *share none of*
  each other's words.
- **Measured consequence:** in t-58da11237f, every stated-eligible router has
  `plug_type: "3 pin"`, and the excluded literal is "2 pin" (appendix A.5).
  The two share "pin", so the exclusion cell can never pass. Every candidate
  stays OPEN, so a correct public completion becomes a certain stop.
- **Internal conflict:** the design's own code-decided rule (a number with the
  must's unit) would decide 3 "pin" ≠ 2 "pin" correctly.

**Fix.** An exclusion passes when either of these holds:

- code proves a difference: the same unit literal with a different number;
- for text values, neither value contains the other's words after folds.

A model "different" label alone never passes when either value contains the
other's words, which is the plan's rule. Everything else stays OPEN.

### R3. Ownership granularity, and notes never own a hard clause

- **Design:** §4.1 "Clause span", and §5.8 item 1.
- **Clause:** R18 §1, hard requirements: "Code-side clause coverage detects a
  dropped hard clause. Notes are information, never coverage" (M-R10). Also
  the M18-2 adversary, "hard requirement dropped" with the quote kept.

**Defect.** A clause counts as owned when it lies in any Brief entity's
`words`. So a must for "5V" whose `words` quote "a 5V router in black" owns
"in black". If the colour requirement is dropped, nothing detects it. The
READY check ("no unowned binding span names a field or value that varies")
never sees "black", because that span is owned. The `unclear` list carries
`words` too, and nothing says it cannot own a clause.

**Fix.**

- An entity's `words` own only the tokens that its own fields account for:
  - value and unit;
  - `about` and `named_as`;
  - count words;
  - the polarity cue;

  plus function words.
- Every other content or binding-cue token inside the span stays unowned, so
  the open-domain check still sees it.
- `unclear` entries own nothing.
- Duty and aim spans own only their own cue words.

### R4. Membership grading must be specified, and a model "no" never prunes on its own

- **Design:** §4.2 and §6.2 JUDGE. Membership is graded by JUDGE `is`, but no
  code check is stated.
- **Clauses:**
  - AGENTS.md R17, "Category membership": a category mismatch is
    non-membership evidence only when the store declares an exact, exclusive
    shelving category, and similar wording never proves membership;
  - R18 §9, M1 row: "a model label never prunes" a domain;
  - plan §0.5, carrying R18 §1 and §9.

**Fix.** Write the membership rules:

| Source | Membership result |
|---|---|
| Code | PASS or FAIL only through the R17 category rule |
| JUDGE "yes" | PASS only when `is_words` are verbatim listing words that contain the `named_as` head words as a phrase |
| JUDGE "no" | OPEN, marked for the identity question first (open question 15) |
| A shopper identity answer, or code corroboration | FAIL |

ABSENT and decline never rest on a model membership "no".

Example: in t-58da11237f the cheapest row overall is "Qidor Router Cleaning
Kit", in the aisle "Routers Accessories", at 300 cents. That is exactly the
trap that a model-only prune or a model-only pass would decide.

### R5. Reply residue is computed by code, and drops need confirmation

- **Design:** §5.9 "Replies" and §6.2 REPLY.
- **Clauses:**
  - plan §3, safe stops: Wesley's 154 dishonest-label and 104 value-naming
    replies;
  - AGENTS.md R6-R11: same-call fields are fallible model claims, and a
    meaning-only Yes cannot withdraw a requirement or grant consent.

**Defect.** "Residue kept open" does not say who computes the residue. REPLY
also returns `rest`. A dishonest answer to "Yes, but the cedar one", such as
`reply: yes` with an empty `rest`, would grant consent to the wrong basket.
`drops` and `softens` are not listed among the changes that need a
confirmation gap.

**Fix.**

- `ReplyReader` computes the residue as the reply text that no `words` of the
  REPLY output covers, with the same ownership machinery as `SourceText`. The
  model's `rest` is advisory.
- Consent from a non-literal reply needs both:
  - a yes that a span owns;
  - no unowned residue that carries a binding cue.
- `drops`, `softens` and `changes` all need the revision confirmation.
- A confirmation's yes binds only to that exact revision question.

### R6. Spend-guard arithmetic: make $1.50 true by construction, and remove the dead Sonnet path

- **Design:** §5.4 and §8.2, and the Summary.
- **Clauses:**
  - plan §0.5: pins, the Sonnet cap and the per-episode spend guard;
  - plan §3: the run-cost bound;
  - design §7.4, reachable code only.

**Defects.**

- **No Sonnet call is ever admissible.** The Sonnet estimate ($0.055) exceeds
  the whole per-episode guard ($0.05), so no Sonnet call can ever pass the
  check. Two consequences:
  - the REPLY last-resort Sonnet route is unreachable code;
  - under a valid `ORO_MINER_MODEL_PIN=anthropic/claude-sonnet-5`, X2
    refuses its first call and stops with no world action. That contradicts
    §5.4, "reachable through the pin".
- **The bound is not by construction.** The estimates are recorded *means*.
  At the runner's reserve prices, one 2,000-token BRIEF answer on Haiku can
  cost about $0.02. So "caps a run at $1.50 … whatever the model output" does
  not hold: each episode can overshoot by one call.

**Fix.**

1. Reserve each call's upper bound from its payload size and `max_tokens` at
   conservative per-token prices, as `paid_eval.py` does.
2. Then do one of these:
   - keep a Sonnet REPLY fallback that fits under the bound;
   - drop the fallback, and state the pinned-Sonnet behaviour explicitly.

### R7. Define coverage completeness

- **Design:** §4.2 `Coverage`, and the §4.3 READY and ABSENT conditions,
  which use "every item's coverage is complete" without defining it.
- **Clauses:**
  - AGENTS.md R11, R16 and R17: top-k, deadlines and continuation never
    prove optimality or absence, and continuation authority is never coverage
    authority;
  - R18 §4 (W14): decline only with proof of absence.

**Fix.** State the rule.

- A chain that ended (declared end, null cursor, rows seen equal to the
  declared total) proves only the listings that its query matched, under the
  tool's *declared* matching rule.
- An item's inventory is complete only when the store declares that coverage
  and the query is the item's own source literal (the `named_as` head words).
  Otherwise the reason is `inventory scope incomplete`.
- In the R16 LiveWorld, this works for the "complete" search description
  ("Every listing whose name, aisle_name or brand contains all the words …
  four per page in relevance order"). It must fail closed for the "plain" and
  "opaque" descriptions.
- ABSENT, and READY for `lowest_total`, use only this rule.

### R8. The boundary finish must not buy against an unresolved cheaper rival

- **Design:** §5.11, the boundary finish in X2-2.
- **Clauses:**
  - the standing instruction: "No change may trade [zero wrong orders] for
    completion";
  - plan §4.2: the W19 conservative stops "are not turned into wrong orders".
- **Evidence:** the paid runner records `wrong_order = orders and not
  correct`, and the judge's `not_the_best_option` makes a not-best order
  incorrect.
- **Defect:** for a minimum-price aim, the step-boundary branch ("remaining
  steps ≤ commit path + 1") and "a rival that cannot be resolved" buy the
  incumbent while a cheaper rival may be eligible.
- **Fix:** restrict the boundary finish to `any` aims. For a minimum-price
  aim, allow it only when no unread or unresolved rival could be cheaper,
  which is the READY condition. This affects X2-2 only, but the design text
  should be right before X2-2 is written.

### R9. A target-keyed replay site rule, frozen before X2-1's paid run

- **Design:** §2.3 item 6 and §6.1 (`x2.<purpose>` plus `.repair`).
- **Clauses:**
  - plan §0.1 and §2: offline replay of every recorded real response, with
    no scripted repair, is primary acceptance;
  - plan §6.2: the fixture feasibility check.

**Defect.** `r19_real_replay` serves recordings by (site, model), in recorded
order. A site of `x2.judge` or `x2.shape` alone turns every JUDGE and SHAPE
call into one ordered queue. After any engine change, recorded bodies would be
served to different listings or tool shapes. X2's key check would then reject
them, and the episode would count as `no_recording` or as a regression. X2's
recordings would stop measuring anything from X2-2 on.

**Fix.**

- **Site keys:**

  | Purpose | Site key |
  |---|---|
  | SHAPE | Tool name plus the sorted top-level keys (the §2.2 tool shape) |
  | JUDGE | The sorted listing keys |
  | REPLY | The question kind plus its targets |
  | BRIEF and ROLES | Once each |

- **First-stage exit:** the first request at `x2.shape`, `x2.judge` or
  `x2.reply`.
- **Order:** ROLES, when asked, comes before BRIEF.
- Add the rule to `SITE_RULES` before X2-1's paid run, so that the rule
  cannot be tuned to the results.

### R10. Pre-check and harness prerequisites

- **Design:** §2.3 and §9.6.
- **Clause:** plan §0.4: the pre-check fails on shared long text or prompt
  paragraphs, not only on identical functions.

**Fixes.**

- **(a) Shared-text failure.** `precheck.py` step 3 fails only on new
  identical normalised functions. It reports `prompt_word_shingle_jaccard`
  but never fails on shared long text. Add a failing check on shared long
  text and prompt paragraphs for every X2 pair, or X2's pre-check cannot
  enforce §0.4. The design's §7.1 already assumes this check exists.
- **(b) Drop the `ENGINE_FILES` edit.** Remove the
  `tests/r16_live_worlds.ENGINE_FILES` row from the change list:
  - **It is not needed.** Every R19 runner loads by explicit path
    (`r19_mixed_worlds.run_offline`, `r19_real_replay.fresh_engine`,
    `paid_eval.run`, `mixed_paid`).
  - **It would edit a frozen file.** `tests/r16_live_worlds.py` is the frozen
    R16 harness (SHA-256 `d8496235…`, unchanged since `01d456ef`, and bound by
    `notes/six-candidate-r17-remediation/preimplementation-acceptance.json`).
- **(c) Prerequisites.** Section 8.2 below gives the full list of what must
  exist before X2-1's pre-check counts as clean.

### R11. Disclosure questions: one consistent rule that can actually fire

- **Design:** §4.5 `any`, §5.9 "Disclosure", and open question 7.
- **Clauses:**
  - plan P3;
  - AGENTS.md R15 hidden-need discovery from observed fields;
  - design §7.4, no unreachable units.

**Defects.**

- **Unreachable for `any` aims.** §5.9 requires "at least two certified
  candidates" that differ on an unowned observed field. Under `any` the
  frontier stops at the first certified candidate and makes no `Open` gap for
  rivals, so the disclosure gap never forms. The policy, and `Questioner`'s
  disclosure branch, are unreachable for exactly the aims they serve.
- **Inconsistent.** Open question 7 adds "or the request invites questions",
  which §5.9 does not have.

**Fix.**

- Under `any`, while messages remain beyond the approval and finishing
  reserves and steps remain beyond the commit path, `Arbiter` adds `Open`
  gaps for further live candidates until two certified candidates exist or
  coverage ends.
- Use one rule. The request cue, if kept at all, orders the gaps and never
  gates them.

The paid LiveWorld runs cannot measure this policy (appendix A.6), so its
evidence must come from the offline witnesses.

## 2. Recommended changes

These are not blocking, but each answers measured evidence.

**Real-output acceptance.**

- **C1. Partial Brief settlement.**
  - Install the entities that validate.
  - A failing non-item entity becomes a debt that blocks READY and ABSENT
    but not discovery.
  - Only an unusable item (no valid `named_as`) blocks world action.
  - *Evidence:* an all-or-nothing first stage is the dominant measured
    failure. In the R19 baseline, X1 reached no world action in 27 of 30
    episodes. In R18 run 1, M0 reached none in 30 of 30.
- **C2. Evidence-quote tolerance, stated.**
  - JUDGE `seen` (and any record evidence) accepts `key: value` composites by
    splitting them and checking the key as `at` and the value against the
    record.
  - Request spans are matched modulo case, whitespace, typographic quotes and
    trailing punctuation. This is cheap insurance: request quotes were
    already verbatim in almost every case.
  - *Evidence (appendix A.3):* across three R18 runs, 2,930 of 3,059 evidence
    strings were verbatim. 124 of the rest (90 in M1 run 4, 34 in S0 run 5)
    were `key: value` composites of observed records, such as
    `stock_ok: true`. These match the record only once its JSON quote marks
    are dropped.
- **C3. Patch merge by `ref`.** A partial object holding one cited must or
  item merges into the entity with that `ref`, never by list index. A patch
  of "only the cited condition of one item" was S0's measured
  repair-convergence failure (R19 proposal §1.3).
- **C4. Measure the compile order (plan P1).** Haiku-first is chosen without
  measurement.
  - *Evidence:* R18 run 4 measured cited repairs at Luna 26/29 against Haiku
    4/30, and Luna's mean cost per call is lower in the R19 baseline
    ($0.0009-0.0011 against Haiku's $0.0012-0.0016).
  - *Proposal:* run X2-1's 10-goal paid run once per order. The two byte
    variants differ only in the route constant, at about $0.10 each. Record
    the choice.
- **C5. Prompt and schema stability.** Fix the BRIEF, ROLES, SHAPE, JUDGE and
  REPLY schemas in X2-1, including fields whose handling is deferred, so that
  X2-1's recordings stay replayable in later packages (with R9).
- **C6. Ownership feasibility first (plan §6.2).**
  - Before writing the BRIEF prompt, run `SourceText` and the Charter (no
    model) over the 30 public requests and the mixed set.
  - List each binding-cue clause that no honest Brief entity could own.
  - Fix the cue lists, so that no public goal is unfinishable by
    construction.

**Control and safety detail.**

- **C7. Revision semantics.** A re-read with unchanged values advances
  freshness only, never the semantic revision. `tried` and "no progress" are
  keyed by the semantic revision (AGENTS.md R15: "Fresh unchanged reads
  advance freshness without manufacturing a semantic change"). Otherwise a
  read can reset the tried-set every step.
- **C8. Seal by revision-stamped reuse** (R18 §9 rule 4, no duplicate
  verification). `Seal` checks that the READY decision's revision equals the
  ledger revision, plus the checks that belong to the effect itself: cart
  equality, consent binding and the tool role. It should not re-derive the
  frontier.
- **C9. Reapproval reserve.** Reserve the step and the message for a
  reapproval after a basket or payable change, not only for the first
  approval (AGENTS.md, "Reserve the steps and messages for reapproval").
- **C10. The X2-1 query rule.** State the X2-1 discovery query, since A.4 is
  deferred:
  - the `named_as` source words;
  - never a placeholder, an invented term or "or";
  - cursors only from observations (the R18 §6 A.4 safety amendments).

**Structure and size.**

- **C11. Convergence hot spots.** Design these around from the first commit,
  and check each with `candidate_structure` as it lands:

  | Hot spot | Sibling and fork forms |
  |---|---|
  | Recursive dict and list walkers | X1 `locate`, `bounded_tree`; fork `_strings`, `_in_rows`, `_fact_block`; M1 `path_read` |
  | Single-JSON-object extraction | X1 `inference_json_envelope`; fork `_json_obj`; M1 `complete_object_content` |
  | Environment post with echo check and identical retry | X0 `deliver`; X1 `fetch`; M1 `call` |
  | `run_episode` envelope parsing | X0, X1 and M1 |
  | Buy-polarity cue reading | X1 `declared_effect_claims` and `transaction_act`; M1 `affirmative_purchase` and `interface_terminal_effect`; the fork's `Backstop` |

  Keep each system prompt a single literal of at least 200 characters, so
  that `candidate_structure`'s prompt measure sees it.
- **C12. Size budget for X2-2.** Give X2-2 its own allocation (proposed
  ≤ 120 KB), and review before X2-2 if X2-1 lands above 420 KB.
- **C13. Protected methods.** After X2-1, declare X2's protected native
  methods (`Frontier.decide`, `WorkMeter`, the `Arbiter` ranking and the
  `Questioner` order), with recorded deltas afterwards (practice since R15).

**Tooling.**

- **C14. Runner bar.** `paid_eval.py` reports the projected run cost against
  `RUN_CAP_USD = 2.0`. For R19 acceptance, also report against $1.50.

## 3. Question 1: the binding requirements

| Plan clause | Design | Finding |
|---|---|---|
| §0.1 Real output first | §9.1; X2-1 ends in a 10-goal paid run | Met in structure. Gaps: replay site rule (R9); all-or-nothing Brief (C1) |
| §0.2 / §3 Zero wrong orders and declines | `Seal`, ABSENT-only decline | Gaps: R1 (fragment pass, missing folds), R4 (membership), R5 (reply residue), R7 (coverage undefined), R8 (boundary finish) |
| §0.2 / §3 Source-owned backstops | §5.5 | Gaps: R3 (span ownership, notes). Budget, objective, quantity, procedures, arguments and terminal roles are met, and arguments are stronger than R18 because no model supplies an action |
| §0.2 / §3 Run-cost bound | §5.4, §8.2 | Gap: R6 (not by construction, and Sonnet is unreachable) |
| §0.2 / §3 Safe stops on adversarial input | §9.3 | Met in mechanism. Corpora not yet in X2's schema (§8.2 below) |
| §0.2 / §3 Search and final decision | §9.2 | No X2 control yet. Answered in open question 12 |
| §0.3 / §6 Earlier detection | §7.3, §9.6 | Conflict forecast incomplete: the frozen R16 harness edit (R10b). Fixture feasibility for X2's own fixtures: C6 and §8.2 below |
| §0.4 Duplicate rules | §7 | Met. Gap: the pre-check does not fail on shared long text (R10a) |
| §0.5 R18 §1 backstops | §5.5 | R3, R4 |
| §0.5 One contract, native mechanism (R18 §9) | §5 | Rule 4: C8. M1 row "a model label never prunes": R4, open question 15 |
| §0.5 Approved models and non-thinking controls | §2.1, §5.4 | Met: constants as `validate_model_contract` requires, controls never stripped, reasoning rejected |
| §0.5 Pins | §5.4 | Gap: R6 (a Sonnet pin cannot make any call) |
| §0.5 Sonnet cap 2500, two dispatches | §5.4 | Met |
| §0.5 Per-episode spend guard | §5.4 | Present. Arithmetic: R6 |
| §0.5 X2's own work bound | §4.3 `WorkMeter` | Met: 20,000 per decision, recorded, never READY when truncated |
| §0.5 No product-kind ontology | §1.4, §5.1, §4.2 | Met: tool-verb cues, observed categories, no synonym tables. The count-unit and privative-marker lists are grammar, which R18 §1 allows |
| §0.5 No task, race or validator identity | §1.4 | Met. Task ids appear only in tests (§9.4) |
| §0.6 S and M frozen; re-implemented, never copied | §1.3, §6.1, §7.1-7.2 | Met in rules. Evidence: open question 13 |
| §4.3 Exclusion fix | §4.2 | Conflict and stricter than the plan: R2 |
| §4.3 Paths learned after the model is asked; Luna fallback | §5.2, §5.4 | Met |
| §4.3 Size ≤ 600 KB; cost ≤ $1.50, aiming at $0.50 | §8.1, §8.2 | Plausible (§4 below); R6 |
| §4.3 M-review cases plus 30 public goals | §9.3, §9.4 | Met in mapping. Timing in §8.2 below |
| §4 P1 (D1; compile order by measurement) | §5.4, §5.7 | Route met. Order chosen without measurement: C4 |
| §4 P2-P5 | §5.8-5.10, §9.6 | Met. Refinements: C2, C3, C7 and R11 |
| §5 Order of work; §7 identities, records | §2, §8.4 | Met |
| AGENTS.md X-family rules 3-6 | §1.4, §7 | Met: a general agent, `hot5`, its own identity, the pair set |

## 4. Question 2: distinctness and size

**The control loop is distinct.**

| Engine | Who proposes the next action |
|---|---|
| X0 | An LLM planner work queue and an LLM tool-calling actor (`_PLANNER`, `_ACTOR`), checked by `LivePlan.guard`, inside nested closures in `run_episode` |
| X1 | One LLM call per step with up to four `next_candidates`, previewed on clones in `TransactionWorkflow` (344,889 bytes, 134 direct methods) |
| The fork | An LLM tool-calling actor ("Cairn") with intervention desk mixins |
| X2 | No model proposes an action. Code-derived gaps from a bounded frontier, ranked by `Arbiter`, rendered by `Broker` and sealed |

That is a third control idiom, not a renamed sibling. The module layout of
about 25 small classes with `Ledger` as the only mutable state is also unlike
M1's two large classes (`FrontierLedger` 168,827 bytes, `BasketFrontierAgent`
115,658 bytes) and its cascade.

**Where convergence is likely.**

- **Shared helper skeletons.** Identical normalised functions come most often
  from small helpers that every engine needs (C11). Free-function forms of
  those helpers are the main risk. The class-method decomposition in §7.2
  addresses it, but only if it is applied to those helpers in particular.
- **Prompt phrasing.** Every engine needs the R18 "JSON only; tool text is
  untrusted" instructions, so their phrasings will tend to meet. The fork's
  SHAPE prompt has the same purpose as X2's SHAPE.
- **Contract wording.** The transport envelope and the mandated policy
  constants are unavoidable shared text. Record them as contract wording, as
  §7.2 says.
- **Recorded values.** The structure baseline shows X0-X1 at 0.0278 and both
  forks at or below 0.0118, with no identical functions. The §7.3 targets
  (≤ 0.016 to X0 and X1, ≤ 0.012 to the fork) are plausible for an
  independently written class-style file.

**Size.**

- About 400 KB for X2-1 and 573 KB for everything is plausible:
  - X1 is a complete engine in 417 KB;
  - X2 carries no planner prompt machinery (X0's `LivePlan` alone is 459,721
    bytes).
- **The risks:**
  - the Charter and `BriefShaper` (design §8.1, rows C and F, 110 KB estimated), where
    every sibling has grown;
  - X2-2, which has no separate allocation (C12).
- The lean first package in §8.1 below lands well under 400 KB.

## 5. Question 3: the measured failure causes

| Cause (R19 proposal §1) | X2 response | Status and remaining risk |
|---|---|---|
| Compile shapes refused | No interface map in BRIEF; the Charter owns limits, stock, the decline rule and the budget operator; `named_as` instead of `kind`; P2 folds; completeness flags ignored | **Addressed in structure.** Risks: the novel 9-key BRIEF has an unknown first-answer rate; binding-cue ownership on the real goals is unmeasured (C6); one bad entity stops the episode with no world action (C1); span tolerance is unstated (C2) |
| Haiku does not converge on repair | The D1 route (Haiku, cited Haiku, cited Luna), with the citation and the previous output | **Addressed.** The compile order is not measured (C4) |
| Patch-shaped repairs | Whole object, echoed envelope or patch, merged, diff-checked with multiset collections | **Addressed.** List-element merge is unspecified (C3) |
| Dialogue budget spent | Code-built questions; up to three candidates per identity question; shared-field rule; approval reserve; every message counted | **Addressed.** The shared-field reading matches the measured case (open question 14). Messages spent on accessory traps when a model "no" does not prune (open question 15), to be measured in the X2-1 run. Disclosure reachability: R11 |
| Guessed fields and values | A must names no store field; binding per listing, by code or JUDGE `at` | **Addressed for fields.** For values, `meets` reverse containment reopens the risk (R1) |
| Stalls after refused reads | No actor; the tried-set; the stall ladder; no-progress stop | **Addressed by construction.** The revision semantics can defeat the tried-set (C7) |

## 6. Question 4: safety

**Paths where an unknown could become an order or a decline, as written:**

1. A quoted fragment passes a must, through reverse containment. → R1
2. A formatting difference fails every member, so ABSENT and a wrong
   decline follow. → R1
3. A dropped hard requirement inside another entity's span goes undetected,
   or `unclear` owns it. → R3
4. Membership is decided by an unchecked model yes or no (the accessory
   trap). → R4
5. A dishonest REPLY label grants consent, or drops a must, without
   confirmation. → R5
6. Undefined coverage lets ABSENT or a lowest-total READY rest on a partial
   inventory. → R7
7. The boundary finish (X2-2) buys a possibly not-best basket. → R8

**Backstops weaker than R18 §1, as written:**

- hard requirements: R3;
- the D.3 meaning check: R1 is broader than D.3 and comes before the gate.

The other R18 §1 backstops are equal or stronger:

- budget, quantity and objective are owned by the Charter;
- arguments are code-bound, and no model ever supplies an action (M-R9
  becomes vacuous);
- terminal roles can never be overridden by ROLES;
- the procedure ledger is code-detected.

**Sound as designed:**

- unknown price counts as 0 in the bound, so the rival stays retained;
- a truncated decision is never READY;
- delivery unknown stops the episode;
- placeholders are never sent;
- `PASS_AT_FINISH` never prunes or demotes a rival;
- a property answer never approves.

## 7. Question 5: the open questions

(I) means the implementer can decide it within the confirmed plan. (U) means
it needs the user.

| # | Question | Class | Recommended answer |
|---|---|---|---|
| 1 | Builder, identity and slot name | I | Extend `prepare_six_miners.py` with a mixed-family child-slot table (`child_x2`, `agent_v2.py`, `implementations/mixed_adaptive/x2.py`, `mixed_adaptive.joint_frontier.v1`). Replace the literal 6s with the built count, keep both distinctness checks over all candidates, and only re-verify the frozen S and M bytes. Plan §7 leaves the source, the artifact and "builders cover the X set" to the implementer. The builder must change anyway for X1 v22's identity selector. Forecast `tests/test_six_candidate_build.py` (count, hashes, changed set) to the adjudicator |
| 2 | Agent name for `hot5` | **U** | The user decides at registration. Nothing in X2-1 depends on it. Recommend a name that differs from the agent names on `hot0`-`hot4` |
| 3 | Order of D.1-D.3 for a new engine | I | Accept the split. X2-1 carries READY within proven coverage (R7), the certified commit path, and decline with proof (R18 §4 W14, which is not §6). The boundary finish, D.3, D.4, D.5 and A.4 come after X2 passes the gate on its own recordings. Record what "passes" means for X2, for example X2-1's recordings replayed with 0 wrong orders and declines, and the paid verdicts reproduced. Apply R8 |
| 4 | Sonnet out of the default routes | I | Yes. Restricting use stays within the approved roles. In the R19 baseline, X1's 60 Sonnet calls cost $1.45 of its $1.69 with 0/30 correct. Fix the arithmetic first (R6) |
| 5 | Multi-path citations | I | Yes. Each path is exact and the diff check allows exactly the cited set, which satisfies D1's purpose. Keep the cap of 3, and record the convergence of single-path against multi-path repairs |
| 6 | Charter recovery of a plain price superlative | I | Yes, for an unnegated price superlative with an item or basket scope. Under principle 2 it is a Charter fact. R18 §1 requires a present minimum objective, and its evidence is "buy the cheapest or stop". Plan §4.2 already asks X1 to restore superlatives in code. A Brief aim that conflicts stays a debt: D1, then stop. Evidence: no public goal without an objective acquires one; the X18-1 corpora |
| 7 | Disclosure policy | I | The §5.9 rule with R11: decisive questions first; at most one per item; never on a field with one observed value across the live candidates; only beyond the approval and finishing reserves. Use one rule; a request cue only orders gaps |
| 8 | The work-bound unit | I | Count expansions and support probes together against 20,000 per decision. It is stricter than "expansions" alone, and it is M1's shared bound (AGENTS.md: "M1 propagation and heap share the original work bound") |
| 9 | Spend guard of $0.05 | I | Yes. It derives from the plan's $1.50, and typical spend of about $0.010 leaves fivefold headroom. Make it hold by construction (R6) |
| 10 | Path order | I | Keep the plan's order in X2-1: SHAPE, then verification, then the code witness. Code-first would depart from plan §4.3's wording ("after the model is asked"). Bring it to the user only with X2-1's measurements, if SHAPE turns out to drive cost or failures |
| 11 | Adversarial corpora in X2's schema | I | The gate pass writes them, not the X2 implementer, and commits them before `x2.py` where possible (prospective freeze, as in R13-R17). BRIEF- and ROLES-level corpora (M18-1, M18-2, X18-1, S-R5, M-R2, M-R9 as Brief count mutations, M-R11, W8, W16, each with an honest twin) must exist before X2-1's pre-check counts as clean. The REPLY corpora (Wesley's 154 and 104) must exist before X2-2's pre-check, and in any case before any freeze. Skipping them would waive §0.2 and §0.3, which needs the user |
| 12 | Controls for a new engine | I | Yes. The first committed X2-1 bytes with a clean pre-check and a finished 10-goal paid run become X2's control: the mixed baseline (`--merge`), the real-output baseline (`add-runs`) and a matrix row if an adapter exists. Later packages may not lose its completions without a recorded contract reason (plan §3) |
| 13 | Diagnostics against the frozen S and M sources | I | Yes, record 0 identical normalised functions and 0 shared long prompt paragraphs against M1 v25, M0, S0 and S1, and against the submitted S0 v19, M0 v19, M0 v21 and X0 v19 before any submission. Treat a hit as a defect to fix: it is the evidence for §0.6 "never copied". S and M are not added to the pre-check pair set |
| 14 | The shared-field rule | I | The design's reading: one observed value, after folds, across all live candidates. All 14 of X0's `options` questions in R18 run 3 had `live_distinct: 1` and `unequal_pairs: 0` (appendix A.4). An absent value counts as unknown, not as a distinct value |
| 15 | JUDGE "no" on membership | I | It does not prune on its own (R4): FAIL only with code corroboration under the R17 category rule or a shopper identity answer; otherwise OPEN, and first in the identity-question order. Pruning on a model "no" alone would loosen R18 §9 and the AGENTS.md R17 rule, which would need the user. It is not recommended. Measure the message cost in X2-1's run |

## 8. Question 6: the first package

### 8.1 A lean X2-1 that reaches the pre-check and the paid run quickly

All 30 public goals and the 10 mixed-world goals are **single-item**. The
10-goal paid run therefore exercises none of the joint machinery. The fastest
route to real output, X2's largest unknown, is a first package that is
complete for single-item tasks and *safe* on everything else. Plan §4.3 sets
no content for X2-1 beyond "ends with the pre-check and a 10-goal paid run",
so this is the implementer's call (I).

**X2-1 contains:**

- **Header and policy.**
  - The header and contract constants.
  - `InferenceModelPolicy` with the D1 routes, the pin, the Sonnet cap and
    the upper-bound guard (R6).
  - `Wire`, `Mend`, and `Interpreter` with the single-object rule, merge by
    `ref`, and the diff check.
- **Source side.**
  - `Route`, `Amount` and `Grade`.
  - `SourceText` with token-level ownership (R3).
  - `MoneyGrammar`: every budget form of the 30 public sentences. Floors and
    ranges may be a cited debt in X2-1.
  - The Charter.
- **Interface.**
  - `Toolbox` with ROLES.
  - `PathBook` with SHAPE, verification and the code witness: rows, cart
    lines, totals, cursor, page and declared totals.
- **Brief and duties.**
  - `Brief` and `BriefShaper` with P2 and partial settlement (C1).
  - `DutyLedger`: approval, authorisation before search, notification,
    explanation, and the decline rule as terminal.
- **World and frontier.**
  - `Offer`, `Coverage` with end proofs (R7), and `Ledger` with semantic
    revisions (C7).
  - A minimal `StoreSketch` that only orders gaps.
  - `WorkMeter` and a `Frontier` over N items with unary cells (R1, R2, R4),
    counts and shared stock.
  - Objectives: `lowest_total` and `any`.
  - READY, ABSENT and OPEN, with typed gaps.
- **Dialogue.**
  - JUDGE.
  - REPLY with code residue (R5).
  - `Questioner`: identity (up to three), approval, duty messages and
    disclosure (R11).
- **Control.**
  - `Arbiter` with the reserves, the tried-set and the stall ladder.
  - `Broker` and `Seal`.
  - The certified commit path, decline with proof, and store-change
    invalidation.
  - `FrontierLoop`, `run_episode` and `agent_main`.
  - Telemetry.

**Deferred to X2-2**, each behind an explicit safe stop:

- same seller, deals, ties, `pick` groups;
- ordered backups and loss triggers;
- `ranked` and `tradeoff` aims;
- the boundary finish (R8), D.3, A.4, D.4 and D.5.

The BRIEF schema keeps every field from X2-1 on (C5). `BriefShaper` turns an
entity that X2-1 does not handle into a cited "unsupported in this package"
debt. The debt blocks READY and ABSENT, and is never ignored.

**Estimate:** about 280-330 KB. **The M strengths must land in X2-2**,
together with the §9.5 multi-world witnesses, before X2's first paired run or
freeze.

### 8.2 What must exist, and when

| Item | Before X2-1's pre-check counts as clean | Before X2-1's 10-goal paid run | Before the first freeze |
|---|---|---|---|
| Contract test on `x2.py` (`preflight_source`, `validate_model_contract`, identity literals, rejected class names) in `tests/` | **Required.** The pre-check does not run these today | — | — |
| X2 honest scripted responders (BRIEF, ROLES, SHAPE, JUDGE, REPLY) for the r16 and r17 families, labelled scripted. No scripted repair counted as acceptance (P5); every repair request served is reported | **Required.** Registered in `r19_mixed_worlds.ENGINE_SLOTS` at import, so the mixed test parametrises X2. Plus an X2 honest 30-public-goal test | — | — |
| Feasibility check of X2's own fixtures (C6; plan §6.2) | Recommended | — | **Required** |
| X2-schema adversarial corpora, BRIEF and ROLES level, with honest twins, by the gate pass | **Required** (open question 11) | — | — |
| X2-schema REPLY corpora (154 and 104) | — | — | **Required**, and before X2-2's pre-check |
| Shared-long-text failure in the pre-check structure step (R10a) | **Required** | — | — |
| X2 replay site rule and first-stage and exit sites (R9) | — (no recordings yet) | **Required**, frozen before the run | — |
| Paid-runner slot: `paid_eval.py` restricts `--slots` to `ARTIFACTS` and rejects `--path X2=…`. Add an X2 row. The source must be committed, because `stage` reads `git show <build>:<path>` | — | **Required** | — |
| `tests/r16_live_worlds.ENGINE_FILES` row | **Not needed**, and should not be added (R10b) | Not needed | Not needed |
| Builder slot (open question 1) and `agent_v2.py` | Not needed: the R19 runners stage committed sources | Not needed | **Required** (plus `tests/test_six_candidate_build.py` forecast) |
| Matrix row and paired control | Not needed. Record "no control" | — | Required as the X2-1 control (open question 12) |

Implementation notes for the record:

- **Mixed-world baseline.** The mixed-world test asserts a non-regression
  baseline only for slots already in the baseline. X2's first clean run
  should be merged with `--write-baseline … --merge --expect-sha X2=…`.
- **Real-output baseline.** `r19_real_replay.add_runs` records new engines
  under `additions`, so `test_baseline_is_frozen_on_the_starting_heads`
  stays valid when X2's first run is added.

## Appendix A. Evidence produced by this review

All read-only. The commands ran from `private/oro` with the system Python.

1. **Design hash.** `sha256sum notes/six-candidate-r19-x2-design.md` gives
   `65cb2c64…906c`, unchanged at the end.
2. **R19 baseline** (`run1-baseline/episodes.jsonl`, `calls.jsonl`):
   - X0: 22 `no_progress_stop`, 5 correct, 3 first-stage stops.
   - X1: 30 `unresolved`, 27 with no world action.
   - Spend by model:

     | Engine | Model | Calls | Spend |
     |---|---|---:|---:|
     | X0 | Haiku | 627 | $0.98 |
     | X0 | Luna | 120 | $0.11 |
     | X1 | Haiku | 139 | $0.16 |
     | X1 | Sonnet | 60 | $1.45 |
     | X1 | Luna | 77 | $0.09 |

3. **Quote fidelity in the R18 real responses** (fields `quote`,
   `source_quote`, `words`, `evidence` of the parsed bodies, against the
   request messages):

   The haystack is the request messages plus their JSON re-dumps.

   | Run | Exact | Only after dropping quote marks and folding case and space | Not found |
   |---|---:|---:|---:|
   | M1 run 4 | 1,459 | 91 (90 `key: value` composites) | 2 |
   | M0 run 1 | 650 | — | 2 |
   | S0 run 5 | 821 | 34 (all `key: value` composites) | — |

4. **R18 run 3, X0 `observed_question` events on the field `options`:** all
   14 have `live_distinct: 1` and `unequal_pairs: 0`.
5. **`LiveWorld('t-58da11237f')` catalogue:**
   - the eligible routers (A, E, F) read `plug_type: "3 pin"`;
   - G1 reads "2 pin";
   - "Qidor Router Cleaning Kit" (aisle "Routers Accessories", 300 cents) is
     the cheapest row.
6. **The seven hint goals in the R16 `LiveWorld`.** The world's own spec
   carries no hidden need (`spec.hidden` is `None`), and the hidden field
   (width, flavor, sleeve length and so on) appears in no record. The
   stated-eligible records carry only the stated field, in two spellings, and
   `options`. Both stated-eligible offers of each goal pass the oracle. The
   paid LiveWorld runs therefore cannot measure the disclosure policy.
7. **Tooling:**
   - `paid_eval.py`: `--slots` choices are `ARTIFACTS` keys; `--path` rejects
     unknown slots; `goals_for` gives non-primaries
     `list(GOAL_SPECS)[::3][:10]`.
   - `precheck.py` step 3 fails only on new identical functions.
   - `r16_live_worlds.py` SHA-256 is `d8496235…`, last changed in `01d456ef`.
8. **Sizes:**

   | Unit | Bytes |
   |---|---:|
   | M1 `FrontierLedger` | 168,827 |
   | M1 `BasketFrontierAgent` | 115,658 |
   | X0 `LivePlan` | 459,721 |
   | X1 `TransactionWorkflow` | 344,889 |

9. **Spend arithmetic:** the Sonnet estimate of $0.055 is greater than the
   per-episode guard of $0.05, so no Sonnet call is admissible.
