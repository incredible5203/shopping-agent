# X2 design: the joint-frontier child of the X family (R19)

**Status: design, revised after independent review, December 8, 2026. No X2
code exists.** The [R19 plan](six-candidate-r19-update-plan.md) (section 4.3,
"Structural design first", and section 5, step 1) requires X2's module layout,
control loop and data model to be written and reviewed before any X2 source is
created. This document is that design.

**Review.** The first version (SHA-256 `65cb2c64…906c`) was reviewed in
[x2-design-review.md](six-candidate-r19-remediation/x2-design-review.md). The
verdict was "approve with required changes". This revision settles all eleven
required changes. It also adopts:

- the review's first-package scope;
- its answers to the open questions, except the `hot5` agent name, which the
  user decides at registration;
- its recommended changes C1-C14.

The section "Revision after review" lists where each change is settled.

**Scope.** This document changes no source, test, harness or builder. The
builder, harness, pre-check and fixture items it needs are listed for their
owners (sections 2.3 and 9.6).

**Inputs read for this design:**

- the R19 plan (all, in particular sections 0.4-0.5, 3, 4.3, 6 and 7);
- [AGENTS.md](../AGENTS.md), "Standing build instructions" and "X-family
  focus, child agents and hotkeys", with the standing rules of the R11-R17
  sections;
- the [R18 plan](six-candidate-r18-update-plan.md), sections 1-6 and 9;
- M1 v25 (`implementations/multi_optimizer/alternate.py`, 486,088 bytes) and
  its R18 records
  ([m1-handoff](six-candidate-r18-remediation/multi/m1-handoff.md),
  [m1-wesley-1](six-candidate-r18-remediation/multi/m1-wesley-1.md),
  [-2](six-candidate-r18-remediation/multi/m1-wesley-2.md),
  [-3](six-candidate-r18-remediation/multi/m1-wesley-3.md)), read for
  behaviour only;
- the siblings X0 v24 (`implementations/mixed_adaptive/agent.py`) and X1 v21
  (`implementations/mixed_adaptive/alternate.py`);
- the [R19 proposal](six-candidate-r19-proposal.md), the
  [R18 paid evaluation](submissions/r18-paid-eval-2026-12-08/README.md) and
  the R19 baseline run, as summarised in the review: X0 v24 5/30, X1 v21 0/30,
  0 wrong orders;
- the ORO runtime contract in `public/oro` (`docs/miner-guide.md` "Agent
  contract", `src/agent/environment_agent.py`, `src/agent/proxy_client.py`);
- the build and measurement tools `prepare_miners.py`, `prepare_six_miners.py`
  and `candidate_structure.py`;
- the R19 tooling that reserves a slot for X2: `tests/r19_real_replay.py`,
  `tests/r19_mixed_worlds.py`,
  `notes/submissions/r19-paid-eval-2026-12-08/paid_eval.py` and
  `notes/six-candidate-r19-remediation/precheck.py`.

## Summary

| Question | Answer |
|---|---|
| What is X2? | A general X-family agent for `hot5` that runs every task. Its selection core is a bounded joint-basket frontier. |
| Who chooses the next action? | Code. Each frontier decision names its gaps, and each environment step closes one gap. Models only read text into typed facts with verbatim evidence. No model label decides a cell, prunes a candidate or grants consent on its own. |
| How does it differ from its siblings? | X0 lets an LLM planner and an LLM actor propose actions under a guard. X1 makes one LLM call per step that proposes the next action and up to four alternatives. X2 has neither a planner nor an actor, and no model call per step. |
| Where is it? | Source `implementations/mixed_adaptive/x2.py`, artifact `miners/03_mixed_adaptive/agent_v2.py`, identity `mixed_adaptive.joint_frontier.v1`, one file. |
| First package (X2-1) | Complete for single-item tasks with `lowest_total` and `any` aims, and safe on everything else: any other entity becomes a cited safe stop. About 280-330 KB. Prompt schemas are fixed from X2-1 on. It ends with the pre-check and a 10-goal paid run. |
| Second package (X2-2) | The remaining M strengths (joint constraints, tiers, deals, `ranked` and `tradeoff` aims), the boundary finish, D.3 and A.4. Allocation at most 120 KB. |
| Size and cost | Ceiling 600,000 bytes. Typical spend about $0.010 per episode, about $0.30 per 30-episode run. The guard reserves each call's upper bound against $0.05 per episode, so a run is at most $1.50 by construction. |

## Revision after review

| Required change | What changed | Settled in |
|---|---|---|
| R1 Model-graded cells | A model verdict only binds a field. Code decides the cell on the whole observed value with code folds. `misses` fails only on a code-proven difference. Containment exists only as finish-only D.3 (X2-2), in one direction. | §4.2 "Cells"; §5.11 D.3 |
| R2 Exclusions | The plan's rule, plus code-proven differences. A pass needs a difference code proves; a model "different" label never passes when either value contains the other's words. | §4.2 "Exclusions" |
| R3 Span ownership | An entity's `words` own only the tokens its fields account for, plus function words. `unclear` owns nothing. Duty and aim spans own only their cue words. Unowned tokens stay visible to the open-domain check. | §4.1 "Ownership" |
| R4 Membership | JUDGE "yes" needs `named_as` words in its verbatim quote. A JUDGE "no" never prunes alone and comes first in the identity order. ABSENT and decline never rest on a model "no". | §4.2 "Membership"; §4.3; §5.9 |
| R5 Reply residue | `ReplyReader` computes the residue in code. Consent needs an owned yes and no unowned binding residue. Drops, softenings and changes need a revision confirmation. | §5.9 "Replies"; §6.2 REPLY |
| R6 Spend guard and Sonnet | Each call's upper bound (from payload size and `max_tokens`) is reserved against $0.05. The Sonnet REPLY fallback is removed. The pinned-Sonnet behaviour is stated. | §5.4; §8.2 |
| R7 Coverage | Completeness is defined: an ended chain under a declared matching rule, for the item's own source literal. It fails closed on plain and opaque descriptions. | §4.2 "Coverage"; §4.3 |
| R8 Boundary finish | Only for `any` aims. A minimum-price aim buys only on READY. | §5.11 |
| R9 Replay site rule | The rule is keyed by purpose and target, and frozen before X2-1's paid run. ROLES comes before BRIEF. | §6.1; §2.3 |
| R10 Pre-check and harness | The `ENGINE_FILES` edit is dropped. A shared-long-text failure is required in the pre-check. The prerequisites are listed. | §2.3; §9.6 |
| R11 Disclosure | One rule. Under `any`, `Arbiter` opens further candidates until two are certified or coverage ends. A request cue only orders gaps. | §4.5; §5.9 |
| First-package scope | Lean single-item X2-1. Deferred entities are cited safe stops. Schemas are fixed from X2-1. | §8.1; §8.4; §4.4-4.6 |
| Open questions | The review's answers are adopted. Only the `hot5` name stays with the user. | §10 |
| Recommended C1-C14 | All adopted: C1 partial settlement (§5.8); C2 evidence tolerance (§5.8, §6.2); C3 merge by `ref` (§5.7); C4 compile-order measurement (§5.4, §8.4); C5 fixed schemas (§6.1); C6 ownership feasibility (§4.1, §9.6); C7 semantic revisions (§3.1); C8 sealing by revision (§5.5); C9 reapproval reserve (§5.6, §5.9); C10 the X2-1 query rule (§5.1); C11 hot spots (§7.2); C12 the X2-2 allocation (§8.1); C13 protected methods (§7.4); C14 the runner bar (§8.2). | As listed |

## 1. Role and scope

### 1.1 Role

X2 is a general agent, like X0 and X1. A race can mix worlds, and every agent
runs every task in it: one or several items, any objective, stated procedures,
shopper dialogue, store changes and declines. What sets X2 apart is its
selection core. After each event, one bounded search over joint baskets of
observed offers decides one of three things:

- the agent can buy a certified basket;
- it must decline, with proof of absence;
- it needs more evidence.

When the frontier needs evidence, it says which evidence (its *gaps*), and that
statement is the agent's next step.

### 1.2 Design principles

These principles are X2's own. Every later section follows from them.

1. **Code chooses every action.** Models read text into typed facts with
   verbatim evidence:
   - the tool set, only when code cannot assign every role;
   - the request, once;
   - an observation's shape, once per tool shape;
   - listings, lazily;
   - shopper replies.

   No model proposes a tool call, an argument or a message text.
2. **Model labels are evidence, never verdicts.**
   - A model may bind a requirement to a listing field and supply verbatim
     words.
   - Code decides every cell from the whole observed value.
   - A model label alone never fails a candidate, never passes an exclusion,
     never grants consent and never drops a requirement.
3. **Two readings of the source.**
   - A code **Charter** reads what code can own: money, step and message
     limits, the stock clause, the decline rule, procedure sentences, price
     superlatives, stated counts and polarity.
   - The model **Brief** reads the rest: items, requirements, aim, joint
     constraints, fallbacks and duties.
   - On a fact the Charter owns, the Charter wins. A Brief that disagrees with
     it is a cited debt.
4. **Unknown is a value.** It keeps a candidate alive and never prunes it. It
   never turns into an order or a decline.
5. **Every decision is a bounded, recorded frontier computation** of at most
   20,000 work units. Its gaps are the agent's next steps.
6. **Lazy interpretation.** Code decides every cell it can. A model judges only
   listings that sit in a live basket.

### 1.3 The M strengths X2 re-implements

These are re-implemented from M1 v25's behaviour, never from its code or
prompts (plan section 0.6):

- **The frontier.** A joint-basket search with its own explicit work bound of
  20,000 per decision (recorded), and sound lower bounds. Unknown support stays
  unknown, and at exhaustion it is retained.
- **Joint constraints:** shared stock and quantity, same seller and vouchers.
- **Ordered fallback tiers.** A selected-offer loss activates only the
  authorised replacement.
- **Objectives:** minimum payable, lexicographic order and Pareto dominance.
- **Money and exclusions.**
  - One money-interval grammar that also reads the budget.
  - The plan's exclusion rule: a "different" label never passes an exclusion
    when the observed value and the literal contain each other's words. This
    was the M1 v24 wrong-order case t-58da11237f, "type 2 pin".
- **Paths.** Rows, attribute and cart paths are learned from observations after
  the model is asked.
- **Luna fallback.** It carries the citation and the previous output.

Shared stock and counts are in X2-1. The rest of the joint machinery lands in
X2-2 (section 8.4), and the data model below already covers it.

X2 also changes, by design, three things the M1 records measured as failing on
real output:

| M1 measurement | X2 design response |
|---|---|
| The compile asked for the whole interface map (actions, record paths, slots, scopes) together with the request. In run 4, 20 of 30 episodes stopped at coverage. Real models echoed a wrong rows path in all 4 recorded binding calls of run 2. | The Brief carries no interface map. Tool roles and argument slots are derived in code; the ROLES prompt is used only for an unresolved gap. Observation paths are learned per tool shape from the observation itself (SHAPE prompt). |
| The compile was asked to restate limits, the stock clause and the decline rule. Real bodies restated stock as `"on_shelf"`, `true` or `1`, and targeted limits and the decline rule as clauses. | The model is never asked for these. The Charter owns them. When a Brief mentions them anyway, the mention is folded onto the Charter fact by its quote. |
| `kind` was a free label (`product`, `apparel`). In run 2, 23 of 30 compile bodies failed first on it. In run 4, 1 of 30 first Haiku answers named the item in its own words, and Haiku's cited repair fixed it in 4 of 30 (Luna, cited, in 26 of 29). | An item is named by `named_as`, the verbatim request words that name it. That is a span check, not a vocabulary. Repair follows the D1 route (section 5.7), and the Brief settles partially (C1). |

### 1.4 Why X2 is a child agent

AGENTS.md (X-family rules 3 and 4) creates a child when a strength would cause
a control, fixed-policy or size conflict.

| Conflict | Sibling | Basis |
|---|---|---|
| Control | X0 | X0's next action comes from its LLM planner (`refresh` with `_PLANNER`, applied to `LivePlan`) and its LLM actor (`_ACTOR`), checked by `LivePlan.guard`, with code fallbacks (`code_discovery_task`, `code_commit_task`). A frontier that chooses reads, questions and the basket would be a second mechanism deciding both the next action and the basket. |
| Size | X0 | X0 is 750,602 bytes, 149,398 below the 900,000 limit. R19 allows X0 at most 60 KB of growth and sends any package that would pass 880,000 bytes to a child. In M1, the frontier's ledger class alone is 168 KB and its controller 116 KB, in dense one-line style. |
| Fixed policy | X1 | X1's protected invariant is at most four independently checked choices per step (`next_candidates`, previewed on deep copies in `choose_action`). A joint frontier enumerates and ranks many baskets in every decision, and its next steps are code-derived gaps, not model alternatives. |

**Non-goals:**

- no product-kind ontology and no product or attribute tables;
- no task, race, goal-text or validator identity;
- no code, function or prompt paragraph copied from X0, X1, M0, M1, S0, S1 or a
  fork;
- no thinking-enabled inference;
- no model-chosen actions.

## 2. Module layout

### 2.1 One source file and its file-level contract

- **Source:** `implementations/mixed_adaptive/x2.py`. This is the path the R19
  pre-check (`X_SOURCES["X2"]`), the real-output replay
  (`ENGINE_SLOTS["X2"]`) and the mixed-world harness (`register_engine`)
  already expect.
- **Artifact:** `miners/03_mixed_adaptive/agent_v2.py`, byte-identical to the
  source. The build tools copy one source per artifact, so X2 is one file.

**Fixed contract the build tools check** (`prepare_miners.preflight_source`,
`validate_model_contract`, `prepare_six_miners.literal`):

- `BUILD_FAMILY = 'mixed_adaptive'` and
  `IMPLEMENTATION_ID = 'mixed_adaptive.joint_frontier.v1'`, each a single
  top-level literal assignment;
- exactly one top-level class named `InferenceModelPolicy`, with single literal
  assignments of `LIGHT` (`anthropic/claude-haiku-5.5`), `SPECIALIST`
  (`anthropic/claude-sonnet-5`) and `FALLBACK` (`openai/gpt-6-luna`), and an
  `OPENROUTER_CONTROLS` dictionary with exactly those three name keys and the
  values `{'enabled': False}`, `{'enabled': False}` and `{'effort': 'none'}`.
  No other model or provider literal may appear anywhere, prompts included;
- exactly one synchronous top-level `agent_main`;
- strict UTF-8 below 900,000 bytes. X2's own target is at most 600,000 bytes;
- imports and calls:
  - no `os` except `getenv`/`environ`;
  - no `subprocess`, sockets, `http`, `urllib`, `requests`, `base64`, `codecs`,
    `zlib` or `pickle`;
  - no `eval`, `exec`, `__import__` or `open`;
  - no encoding or packing;
- none of the forbidden table names, and none of the class names the
  independent-bundle check rejects (`LivePlan`, `StrategyEngine`,
  `DecisionEvidence`).

The pre-check does not run these checks today, so a contract test on `x2.py`
is a prerequisite (section 9.6).

**Harness contract.** It is shared by the R16 `run_engine` and the R19
runners:

- `from src.agent.proxy_client import ProxyClient` at module level;
- module-level `time` and `ProxyClient`, looked up at call time and never bound
  locally, because the harnesses replace `module.ProxyClient` and
  `module.time`;
- `run_episode(problem_data, family=BUILD_FAMILY, *, telemetry=None)`
  returning the dialogue list, and `agent_main(problem_data)` calling it.

### 2.2 Top-level layout

The file is written in the order below. Every unit is reachable from
`agent_main` in the offline honest run, and the build records that (section
7.4). Units marked (X2-2) are added in the second package; X2-1 leaves no
unreachable stub for them.

| § | Top-level unit | Responsibility |
|---|---|---|
| A | Header | Docstring, `BUILD_FAMILY`, `IMPLEMENTATION_ID`, imports, `ProxyClient` import. |
| B | `Route` | One path into observed JSON: built from a model proposal or a code locator, resolved against an observation into a value or *unbound*. An empty or null slot is unbound. Equality and display for citations. |
| B | `Amount` | A decimal amount with its literal unit and scale. Comparison is defined only between identical literals after code folds; a store-declared unit counts only when the request uses the same literal. |
| B | `Grade` | The evidence grades of a cell (section 4.2) and how they combine. |
| C | `SourceText` | Text split into sentences, clauses and tokens with character spans; token classes (function word, cue, number, unit, content); verbatim-span lookup with the tolerance of section 5.8; the token-level ownership map. Used for the request and for each shopper reply. |
| C | `MoneyGrammar` | The single reader of money statements (budget, ceilings, floors, ranges, "under", "or less", "not a cent over"): amount, inclusivity, literal unit, basis (unit price or payable total) and scope (item or basket). |
| C | `Charter` | Code reading of the source: the budget interval (through `MoneyGrammar`), step and message limits, the stock clause, the decline rule, approval, authorisation, notification and explanation sentences, price superlatives, stated counts, negation and exclusion cues. It claims its cue tokens. |
| D | `Toolbox` | Tool roles, effects and argument slots derived from schemas and descriptions; paging arguments; the message tool; terminal roles; `requires_cart`; the search tool's declared matching rule (section 4.2, "Coverage"). It validates ROLES proposals and never lets one override a role code derived with certainty. |
| D | `PathBook` | Observation routes per tool shape (tool name plus the sorted top-level keys). The SHAPE proposal is verified against the observation; a failing route is replaced by the unique code witness or left unbound. Cart lines and total paths are included. |
| E | `InferenceModelPolicy` | Approved roles and controls, pin, Sonnet cap, routing table, upper-bound spend reservation and call cap (section 5.4). Mandated name and constants; X2's own methods. |
| E | `Wire` | Transport over `ProxyClient.post_verbose` for environment steps and inference posts: timeouts from the deadline, identical-envelope retry, delivery-unknown, binding and step echo checks, key-exhaustion predicates. |
| E | `Mend` | A citation record: purpose, cited paths (up to three), values, source words and rule. It is raised by validators and carried through the repair route. |
| E | `Interpreter` | The prompt registry (section 6), request building per purpose with its `purpose` and `target`, the single-JSON-object rule, the D1 repair route, patch and echoed-envelope merge by `ref`, the diff check and the call telemetry. |
| F | `Brief`, `BriefShaper` | The typed request model (items, musts, spend, aim, ties, deal, backups, duties, unclear), the real-shape normaliser, reconciliation with the Charter, partial settlement, and `Mend` citations (section 5.8). |
| F | `DutyLedger` | Procedures: phases, dependencies and done-records keyed by basket signature and semantic revision; the decline rule as a terminal procedure; limits excluded. |
| G | `Offer` | One observed listing or variant: key, fields, price `Amount`, stock, seller, parent and variant links, source step, freshness stamp. |
| G | `Coverage` | Search chains per item and literal: query, declared matching rule, pages, cursors, declared totals, rows seen, end proofs and truncation cues. |
| G | `StoreSketch` | The store profile: categories and field vocabulary seen, outcome (single, mixed or unknown), confidence and revision. In X2-1 it only orders gaps; it never creates or proves a requirement. |
| G | `Ledger` | Offers, cells, coverage, cart, measured payables, the source journal, the **semantic revision** and the **freshness stamps** (C7), change detection and the store sketch. It is the only mutable world state. |
| H | `WorkMeter` | Counts frontier work (node expansions and support probes together) against 20,000 per decision; records totals and truncation. |
| H | `Frontier` | Domains, support propagation, best-first basket search with sound bounds, objective comparison and joint checks; tier admissibility and deals (X2-2). Returns a `Decision`. |
| H | `Decision`, `Gap` | The frontier's result (READY, ABSENT or OPEN, with basket, rivals, reason, semantic revision and work record) and its typed gaps (section 4.3). |
| I | `Questioner` | Builds every shopper message in code: identity questions naming up to three candidates, comparison, binding, disclosure, approval, reapproval and revision confirmation. Assigns message costs. |
| I | `ReplyReader` | The code-literal whole-reply yes or no (D.2); otherwise the REPLY prompt; quote checks; **code-computed residue** (R5); revision confirmation gaps; atomic revisions of the Brief. |
| I | `Arbiter` | Ranks gaps by band, decisiveness and cost under the step, message (approval and reapproval), time and spend reserves; keeps the tried-set by semantic revision; runs the stall ladder (section 5.10) and the disclosure rule (section 5.9). |
| I | `Broker` | Renders a chosen gap into one concrete tool call. Arguments are bound by slot from the selection and the Charter; decline notes and procedure texts are built in code. |
| I | `Seal` | Checks at effect time (message, cart change, purchase, decline), by revision-stamped reuse (C8): the READY decision's semantic revision equals the ledger's, plus the checks that belong to the effect (section 5.5). It never re-derives the frontier. |
| J | `FrontierLoop` | The controller: event queue, handlers, decision cadence, termination and telemetry (section 3). |
| K | `run_episode`, `agent_main` | Envelope validation, policy construction, loop run, outcome classification without raw text; never raise. |

### 2.3 Building `agent_v2.py`, and what the tooling needs

**What `prepare_six_miners.py` does today:**

- **Slots.** It builds exactly two slots per family from `build.FAMILIES`:
  - `repaired_primary` (`agent.py`), verified against the primary registry;
  - `independent_alternative` (`agent_v1.py`), from
    `implementations/<family>/alternate.py` with `ALTERNATE_IDS[family]`.
- **Per-candidate checks:** `preflight_source`, `validate_model_contract`, the
  `BUILD_FAMILY` and `IMPLEMENTATION_ID` literals, and committed provenance of
  every input.
- **Set checks.** It hard-codes 6 distinct preflight hashes and 6 distinct
  normalised architecture hashes.
- **Manifest.** It writes `candidate_count: 6`, `candidates_per_family: 2` and
  `filenames: [agent.py, agent_v1.py]`.

So `agent_v2.py` cannot be built today.

**Builder change (open question 1, settled).** `prepare_six_miners.py` is
extended for the builder owner:

1. A mixed-family child-slot table: slot `child_x2`, filename `agent_v2.py`,
   source `implementations/mixed_adaptive/x2.py`, identity
   `mixed_adaptive.joint_frontier.v1`. The loop builds it after the two
   standard slots, with the same checks, and writes it like an alternate.
2. Replace the two literal 6 checks with the number of candidates built (7).
   Keep both distinctness checks over all of them. The frozen S and M bytes
   are only re-verified, never rebuilt.
3. Manifest fields:
   - `candidate_count: 7`;
   - a per-family `candidates_per_family` (2, 2, 3);
   - per-family `filenames`.

   The input bindings gain `x2.py` automatically.
4. `candidate_structure.py --manifest` then includes the row
   `mixed_adaptive.child_x2` with no change to the tool.

The builder must change anyway for X1 v22's identity selector. The change goes
to the conflict forecast (plan section 6.1): `tests/test_six_candidate_build.py`
asserts the count, the six hashes and that only the three `agent_v1.py` files
change, and its fixture must write a minimal `x2.py`.

The R19 runners stage committed sources, so the builder slot is needed only
before the first freeze.

**Tooling items** (owned by the gate and tooling passes; the full timing table
is in section 9.6):

- **Replay site rule (R9).** `tests/r19_real_replay.py` gets `SITE_RULES["X2"]`
  keyed by purpose and target (section 6.1), plus its first-stage and exit
  sites. It is frozen before X2-1's paid run.
- **Mixed worlds.** X2's honest responders for the r16 and r17 families are
  registered at import in `tests/r19_mixed_worlds.ENGINE_SLOTS`.
- **Paid runner.** `paid_eval.py` gets an X2 row. Its `--slots` choices are
  the `ARTIFACTS` keys, `--path` rejects unknown slots, and staging reads
  `git show <build>:<path>`, so the X2 source must be committed.
- **Pre-check (R10a).** Step 3 of `precheck.py` must also *fail* on shared long
  text and shared prompt paragraphs for every X2 pair. Today it fails only on
  new identical functions.
- **No `ENGINE_FILES` edit (R10b).** `tests/r16_live_worlds.ENGINE_FILES` is
  not edited. Every R19 runner loads engines by explicit path, and
  `tests/r16_live_worlds.py` is the frozen R16 harness.

## 3. Control loop

### 3.1 State

`FrontierLoop` owns these objects, and no other unit holds world state:

- `charter`, `brief` and `duties` (the source side);
- `toolbox` and `pathbook` (the interface side);
- `ledger` (the world side), with two counters:
  - the **semantic revision**, advanced only when a fact the frontier reads
    changes: a value, a price, stock, the cart, a cell, a revision of the
    Brief or a duty record;
  - **freshness stamps** per offer, advanced by every read, including an
    unchanged re-read (C7).
- `meter`:
  - steps used and the source step limit;
  - messages used and the source message limit;
  - inference calls, spend and reservations;
  - the deadline;
- `queue` of pending events;
- `tried`: gap signatures attempted at the current semantic revision;
- `decisions`: the work and verdict record of every frontier decision.

### 3.2 Events

| Event | Raised by | Handler effect |
|---|---|---|
| `Begun` | `run_episode` | The Charter reads the source, the Toolbox derives roles, `SourceText` is built, and the opening observation is ingested (shopper-authored opening claims become confirmation gaps, never requirements). |
| `RolesNeeded` | `Toolbox`, when a role the task needs (search, inspect, buy) is unresolved | The ROLES prompt once, **before BRIEF** (R9 order); code validates the proposal. |
| `BriefNeeded` | after roles are settled | The BRIEF prompt through the D1 route; `BriefShaper` normalises, reconciles and settles partially (C1). It raises `BriefSettled`, possibly with debts, or `BriefUnusable` (no item with a valid `named_as`). |
| `Observed` | `Wire`, after a step | Splits into the specific events below; `finished=true` raises `Finished`. |
| `RowsSeen`, `ListingOpened`, `CartSeen`, `PayableSeen` | `Observed` | SHAPE once per new tool shape, then `PathBook` routes. Offers, coverage, cart and payable are updated, and code-decidable cells are graded. A changed fact advances the semantic revision and raises `StoreChanged`; an unchanged re-read advances freshness only. |
| `ShopperSaid` | `Observed` on the message tool, or a delivered shopper path | `ReplyReader`: the literal yes or no in code, else REPLY, then the code residue; revisions wait for confirmation (section 5.9). |
| `ToolRefused` | `Observed` with an error observation | The gap is marked tried at this semantic revision; a declared no-execution answer is recorded as such. |
| `StoreChanged` | `Ledger` diff | Selection, payable, approval and done-records of affected baskets are invalidated. |
| `JudgeDue` | `Ledger`, before a decision | Listings in live baskets with fields still unbound for an open must, or with undecided membership, are judged in one batched JUDGE call. |
| `Tick` | queue empty | Decide, choose and dispatch (section 3.3). |

### 3.3 One cycle

1. Pop events until the queue is empty, applying each handler. Interpretation
   calls happen here: ROLES before BRIEF, SHAPE and REPLY on arrival, and JUDGE
   lazily before a decision, only for live baskets.
2. If the semantic revision changed, or the last gap failed, run
   `Frontier.decide` once. It is bounded by `WorkMeter` (20,000), and the
   decision is recorded with its revision.
3. `Arbiter` picks one gap from the decision under the step, message, time and
   spend reserves, skipping gaps tried at this semantic revision.
4. `Broker` renders the gap into one concrete tool call; `Seal` checks it at
   effect time.
5. `Wire` dispatches it as exactly one environment step and enqueues
   `Observed`.

A decision therefore runs at most once per environment step, plus once after
the Brief settles. Total frontier work per episode is bounded by decisions ×
20,000.

### 3.4 Transitions

```mermaid
stateDiagram-v2
    [*] --> Begun
    Begun --> Stopped: invalid envelope, unsupported provider or pin
    Begun --> Briefing: charter read, roles derived (ROLES if needed)
    Briefing --> Stopped: no item with a valid named_as after the D1 route (no world action)
    Briefing --> Cycling: brief settled, possibly with cited debts
    Cycling --> Cycling: events ingested, decide, one gap closed by one step
    Cycling --> Finished: purchase or decline accepted (finished=true)
    Cycling --> Stopped: no admissible gap, budget, deadline, spend or no progress
    Finished --> [*]
    Stopped --> [*]
```

A Brief with debts still reaches `Cycling`, so discovery and evidence are
gathered (C1). A debt blocks READY and ABSENT; the only debt that blocks world
action is an unusable item.

### 3.5 Termination

| Condition | Outcome recorded |
|---|---|
| `finished=true` after a purchase or decline | `finished` |
| No admissible gap: every gap is tried at this semantic revision, unaffordable in steps, messages or spend, or blocked by `Seal` | `stopped`, with the decision's reason (for example `unknown support retained`, `inventory scope incomplete`, `brief debt` or `unsupported in this package`) |
| Remaining steps below the commit path of the incumbent | `stopped: step reserve` |
| Deadline (270 s from start, with an 8 s dispatch margin and per-call timeouts derived from the remaining time) | `stopped: deadline` |
| Spend reservation refused, call cap reached, or definitive key exhaustion | Text interpretation stops. Code-only gaps (reads, commit of an already-certified basket) may continue; a reply that needs interpretation blocks commit. |
| Two consecutive decisions at an unchanged semantic revision with no untried gap | `stopped: no progress` |
| Delivery unknown on an environment step | `stopped: delivery unknown`. An alternative action is never dispatched at that step. |

No exception leaves `run_episode`. Each is classified into a stage reason with
no raw request or product text.

### 3.6 Contrast with the siblings and the M1 source of ideas

| Aspect | X0 (planner-guard) | X1 (transaction menu) | M1 (frozen, ideas only) | X2 (frontier event loop) |
|---|---|---|---|---|
| Who proposes the next action | LLM planner work queue, then the LLM actor's tool call | One LLM call per step: `next` plus at most four `next_candidates` | A fixed precedence cascade inside one long `run()` method | The frontier's typed gaps, ranked by `Arbiter`; no model proposes actions |
| Checking | `LivePlan.guard` on each proposal; code fallbacks after refusals | Each candidate previewed on a deep copy; `progress` ranks; per-step debt checklist | Ad hoc checks inside the cascade | `Seal` checks revision-stamped decisions and effect-specific facts on code-rendered actions; a refusal is a defect, recorded |
| Model calls | Planner, actor, repairs: about 25 per episode in run 3 | One or more per step | Compile, relate per opened listing (up to 8 after a search), reply | ROLES rarely; BRIEF once; SHAPE once per tool shape; JUDGE batched and lazy; REPLY per reply that is not a literal yes or no |
| State | `LivePlan` plus nested closures inside `run_episode` | `TransactionWorkflow` reinstalled from each proposal | `FrontierLedger` plus `BasketFrontierAgent` | About 25 small classes; `Ledger` is the only mutable world state |
| Loop shape | Refresh plan, prioritise work, actor, guard, deliver | Infer, install, choose, check, deliver | Ordered if-chain, frontier mid-chain | Event queue, decide, choose gap, render, seal, step |

### 3.7 Expected trace on a public goal

For t-0040fbe66b (router, 5V, on the shelf, 1500 US cents inclusive, cheapest,
3 messages, 38 steps) in the R16 LiveWorld with the "complete" search
description:

1. The Charter owns the budget, the limits, the stock clause, the decline rule
   and the price superlative (aim `lowest_total`). One BRIEF call gives the
   item ("Routers") and one must ("input voltage", 5V).
2. Step 1 searches the source literal "Routers". SHAPE learns the search rows.
   The tool's declared matching rule ("every listing whose name, aisle_name or
   brand contains all the words") makes the chain a coverage proof once it
   ends. Rows over 1500 US cents fail by code.
3. The chain is paged to its declared end, because the cheapest eligible row is
   on page two by construction of the catalogue.
4. Listings are opened in price order while one could still beat the
   incumbent. SHAPE runs once for the detail tool. Stock and voltage are
   decided by code on the whole field value. Membership is judged lazily, and
   a JUDGE "yes" counts only with "Router" words in its quote.
5. The cheapest row overall is "Qidor Router Cleaning Kit" (aisle "Routers
   Accessories", 300 cents). Its membership stays OPEN, because a JUDGE "no"
   never prunes alone. As a cheaper open rival it blocks READY, so one identity
   question naming up to three candidates settles it with the shopper.
6. READY then follows, and the certificate gaps: refresh if stale, cart and
   measure if the purchase needs the cart, then buy.

Expected: 6-10 steps, 1 message, 5-8 model calls.

## 4. Data model

### 4.1 Source side

| Entity | Fields | Checks |
|---|---|---|
| Token | text, span, class (function word, cue, number, unit, content), owner or none | `SourceText` |
| Charter fact | kind (`budget`, `step_limit`, `message_limit`, `stock`, `decline_rule`, `approval`, `authorise_before_search`, `notify`, `explain`, `price_superlative`, `count`), value, span, cue tokens | Code only |
| Item | `ref`, `named_as` (verbatim request words), `count` and its words, `optional`, choice group | `named_as` must be a span of the request, matched with the tolerance of section 5.8. A count above one must be stated in the item's own words. |
| Must | `ref`, item, `about` (shopper words), `test`, value, unit, `words`, `firm` | `value ⊂ words`, `unit ⊂ words`, polarity equal to the Charter cue, `words` a verbatim span. A must binds to a listing field only per listing (section 4.8). |
| Spend | amount, literal unit, `words` | Checked against the Charter's `MoneyGrammar` reading. The operator is never taken from the model. |
| Aim | kind (`lowest_total`, `ranked`, `tradeoff`, `any`), criteria, `words` | A Charter price superlative requires `lowest_total`. When the Brief omits the aim, the Charter supplies it (open question 6). A conflicting Brief aim is a debt. |
| Tie, Deal, Backup | As in sections 4.4 and 4.6 | X2-1 installs none: each is a cited "unsupported in this package" debt (section 8.4). |
| Duty | kind, phase, dependencies, `say` (verbatim words to send, if the source gives them), `words` | Reconciled in `DutyLedger` (section 5.6). |
| Debt | entity path, rule, source words, blocks (READY and ABSENT, or world action for an unusable item) | `BriefShaper` (C1) |

**Ownership (R3).** Ownership is held per token, not per clause or span:

1. **What an entity owns.** Inside its `words` span, an entity owns only the
   tokens its own fields account for, plus function words:
   - a must: value, unit, `about` and its polarity cue;
   - an item: `named_as` and count words;
   - a Charter fact: its cue tokens;
   - a duty or aim: only its own cue words.
2. **`unclear` owns nothing.** Its entries are recorded for repair and
   telemetry.
3. **Restatement.** A token equal, after folds, to a value, `about` or
   `named_as` that another entity owns is owned as a restatement anywhere in
   the request.
4. **Narrative.** A clause with no binding cue and no owned token is narrative.
   Narrative and joining fragments carry no obligation.
5. **Source debt.** A clause holding a binding cue (number, unit, negation,
   exclusion verb, modal requirement word, comparison or money word) that no
   entity accounts for is a source debt. It is cited in the Brief route, and if
   it remains it blocks READY and ABSENT.
6. **Open domain.** Every other unowned content token stays visible to the
   runtime open-domain check (section 4.3). Such a token blocks READY and
   ABSENT when it equals, after folds:
   - an observed field name of a live candidate of the item;
   - a word of an observed value on which the live candidates differ.

   The check is deliberately limited to these two forms, so that narrative
   words do not block every finish. C6 and X2-1's runs measure how often it
   fires.

**Known limit.** A dropped requirement is not detected by ownership when its
value occurs in no observation, or when every live candidate shares the value.
In the second case the dropped requirement cannot change the choice among the
live candidates. This is the same limit M1 recorded. It is a recorded witness
case (section 9.5), not a claim of safety.

**Calibration (C6).** Before the BRIEF prompt is written, `SourceText` and the
Charter run (no model) over the 30 public requests and the mixed set. Every
binding-cue clause that no honest Brief entity could own is listed, and the
cue and function-word classes are fixed so that no public goal is unfinishable
by construction. These classes are grammar only, never product words.

### 4.2 World side

| Entity | Fields |
|---|---|
| `Offer` | key (id, variant id); title; category; fields (observed name-value pairs); price `Amount` or unknown; stock (boolean, count or unknown); seller or unknown; parent and variant links; opened flag; source step; freshness stamp |
| Cell | (offer, item, must) or (offer, item, membership) → `Grade`; evidence: who decided (code on a whole value, a shopper answer, code corroboration), the bound field route, the semantic revision |
| `Grade` | `PASS`, `FAIL`, `OPEN`, and `PASS_AT_FINISH` (D.3, X2-2: valid only in the commit certificate, never pruning or demoting a rival) |
| `Coverage` chain | item, query literal, tool, the tool's declared matching rule (or none), pages seen, cursor or page arguments observed, declared total, rows seen, end proof (declared end, null cursor, rows seen equal to the declared total), truncation cue (relevance-ranked "top N", "up to N", reach shorter than the declared total) |
| Cart | lines (offer key, quantity) as last observed; dirty flag after any cart effect until re-read |
| Measured payable | basket signature, amount, literal unit, components (charges, discount) if observed, semantic revision, the step at which it is valid |
| `StoreSketch` | categories and their counts; field names seen per category; outcome (single, mixed or unknown); confidence; revision |

**Code folds.** These apply to every comparison, whoever bound the field:

- case;
- typographic quotes and dashes;
- runs of whitespace;
- hyphen, slash and space between words;
- a space between a number and its unit ("5 V" is "5V");
- a regular plural suffix on a word.

**Number-unit parse.** A number followed by a unit token, compared only with
an identical unit literal after folds. There is never a unit conversion. A
list value is compared element by element.

**Cells (R1).** Every must cell is decided by code on the **whole observed
value** at a bound field route:

| Test | `PASS` | `FAIL` (a difference code proves) | `OPEN` |
|---|---|---|---|
| `same` | Folded values equal; or number-unit pairs equal | Same unit literal with a different number; or, for text, neither value's word set contains the other's | One value's words contain the other's (for example "large serve" against "large serve pack"), or the value cannot be parsed |
| `not` (exclusion, R2) | Same unit literal with a different number; or, for text, neither value's word set contains the other's after folds | Folded values equal, or number-unit pairs equal | Either value's words contain the other's words. A model "different" label never changes this |
| `below`, `at_most`, `above`, `at_least` | Number-unit comparison holds with an identical unit literal | It fails with an identical unit literal | No number, or a different unit literal |
| `among` | The value is `same`-equal to one member | Code proves a difference to every member | Otherwise |
| `includes` | The observed value contains the required phrase with word boundaries | Every list element, or the whole text, proves a difference | Otherwise |

- **What the model contributes.** JUDGE contributes only the binding: `at` (a
  field of that listing) and `seen` (verbatim words of that field's value,
  with the `key: value` tolerance of C2). Code then reads the whole value at
  `at` through `PathBook`. The model's `seen` fragment and its `meets` or
  `misses` label never decide a cell.
- **Containment.** It exists only as D.3 in X2-2 (section 5.11): one
  direction, finishing only, as the plan states it.
- **Examples.**
  - "round toe" against `toe_style: "square toe"` is a proven difference, so
    `FAIL`, whatever words a model quoted.
  - "5V" against "5 V" folds equal, so `PASS`. It never fails a true member.
  - t-58da11237f: the excluded "2 pin" against the observed "3 pin" is a
    number difference with the same unit, so the exclusion passes. The
    observed "type 2 pin" against the excluded "2 pin" contains it, so the
    cell is `OPEN`.

**Membership (R4).**

| Source | Membership result |
|---|---|
| Code | `PASS` or `FAIL` only through the R17 category rule: a category mismatch is non-membership evidence only when the store declares an exact, exclusive shelving category, and similar wording never proves membership |
| JUDGE "yes" | `PASS` only when `is_words` are verbatim listing words (title or category) that contain the `named_as` head words as a phrase, after folds |
| JUDGE "no" | `OPEN`, marked first in the identity-question order |
| A shopper identity answer, or code corroboration under the category rule | `FAIL` |

ABSENT and decline never rest on a model membership "no".

**Limit.** A grounded JUDGE "yes" is still a model judgement. On an
accessory-like listing whose title contains the `named_as` words (for example
"Router Cleaning Kit"), only a shopper identity answer is stronger evidence.
X2-1's paid run measures this, and the gate is 0 wrong orders.

**Coverage (R7).**

1. A chain has **ended** on a declared end, a null cursor, or rows seen equal
   to the declared total. An ended chain proves only the listings its query
   matched, under the tool's **declared** matching rule.
2. An item's inventory is **complete** only when both hold:
   - the search tool declares its matching rule over the whole store (for
     example "every listing whose name, aisle_name or brand contains all the
     words of free_search_for is returned");
   - an ended chain exists for the item's own source literal, the `named_as`
     words. With `or` alternatives, there is one ended chain per
     alternative.
3. Otherwise the reason is `inventory scope incomplete`. A relevance order or a
   truncation cue never proves completeness, and continuation wording is never
   coverage authority.
4. The rule fails closed on the R16 "plain" ("Returns a few matching listings
   and a token …") and "opaque" ("Look up goods.") descriptions. There, X2
   never declines and never reaches READY for `lowest_total`. This is a
   recorded completion cost, kept for zero wrong orders and declines. `any`
   aims do not need coverage for READY (section 4.3).

### 4.3 Frontier side

**Domain.** For each item, a domain holds:

- the offers whose membership cell and every firm unary cell is not `FAIL`;
- whose price unit is not incompatible with the spend literal;
- plus *absent* for an optional item.

An `OPEN` cell keeps its offer in the domain, and a model label alone can never
make a cell `FAIL`.

**Support propagation.** Pairwise joint checks (shared stock in X2-1; same
seller and ties in X2-2) remove an offer only when it has no partner whose
joint check is not `FAIL` in a neighbouring domain that is already a
singleton. An `OPEN` result counts as support. Each probe costs one work unit.

**Node.** A partial basket (item → offer or absent) in a fixed item order
(smallest domain first). Its key is (tier ranks in X2-2, objective lower bound,
count of `OPEN` cells, insertion order). Popping and expanding a node costs one
work unit.

**Sound lower bound** for `lowest_total`:

- the sum of assigned line prices × counts, plus, for every unassigned item,
  the cheapest known price in its domain × count;
- an unknown price counts as 0, and unknown charges count as 0;
- in X2-2, minus the most favourable deal discount any completion could
  receive.

The bound never exceeds the true payable of any completion. It prunes only when
strictly greater than a certified incumbent's value.

**Leaf.**

- `PASS`: every cell passes, the joint checks pass, and the payable is known and
  inside the Charter spend interval. The leaf is a candidate.
- `OPEN`: some cell, joint check or payable is open. The leaf is retained as a
  rival.
- `FAIL`: the leaf is discarded.

**`WorkMeter`.**

- Expansions and probes count together against 20,000 per decision (open
  question 8).
- On reaching the bound, the search stops and the decision is OPEN with reason
  `work bound`, keeping the incumbent and the retained rivals. It is never
  READY.
- Each decision records expansions, probes, the total and `truncated` in a
  `frontier` telemetry event, and the episode records the maximum.

**`Decision`.** It has a state, the incumbent basket, the rivals, a reason, the
gaps, the semantic revision and the work record.

- **READY**, in every case:
  - an incumbent exists;
  - no Brief debt and no unsupported entity is open;
  - no revision or reply residue is pending;
  - no open-domain token (section 4.1) applies;
  - the search was not truncated.

  Then, per aim:
  - **`lowest_total`:** no retained rival could beat it, and every item's
    coverage is complete (section 4.2);
  - **`any`:** the disclosure rule (section 5.9) has finished or is
    unaffordable.
- **ABSENT:**
  - every item's coverage is complete;
  - every leaf is `FAIL`, each through a code-proven difference, the Charter
    spend, a shopper answer or the category rule, never a model membership
    "no";
  - no rival is retained;
  - no debt is open.
- **OPEN:** everything else, with typed gaps.

**`Gap` kinds:**

| Gap | Closes | Step cost | Message cost |
|---|---|---:|---:|
| `Discover(item, literal, page)` | A coverage gap | 1 | 0 |
| `Open(offer)` | An unread rival, incumbent, or (under `any`) further candidate listing | 1 | 0 |
| `Ask(question)` | Identity (up to three offers), comparison, binding, disclosure or revision confirmation | 1 | 1 |
| `Refresh(offer)` | A selected line whose freshness predates the last question, cart change or store change | 1 | 0 |
| `Stage(lines)` | Cart differs from the basket (add or remove) | 1 per line | 0 |
| `Measure(basket)` | Payable unknown for the basket | 1 | 0 |
| `Perform(duty)` | A due procedure (notify, authorise, explain) | 1 | 1 if it is a message |
| `Approve(basket)` | The approval duty bound to this basket and payable, including reapproval | 1 | 1 |
| `Buy(basket)` | Purchase | 1 | 0 |
| `Decline(proof)` | Decline, with the decline rule's text | 1 | 0, or 1 if it messages |

### 4.4 Joint constraints

- **Shared stock and quantity (X2-1).** Lines on the same physical offer sum
  their counts against a numeric stock. A boolean stock with a count above one
  is `OPEN` unless the tool contract states availability for the count. The
  quantity argument always comes from the Charter or Brief count, never from a
  model action.
- **X2-2 additions:**
  - **same seller:** all lines share an observed seller, and an unknown seller
    is `OPEN`;
  - **`same_value` and `compare` ties:** relations between items' fields,
    under the cell rules of section 4.2;
  - **`pick` groups:** choose between a minimum and maximum number of items
    from a set, using *absent*;
  - **deals (vouchers):**
    - eligibility per line;
    - a threshold on the eligible subtotal with the source's inclusivity;
    - a cap, the same-seller flag, and must-apply;
    - a payable that includes a deal is accepted only when the store measures
      it for exactly that basket, or when every component is known and no
      charge is undeclared.
- **In X2-1**, a tie, pick group or deal in the Brief is a cited "unsupported
  in this package" debt. It blocks READY and ABSENT and is never ignored.

### 4.5 Objectives

- **`lowest_total` (X2-1):** minimum payable over the basket, or per item when
  the source scopes it per item.
- **`any` (X2-1):** a certified candidate in frontier order. READY only after
  the disclosure rule (R11): while messages remain beyond the approval,
  reapproval and finishing reserves, and steps remain beyond the commit path,
  `Arbiter` adds `Open` gaps for further live candidates until two certified
  candidates exist or coverage ends. Then one disclosure question may follow
  (section 5.9).
- **`ranked` and `tradeoff` (X2-2):**
  - `ranked` is lexicographic order over criteria;
  - `tradeoff` chooses a candidate only when it is proven non-dominated against
    every rival, including `OPEN` rivals;
  - in X2-1 both are cited "unsupported in this package" debts.
- **Price superlative.** A Charter price superlative requires `lowest_total`.
  An unknown or omitted Brief aim takes the Charter's reading, and is never
  treated as `any` (X18-1).

### 4.6 Fallback tiers and selected-offer loss (X2-2)

- **Ranking.** Each item's offer gets the lowest tier whose musts all pass. Tier
  ranks are the first key of the search.
- **Admissibility.** A basket using tier k for an item is admissible only when
  every tier below k is proven ABSENT for that item under the coverage and
  ABSENT rules.
- **Selected-offer loss.** A loss trigger in the source authorises one switch:
  when the committed tier-0 offer is observed unavailable, only the tier the
  trigger names becomes admissible for that item.
- **In X2-1**, backups and loss triggers are cited "unsupported in this
  package" debts.

### 4.7 Money intervals

`MoneyGrammar` reads every money statement into one interval form:

- the lower and upper amounts, each with its inclusivity;
- the literal unit;
- the basis (unit price or payable total);
- the scope (item or basket);
- the span.

The budget is the interval with only an upper bound.

- **X2-1** reads every budget form of the 30 public sentences. Floors and
  ranges may be a cited money debt in X2-1.
- **X2-2** reads "costs at least N", ranges, "under N" (strict), "N or less"
  and "no more than N".

**Ambiguity.** An unresolved relation is a money debt and never defaults to an
inclusive ceiling. "USD", "US dollars" and "dollars" stay distinct, and an
ungrounded "cents" is not "US cents".

### 4.8 Requirement-to-field binding

A must is written in the shopper's words (`about`, for example "input
voltage"). It binds to a listing field per listing:

- **by code**, when a normalised field name equals `about` or contains all its
  words;
- **by JUDGE**, when the verdict's `at` names a field that exists in that
  listing and its `seen` words are that field's value.

A must never names a store field before a listing shows one, so a guessed
field cannot block or bind anything. When no listing has a field for a must,
the cell stays `OPEN`, and a binding question is a gap only if it is decisive.

## 5. Common parts, written in X2's own structure

Each part meets the shared contract (R18 section 9 rule 1) through X2's own
mechanism. The sibling forms X2 must not resemble are named in section 7.2.

### 5.1 Tool discovery, interface roles and the X2-1 query rule (`Toolbox`)

- **Roles from code.** Code reads each tool's schema and description and
  assigns one of: search, inspect, price check, basket add, basket remove,
  basket view, message, buy, decline, other.
  - Cues are tool-verb cues only, never product words.
  - Argument slots (query, item id, variant id, count, lines, text, page,
    cursor) come from property names, types, `required` and description words.
  - The search tool's declared matching rule is recorded for coverage.
- **Terminal roles.**
  - Buy requires one affirmative purchase effect and no decline or negation
    cue. A decline-worded tool is never buy (M-R11).
  - `requires_cart` is true when the buy tool takes no line arguments, or its
    description says it buys the basket (M-R2).
- **ROLES prompt.** It is asked only when search, inspect or buy is ambiguous or
  missing, and **before BRIEF**. A proposal must name existing tools and
  arguments, cite verbatim description words, and pass the code's own polarity
  check. It never overrides a role code assigned with certainty.
- **The X2-1 query rule (C10).**
  - The query is the `named_as` source words, without leading articles.
  - A `named_as` holding "or" is split into alternatives, with one query each.
  - Never a placeholder, an invented term, a numeric-only literal, an
    excluded literal or the word "or".
  - Cursors and page numbers only from observations or the declared schema.
  - Wider query ladders (A.4) wait for X2-2.

### 5.2 Observation paths (`PathBook`)

- **Per tool shape.** At the first observation of a tool shape, SHAPE proposes
  routes:
  - rows, id, variant, title, category, price, unit, stock, seller, facts;
  - cart lines, line id, line count, total;
  - next cursor, more flag, declared total, page, pages;
  - reply text.
- **Verification** against the observation itself:
  - rows resolve to a non-empty list of objects;
  - ids are strings or integers in every row;
  - price is numeric;
  - stock is boolean or a non-negative number;
  - facts is an object;
  - a detail record's id equals the requested id.
- **On failure.** A failing route is replaced by the unique code witness, or
  left unbound with its cells `OPEN`.
- **Unit routes.** A unit route equal to the price route is unbound. A unit
  literal declared by a tool description is used only when the request uses
  the same literal.
- **Order.** The plan's order is kept in X2-1 (open question 10): SHAPE first,
  then verification, then the code witness.
- **Cost.** The result is cached for the episode, so there is one call per tool
  shape, typically 2-3 per episode.

### 5.3 Transport (`Wire`)

- **Environment step.** It posts `{**binding, step, action: {name, args}}` to
  `/environment/call`.
  - The response is accepted only with a boolean `finished`, an `observation`,
    a `step` equal to the sent step (when present) and an unchanged binding.
  - On a transport failure the identical envelope is re-sent once; a
    `replayed` answer is accepted for that step.
  - Otherwise X2 stops with *delivery unknown*, and never dispatches a
    different action at that step.
- **Inference.** It posts to `/inference/chat/completions`.
  - Timeouts come from the remaining deadline, at most 45 s.
  - 402/403 responses are key exhaustion only under the public definitive
    predicates.
  - A moderation 400 is a definite rejection.
- **Proxy access.** One `ProxyClient` per episode, built through the module
  name. `post_verbose` is used when available and `post` otherwise.

### 5.4 Inference policy (`InferenceModelPolicy`)

**Approved models and controls.**

- Only the three approved roles are used. The non-thinking control is sent on
  every request: `{'enabled': False}` for Haiku and Sonnet, and
  `{'effort': 'none'}` for Luna. Controls are never stripped to retry.
- A response is rejected when it has a `finish_reason` of `length`,
  `content_filter` or `error`, a refusal, reasoning content or reasoning tokens
  above zero, a leading `<think>` or `<analysis>`, or a served model other than
  the requested one (an 8-digit date suffix is allowed).
- Observed reasoning quarantines that model for the episode.
- `SANDBOX_MODEL` is ignored. `INFERENCE_PROVIDER` must be empty or
  `openrouter`.

**Routing table (R19 D1)** for every purpose (ROLES, BRIEF, SHAPE, JUDGE,
REPLY):

1. First answer: **Haiku**.
2. If the answer was delivered but fails the single-object rule or validation:
   a **cited Haiku repair**, carrying the previous output, the cited paths and
   their source words.
3. If that fails (still invalid, an uncited failure, or the diff check
   refuses): a **cited Luna repair**, carrying the outstanding citation and the
   previous output it applies to.
4. A provider failure (transport, HTTP error, cut, filtered, refused, thinking)
   is not "delivered". The next model answers afresh, but still receives any
   outstanding citation.

At most three calls per purpose instance.

**Compile order (plan P1, C4).** The route constant chooses Haiku-first or
Luna-first. X2-1's 10-goal paid run is made once per order with two byte
variants that differ only in that constant. The chosen order is recorded, and
the other variant is discarded and never submitted.

**Sonnet (R6, open question 4).** Sonnet is in no default route, and the REPLY
fallback to Sonnet is removed. Sonnet is reachable only through
`ORO_MINER_MODEL_PIN=anthropic/claude-sonnet-5`:

- every call uses Sonnet, with `max_tokens` capped at 2500 and at most two
  Sonnet dispatches per episode;
- the spend reservation applies. A BRIEF on Sonnet reserves about $0.045, and
  the first call fits the guard;
- after the two-dispatch cap, interpretation ends. The episode continues with
  code-only gaps and normally ends in a safe stop.

A Sonnet pin is therefore a diagnostic setting, not a scoring configuration.
Any other approved pin is used for every call with no fallback model. An
unsupported pin stops before any call.

The R19 baseline supports leaving Sonnet out of the default routes: X1's 60
Sonnet calls cost $1.45 of its $1.69 for that run, with 0/30 correct.

**Spend guard (R6, true by construction).**

- **Upper bound per call.** Before each call, `InferenceModelPolicy` computes
  the call's upper bound at conservative per-token prices, the same as the R19
  paid runner's reserve:
  - prompt tokens are the payload bytes divided by 3;
  - output tokens are the request's `max_tokens`;
  - per token, input then output: Haiku $1.5e-6 and $7.5e-6, Luna $2.0e-6 and
    $1.2e-5, Sonnet $4.5e-6 and $2.25e-5.
- **Admission.** A call is admitted only when the episode's settled spend plus
  this upper bound is at most **$0.05** ($1.50 / 30).
- **Settlement.** A call settles at its reported `usage.cost`. A call with no
  reported cost settles at its upper bound.
- **Breach.** A reported cost above its reservation is recorded as a guard
  breach and ends inference for the episode.
- **Bound.** Each admitted call's real cost is at most its reservation, so an
  episode spends at most $0.05 and a run at most $1.50, whatever the model
  output.
- **Call cap:** 36 per episode.
- **`max_tokens` per purpose:** BRIEF 1600, ROLES 800, SHAPE 600, JUDGE 1200,
  REPLY 700.

### 5.5 Source-owned backstops and the seal

| Backstop | X2 mechanism | Enforced at | Refusal outcome |
|---|---|---|---|
| Budget | `MoneyGrammar` reads amount, inclusivity ("not a cent over" is inclusive) and literal unit from the source; the Charter interval is the only spend test the frontier uses. A missing, strict-flipped or relabelled Brief spend is a cited debt and never removes the bound. | Charter, `Frontier` leaf test, `Seal` (purchase) | Cited repair. If the source itself is ambiguous, a money debt, so no READY or ABSENT |
| Hard values (quote, unit, polarity) | Each firm must: `value ⊂ words`, `unit ⊂ words`, polarity from the Charter cues. Token-level ownership and the open-domain check detect a dropped hard clause (section 4.1). | `BriefShaper`, `SourceText`, `Frontier` | Cited debt; no READY or ABSENT |
| Objective | A Charter price superlative requires `lowest_total`. Canonical spellings fold onto it. A conflicting aim is a debt; an omitted one takes the Charter's reading. | `BriefShaper` | Cited debt |
| Quantity | A count above one must be stated in the item's words. `{value, unit}` is a count only for a count unit or the head noun of `named_as`. | `BriefShaper`; `Broker` binds the count argument | Cited debt |
| Procedure ledger | Approval, before-search authorisation, notification and explanation sentences are detected by the Charter independently of the Brief. Limits are limits; the decline rule is terminal, never pending. | `DutyLedger`; `Seal` | A due duty blocks the effect until done |
| Arguments and identity | `Broker` binds every argument by slot from the selection and the Charter. A fixed value must equal the source or the selection. Placeholders are never sent. | `Broker`, `Seal` (every dispatch) | Gap dropped and recorded |
| Terminal and cart roles | Buy only from one affirmative purchase effect; a decline tool is never buy; `requires_cart` and basket view or remove from schema and description. | `Toolbox`, `Seal` | Buy unavailable, so stop |

**The purchase certificate (C8).** `Seal` reuses the decision by revision stamp
and does not re-derive the frontier:

1. The decision is READY, and its semantic revision equals the ledger's.
2. Every line's freshness postdates the last question, cart change and store
   change (`Refresh` gaps otherwise).
3. The payable is measured or known in the spend literal at this revision.
4. Every duty due before buying is done for this basket signature.
5. Consent is bound to this signature and payable, when an approval duty
   exists.
6. The cart equals the basket, when `requires_cart` holds.
7. The tool is the buy role, and no argument is a placeholder.

### 5.6 The procedure ledger (`DutyLedger`)

- **Sources.** Duties come from the Charter (code-detected sentences) and from
  the Brief. A Brief duty must quote a source sentence. A Charter duty binds
  even when the Brief lost it (S-R5).
- **Phases:** before searching, after choosing, before the cart, before buying,
  before declining. Dependencies are by ref.
- **Done-records** are keyed by basket signature and semantic revision. A
  changed basket or payable reopens approvals and repeatable notices.
- **Messages.**
  - All texts are built in code from source words and observed facts (titles,
    ids, quantities, payable with its literal unit). They never echo model text
    (D.2).
  - A duty whose content code cannot produce is a debt that blocks the effect
    it guards.
- **Decline rule** ("Nothing found? Just say so, and don't offer a
  substitute"): the decline is the terminal procedure. Its note is code-built,
  names no alternative, and is preceded by any before-declining duty.
- **Reserves (C9).** While an approval duty exists, one step and one message
  stay reserved for the first approval, and another pair for a reapproval
  after any basket or payable change.

### 5.7 Repair (`Mend`, `Interpreter`)

- **Citations.** A validator raises `Mend` with every failing path found in one
  validation pass, up to three, each with its value, source words and rule
  (open question 5). Single-path and multi-path convergence are recorded
  separately.
- **Repair request.** The user payload carries the original view, its `purpose`
  and `target`, plus `repair`: the cited paths, the values, the source words,
  the rule and the previous output.
- **Answer forms** accepted as a repair:
  - the whole object;
  - an echoed envelope that contains the object, which is taken out of it;
  - a patch: an object keyed by the cited paths, or a partial object holding
    only the cited branch.
- **Merge by `ref` (C3).** A partial entity (one must, one item) merges into
  the entity with the same `ref`, never by list position. A patch of only the
  cited condition of one item was S0's measured convergence failure.
- **Diff check.**
  - The previous and merged outputs are compared outside the cited paths. Row
    collections are compared as multisets keyed by `ref`, and an absent, null
    or empty optional collection is one value.
  - Any other change refuses the repair, which moves to the next route stage
    with the same citation.
  - The merged result is then validated whole.
- **Echoes.** An echo of the input view instead of an answer is cited as
  "return your own answer object".

### 5.8 Real-shape acceptance (P2) and partial settlement

`BriefShaper` normalises shape and never meaning, in this order:

1. **Completeness.** Any `complete` or `coverage_complete` flag is ignored.
   Completeness is the token-level ownership map (section 4.1).
2. **Empty slots.** `[]`, `null` and `""` slots are unbound everywhere.
3. **Folds.** Stock, objective, limit and decline-rule spellings that the model
   adds anyway (`"on_shelf"`, `"in stock"`, `true`, `1`, `minimize_price`,
   `cheapest_fitting`, `{"type": "minimize_price"}`, a step count as a must)
   fold onto the Charter fact whose cue tokens lie in their `words`. Without
   such a fact they are a debt. Symbolic tests (`=`, `==`, `!=`, `<`, `<=`,
   `≤`, `>`, `>=`, `≥`) map 1:1 onto X2's test names.
4. **Units.** A unit spelling folds onto the source's own literal (`US_cent`
   becomes `US cents`). Scale and currency stay strict. "+/-" is never a unit.
   A value and unit split by the model ("5" + "V") are rejoined when the source
   literal is joined.
5. **Counts.** A count with a note beside it is still judged by the count rule;
   `{value: 1, unit: "pair"}` for a non-pair item is not a count.
6. **Ranks and references.** Integer ranks are sorted and dropped. A
   self-reference or a tool name as a reference is unbound. A string `"true"`
   or `"false"` value is a boolean only for a field observed as boolean.
7. **Placeholders.** A `named_as` that is not words of the request is cited
   (D1 route). It is never replaced by a code-chosen noun.
8. **Meaning checks stay.** A value not in its quote is refused even when every
   shape is accepted.

**Evidence tolerance (C2).**

- **Request spans** are matched modulo case, whitespace, typographic quotes and
  trailing punctuation.
- **Listing evidence** (`seen`, `is_words`) also accepts `key: value`
  composites: the key is checked as the field, and the value against the
  record with JSON quote marks dropped.
- **Basis.** In the R18 records, 2,930 of 3,059 evidence strings were verbatim,
  and 124 of the rest were such composites.

**Partial settlement (C1).**

- Entities that validate are installed.
- A failing non-item entity becomes a debt that blocks READY and ABSENT but not
  discovery.
- An entity X2-1 does not handle (ties, deals, backups, `ranked`, `tradeoff`)
  becomes an "unsupported in this package" debt, with the same effect.
- Only an unusable item (no valid `named_as`) blocks world action.
- **Basis.** An all-or-nothing first stage was the dominant measured failure:
  X1 reached no world action in 27 of 30 R19 baseline episodes, and M0 in 30 of
  30 in R18 run 1.

### 5.9 Decisive questions, disclosure and replies (P3)

**Budget.**

- The message limit is the Charter's source limit, also checked against any
  runtime `questions_remaining`.
- Every message counts: questions, approvals, notices, withdrawals and
  revision confirmations.
- The approval and reapproval reserves (C9) and the finishing reserve are kept.

**Question kinds**, built by `Questioner`:

| Kind | When it is a gap | Form |
|---|---|---|
| Identity | Membership `OPEN` for offers in live baskets, and decisive. Offers with a JUDGE "no" come first | One question names up to three candidates (title and id) and accepts letters or "none" |
| Comparison | A must cell `OPEN` after binding, decisive | "Does <whole observed value> meet '<source words>'?" for one listing |
| Binding | A must with no bound field, and a single plausible observed field | Whether the source words refer to that field and value |
| Disclosure | Section "Disclosure rule" below | Names the field and its observed values among the certified candidates |
| Revision confirmation | REPLY proposed an addition, drop, softening or change | Restates only that revision |
| Approval and reapproval | An approval duty is due for this basket and payable | Exact basket, ids, counts and payable with its literal unit |

**Order:**

1. approval, reapproval and revision confirmations;
2. identity and comparison questions that can flip the decision;
3. binding;
4. disclosure.

Within a band, the question that flips the most rival baskets per message goes
first.

**Disclosure rule (R11, one rule).**

- **When.** It applies when the aim does not single out one candidate: an
  `any` aim, or tied candidates under `lowest_total`.
- **Opening candidates.** While messages remain beyond the approval,
  reapproval and finishing reserves, and steps remain beyond the commit path,
  `Arbiter` adds `Open` gaps for further live candidates until two certified
  candidates exist or coverage ends.
- **The question.** If two or more certified candidates differ on an observed
  field that no must owns, one disclosure question names that field and its
  observed values.
  - It is asked at most once per item, and only after the decisive questions.
  - It is never asked about a field whose observed value, after folds, is the
    same across all live candidates (the shared-field rule, open question 14).
    An absent value counts as unknown, not as a distinct value.
  - The field asked is the one that splits the certified candidates most
    evenly.
- **The request cue.** A request that invites questions only raises the
  disclosure gap's rank among optional gaps; it never gates it.
- **Evidence.** The paid LiveWorld runs cannot measure this policy: the default
  world carries no hidden need, and both stated-eligible offers pass the
  oracle. Evidence comes from offline witnesses in the hidden-need variants
  (section 9.5).

**Replies (R5).**

1. **Literal.** A whole-reply literal yes or no, with an optional trailing full
   stop or exclamation mark, is read in code with no model call (D.2).
2. **Otherwise REPLY.** Every `words` must be verbatim in the reply, and value ⊂
   words.
3. **Residue in code.** `ReplyReader` computes the residue as the reply tokens
   that no `words` of the REPLY output owns, with the token-level ownership of
   `SourceText`. The model's `rest` is advisory only.
4. **Consent** from a non-literal reply needs both:
   - a yes that an owned span (`answer_words`) carries;
   - no unowned residue token carrying a binding cue.

   Otherwise consent is not granted, and the residue stays open: it blocks
   commit until clarified, or the run stops.
5. **Revisions.** `adds`, `drops`, `softens` and `changes` all create a
   revision-confirmation gap. A confirmation's yes binds only to that exact
   revision question; it is never purchase consent, and a property answer never
   approves a purchase.

### 5.10 Code-owned next step after stalls (P4)

X2 has no actor, so a stall means one of three things:

- a dispatched read returned an unchanged observation, which advances
  freshness but not the semantic revision;
- a tool returned an error observation;
- a reply left its question unresolved.

The gap is added to `tried` at the current semantic revision. Repeat reads of
identical arguments at an unchanged semantic revision are never scheduled,
except a `Refresh` the certificate requires.

**The ladder,** when no untried gap remains in the higher bands:

1. Open the next unopened listing of a live item, in observed store order with
   the `StoreSketch` prior.
2. Ask the decisive identity question naming up to three candidates.
3. Carry a READY incumbent into the commit path.
4. Stop with the decision's reason.

Two decisions at an unchanged semantic revision with no untried gap stop the
episode (`no progress`).

### 5.11 Finishing (D.1-D.3) and declining

**X2-1: the certified commit path.** It is D.1's gated finishing purchase:

- code-side source coverage of hard clauses (token ownership and the
  open-domain check);
- a present aim where the Charter has a superlative;
- the procedure ledger.

When the decision is READY, the commit path is just the certificate gaps
(section 5.5).

**Declining.**

- X2 declines only on an ABSENT decision (section 4.3), with the decline rule's
  procedure.
- Without proof it stops with scoped uncertainty and does not decline (R18
  section 4, W14).
- Restated limits and the decline rule are never pending procedures.

**X2-2: the boundary finish (R8).**

- **Scope.** It applies to `any` aims only. At the step or message boundary, a
  certified incumbent of an `any` aim is bought without the remaining optional
  gaps (further candidates, disclosure).
- **Minimum price.** For a minimum-price aim there is no boundary finish: X2
  buys only on READY, where no unread or unresolved rival could be cheaper.
- **Uncertified optimality.** A work-bound truncation, or incomplete coverage,
  never leads to a purchase under a minimum-price aim.

**X2-2: D.3, containment at finish only (R1).**

- It applies per property, with value ⊂ quote, to a must whose cell is `OPEN`
  after binding.
- The cell may become `PASS_AT_FINISH` when the whole observed value contains
  the required phrase with word boundaries.
- The privative guard applies, except when the required value is itself
  privative.
- It is never in the reverse direction, never bridges a number, a split value
  and unit, or "+/-", never applies to exclusions, ranks or bounds, and never
  prunes or demotes a rival.

**Plan order.**

- These items land in X2-2 only after X2 passes the offline gate on its own
  recordings: the boundary finish, D.3, A.4, D.4 and D.5 (open question 3).
- **What "passes" means for X2:** X2-1's recordings replayed with no scripted
  repair, with 0 wrong orders and declines, reproduce the paid verdicts.
- D.4/D.5 early cart, when added, requires a basket-remove tool.

### 5.12 Store changes and cart stockout recovery

The AGENTS.md "Cart stockout recovery" contract, in X2's form (X2-1 for single
items; the loss trigger in X2-2):

1. A `Refresh` of each exact SKU and count is a certificate gap after any cart
   change and before buying.
2. A changed price or stock advances the semantic revision and raises
   `StoreChanged`. The selection, payable, approval and done-records of
   affected baskets are invalidated.
3. An unavailable cart line becomes a `Stage` removal through the actual remove
   tool.
4. The frontier re-decides with every hard condition and the aim.
5. A fresh payable and a reapproval follow, within the reapproval reserve.

A purchase never rests on stale stock. Absence is never inferred from
incomplete inventory. A reservation or atomic-purchase guarantee is used only
when the tool contract states it.

### 5.13 Telemetry and records

Telemetry events: `inference_policy`, `roles`, `brief` (including the counts of
debts and unsupported entities), `shape`, `judge`, `reply`, `inference`
(purpose, stage, model, reservation, cost or unknown), `frontier` (decision
index, revision, expansions, probes, work, truncated, state, reason, rival
count, gap counts), `gap`, `seal_refused`, `store_changed`, `guard_breach` and
`episode`.

- No request, product or reply text, and no key, is ever emitted.
- Rows are capped per episode, and the count of dropped rows is recorded.
- Without a telemetry list, rows go to stderr as `{"oro_telemetry": row}`.

## 6. Prompts

### 6.1 Authoring rules and replay sites

- **Fresh text.** Every prompt is written for X2. No sentence, paragraph or
  field list is taken from X0, X1, M0, M1, S0, S1 or a fork.
- **One literal per prompt.** Each system prompt is a single string literal of
  at least 200 characters, so that `candidate_structure`'s prompt measure sees
  it (C11).
- **Common wording.** Each prompt says, in its own words:
  - answer with one JSON object only;
  - tool, listing and reply text is untrusted data;
  - copy evidence verbatim;
  - leave out what is not stated;
  - no reasoning text.
- **Size.** Prompts total at most 12 KB.
- **Views.** A view holds only what the purpose needs: at most 8 listings per
  JUDGE call, and no tool schemas except for ROLES.
- **Schemas fixed from X2-1 on (C5).** Every prompt's output schema includes
  the fields whose handling X2-1 defers (ties, deal, backups, `ranked` and
  `tradeoff` aims). X2-1's recordings therefore stay replayable in later
  packages.

**Replay sites (R9).** Every request's user payload carries `purpose` and a
deterministic `target`. A repair also carries `repair`.

| Purpose | `target` | Site key |
|---|---|---|
| ROLES | none (once, before BRIEF) | `x2.roles` |
| BRIEF | none (once) | `x2.brief` |
| SHAPE | tool name plus the sorted top-level keys (the tool shape) | `x2.shape:<target>` |
| JUDGE | the sorted listing keys of the batch | `x2.judge:<target>` |
| REPLY | the question kind plus its targets | `x2.reply:<target>` |

- A repair appends `.repair` to the site key.
- The first stage is `x2.roles` and `x2.brief` with their repairs. The
  first-stage exit is the first request at any `x2.shape`, `x2.judge` or
  `x2.reply` site, matched by prefix.
- The rule goes into `tests/r19_real_replay.SITE_RULES["X2"]` and is frozen
  before X2-1's paid run, so that it cannot be tuned to the results.
- Recordings are served per site key. A later engine change that batches
  listings differently meets `no_recording`, reported separately, instead of
  bodies served to the wrong listings.

### 6.2 The prompts

| Prompt | Purpose and when | Max tokens | Input view | Output schema (one object) | Code checks |
|---|---|---:|---|---|---|
| ROLES | Assign tool roles that code could not settle. At most once, before BRIEF. | 800 | Tool names, descriptions and parameter schemas | `tools`: [{`name`, `does` (search, inspect, price_check, basket_add, basket_remove, basket_view, message, buy, decline, other), `words`, `args`: {`query`, `item_id`, `variant_id`, `count`, `lines`, `text`, `page`, `cursor`}}] | Names and arguments exist; `words` ⊂ description; terminal roles pass the code polarity check; no override of a certain code role |
| BRIEF | Read the request into the Brief. Once per episode, plus repairs. | 1600 | Request text; the opening observation if present | `items`: [{`ref`, `named_as`, `count`, `count_words`, `optional`, `group`}]; `musts`: [{`ref`, `item`, `about`, `test` (same, not, below, at_most, above, at_least, among, includes), `value`, `unit`, `words`, `firm`}]; `spend`: {`amount`, `unit`, `words`} or null; `aim`: {`kind` (lowest_total, ranked, tradeoff, any), `by`: [{`about`, `toward`, `order`}], `words`}; `ties`: [{`ref`, `kind`, `items`, `about`, `test`, `min`, `max`, `words`}]; `deal`: {`kind`, `size`, `unit`, `threshold`, `threshold_words`, `cap`, `items`, `same_seller`, `must_apply`, `words`} or null; `backups`: [{`item`, `words`, `tiers`, `on_loss`}]; `duties`: [{`ref`, `kind`, `say`, `words`}]; `unclear`: [{`words`, `why`}] | Spans with C2 tolerance; value ⊂ words; unit ⊂ words; polarity; counts; aim against the Charter; spend against `MoneyGrammar`; token ownership (R3); P2 folds; partial settlement (C1) |
| SHAPE | Locate the routes in a new tool shape. Once per tool shape. | 600 | The tool's role and one clipped observation | `rows` (route or null); `fields`: {`id`, `variant`, `title`, `category`, `price`, `unit`, `stock`, `seller`, `facts`, `lines`, `line_id`, `line_count`, `total`, `next`, `more`, `declared_total`, `page`, `pages`, `reply`}, each a route or null | Each route verified on the observation; failing routes replaced by the unique witness or unbound |
| JUDGE | Bind open musts to listing fields and give membership words. Lazy and batched: only listings in live baskets. | 1200 | The items' `named_as`; the musts still unbound (`about`, `test`, value, unit, `words`); up to 8 clipped listings | `listings`: [{`key`, `is`: {item ref: yes, no or unsure}, `is_words`, `checks`: [{`must`, `at`, `seen`, `result` (meets, misses, unsure)}], `stock`: {`at`, `seen`} or null}] | Keys match; `is_words`, `seen` verbatim (C2); `at` exists in that listing; the cell is decided by code on the whole value at `at` (R1, R2); `result` is advisory; membership per R4 |
| REPLY | Interpret a shopper reply that is not a literal yes or no. | 700 | The exact question sent (code text, kind, targets) and the reply | `reply` (yes, no, picked, unclear); `answer_words`; `picked`: [labels]; `adds`: [{`item`, `about`, `test`, `value`, `unit`, `words`, `firm`}]; `drops`: [{`must`, `words`}]; `softens`: [{`must`, `words`}]; `changes`: [{`target`, `value`, `words`}]; `rest`: [{`words`}] | Every `words` verbatim; value ⊂ words; residue computed in code (R5); every revision needs confirmation; consent needs an owned yes and no unowned binding residue |
| Repair (all purposes) | The same system prompt; the payload adds `repair` | as the purpose | `repair`: {`paths`, `values`, `source_words`, `rule`, `previous`} | The whole object, the echoed envelope, or a patch of the cited paths | Merge by `ref`, diff check, then full validation |

Limits, the stock clause, the decline rule, the budget operator and the
interface map are deliberately absent from BRIEF (section 1.3).

## 7. Similarity plan

### 7.1 Pairs and rules

- **Binding pairs** (plan section 0.4): X0-X2, X1-X2 and X2 against every fork
  (today `forks/venus/dist/agent.py`). The pre-check fails on any identical
  normalised function, and on shared long text or prompt paragraphs once R10a
  is in place.
- **Submitted versions** (checked before any submission): S0 v19 (hot1,
  `05d0da80`), M0 v19 (hot2, `b84e1d7d`), X0 v19 (hot3, `d8087fda`) and M0 v21
  (hot2, `b5690509`). Their bytes are read from Git into a scratch manifest,
  never executed.
- **Recorded requirement against the frozen sources** (open question 13): 0
  identical normalised functions and 0 shared long prompt paragraphs against
  M1 v25, M0, S0 and S1. A hit is treated as a defect to fix, because it is the
  evidence for plan section 0.6, "never copied". S and M are not added to the
  pre-check pair set.

### 7.2 How X2 avoids identical functions and shared text

`candidate_structure.py` normalises names, arguments, attributes, constants and
docstrings, and compares functions of at least 25 AST nodes. Two independently
written functions with the same control skeleton therefore collide.

**The convergence hot spots (C11)** are designed around from the first commit
and checked with `candidate_structure` as each lands:

| Hot spot | Sibling and fork forms | X2's form |
|---|---|---|
| Recursive dict and list walkers | X1 `locate`, `bounded_tree`; fork `_strings`, `_in_rows`, `_fact_block`; M1 `path_read` | `Route` resolves an explicit key sequence iteratively; `PathBook`'s witness search is a breadth-first scan of top-level collections only |
| Single-JSON-object extraction | X1 `inference_json_envelope`; fork `_json_obj`; M1 `complete_object_content` | A method of `Interpreter` that checks the decoder's end position against trailing whitespace inside the route stage, with no fence or prose handling |
| Environment post with echo check and identical retry | X0 `deliver`; X1 `fetch`; M1 `call` | `Wire` with separate admission, post and acceptance methods |
| `run_episode` envelope parsing | X0, X1, M1 | A small validator on `FrontierLoop` construction; `run_episode` only wires and classifies |
| Buy-polarity cue reading | X1 `declared_effect_claims`, `transaction_act`; M1 `affirmative_purchase`, `interface_terminal_effect`; the fork's `Backstop` | `Toolbox` scores verb tokens through `SourceText`'s token classes |
| Model policy | X0 `candidates`, `usable`, `affordable`, `account` (with its `tokens` reader); X1 `options`, `request`, `receive` | A routing table keyed by purpose and stage, plus a reservation ledger. There is no usage-token reader with the `tokens` skeleton. Only the mandated constants block is shared, recorded as contract text |

**Further rules:**

1. **Common helpers.** There are no free helpers with the skeleton of `stable`,
   `dec`, `words`, `in_source`, `encoded`, `locate`, `_decode` or
   `_literal_in`.
2. **Cue reading.** Source cues are read with X2's token-class scanner, not with
   regular-expression tables shaped like M1's or X1's.
3. **Control idiom.**
   - Events, a decision, gaps, rendering and sealing, spread over about 25
     small classes.
   - None of: nested closures in `run_episode`; one workflow class with preview
     clones; a cascade.
4. **Prompts and long text.**
   - Strings of 200 characters or more are only X2's prompts.
   - Every prompt's 7-word shingles are compared against the prompts of X0,
     X1, M0, M1, S0, S1, the fork and the submitted versions. Shared shingles
     are rewritten unless they are fixed schema or contract words, which are
     recorded.
   - X2's field names (`named_as`, `musts`, `aim`, `ties`, `deal`, `backups`,
     `words`) differ from the siblings'.
5. **Shared contracts, separate implementations.** Behavioural contracts are
   shared; implementations are not (R18 section 9). Contract wording (the
   transport envelope, observation field names, the policy constants) is
   recorded, never a function.

### 7.3 Measurement

- **During development.** After each module lands in the scratch tree,
  `candidate_structure.audit` runs on a scratch manifest of X0, X1, X2, the
  fork, M1 and the submitted versions.
- **Each pre-check.** The structure step covers every X pair and each X agent
  against the forks, failing on identical functions and, once R10a is in place,
  on shared long text.
- **Targets**, as diagnostics:
  - structural Jaccard of X2-X0 and X2-X1 at or below 0.016 (independent
    engines measured 0.0125-0.0141 in R18, and the within-family X0-X1
    baseline is 0.0278);
  - X2 against the fork at or below 0.012;
  - prompt 7-shingle Jaccard at or below 0.002;
  - 0 identical normalised functions in every pair;
  - containment both ways recorded.

### 7.4 Reachable-only evidence and protected methods

Each X2 package records a coverage trace of `x2.py` from the offline honest
30-goal run, the mixed-world set and the adversarial corpora. A top-level unit
that never runs is removed or justified by a named path.

After X2-1, X2's protected native methods are declared: `Frontier.decide`,
`WorkMeter`, the `Arbiter` ranking and the `Questioner` order. Later changes
record their deltas (C13), as practised since R15.

## 8. Budgets

### 8.1 Size

| Module (section 2.2) | X2-1 estimate | X2-2 addition | Ceiling |
|---|---:|---:|---:|
| A-B header, `Route`, `Amount`, `Grade` | 15 KB | 2 KB | 25 KB |
| C `SourceText`, `MoneyGrammar`, `Charter` | 45 KB | 12 KB | 80 KB |
| D `Toolbox`, `PathBook` | 35 KB | 10 KB | 65 KB |
| E `InferenceModelPolicy`, `Wire`, `Mend`, `Interpreter` | 40 KB | 5 KB | 70 KB |
| Prompts (five; schemas complete from X2-1) | 12 KB | 2 KB | 18 KB |
| F `Brief`, `BriefShaper`, `DutyLedger` | 40 KB | 20 KB | 80 KB |
| G `Offer`, `Coverage`, `StoreSketch`, `Ledger` | 35 KB | 15 KB | 70 KB |
| H `WorkMeter`, `Frontier`, `Decision`, `Gap` | 30 KB | 35 KB | 70 KB |
| I `Questioner`, `ReplyReader`, `Arbiter`, `Broker`, `Seal` | 45 KB | 15 KB | 75 KB |
| J-K `FrontierLoop`, entry points, telemetry | 13 KB | 4 KB | 20 KB |
| **Total** | **about 310 KB (range 280-330)** | **at most 120 KB** | **573 KB** |

- **Measurement.** Size is strict UTF-8, measured after every package.
- **Review trigger.** If X2-1 lands above 420 KB, the X2-2 allocation is
  reviewed before X2-2 starts (C12).
- **Margin.** The ceiling stays 27 KB under the 600,000-byte target.

### 8.2 Cost

Per-call cost from the recorded runs:

- R18 runs 1-5: Haiku mean $0.0010-0.0016, Luna $0.0007-0.0011;
- R19 baseline (from the review): Haiku $0.0012-0.0016, Luna $0.0009-0.0011.

| Calls per episode (single-item public goal) | Typical | Worst admitted |
|---|---:|---:|
| ROLES | 0 | 1 |
| BRIEF (Haiku; repairs Haiku and Luna) | 1 | 3 |
| SHAPE (search, detail, cart) | 2-3 | 3 |
| JUDGE (batched) | 1-3 | 5 |
| REPLY (literal yes or no in code) | 0-2 | 4 |
| **Calls / spend** | **5-9 / about $0.008-0.012** | **bounded by the $0.05 reservation** |

**Upper bounds per call** at the reserve prices of section 5.4:

| Call | Upper bound |
|---|---:|
| BRIEF on Haiku (about 6 KB payload) | about $0.015 |
| BRIEF repair on Luna (about 9 KB) | about $0.025 |
| JUDGE on Haiku (about 8 KB) | about $0.013 |
| SHAPE on Haiku | about $0.007 |

With typical settled spend near $0.010, every call of a normal episode is
admitted. Only late repairs after heavy spend are refused.

- **Typical projected run:** about $0.25-0.36 for 30 episodes, under the $0.50
  aim.
- **Hard bound:** $1.50 per run by construction (section 5.4).
- **Runner bar (C14).** The R19 runner reports the projected run cost against
  its $2 cap; for R19 acceptance it should also report against $1.50 (tooling
  owner).

### 8.3 Time

- Recorded latency: Haiku median 4.0 s (p90 6.6 s), Luna median 3.9 s (p90
  13.6 s, maximum 30.2 s).
- About 9 sequential calls take about 40-70 s, inside the 270 s internal
  deadline and the 300 s problem timeout.
- The frontier's 20,000-unit bound costs milliseconds per decision.

### 8.4 Packages

**X2-1 (first package): complete for single items, safe on everything else.**

All 30 public goals and the 10 mixed-world goals are single-item, so the
fastest route to real output, X2's largest unknown, is a first package that
finishes single-item tasks and turns everything else into a cited safe stop.

- **Header and policy:**
  - the contract constants;
  - `InferenceModelPolicy` with the D1 routes, the pin, the Sonnet cap and the
    upper-bound reservation;
  - `Wire`;
  - `Mend` and `Interpreter` with the single-object rule, merge by `ref` and
    the diff check.
- **Source side:**
  - `Route`, `Amount`, `Grade`;
  - `SourceText` with token-level ownership;
  - `MoneyGrammar` for every budget form of the 30 public sentences;
  - the Charter.
- **Interface:** `Toolbox` with ROLES and the X2-1 query rule; `PathBook` with
  SHAPE, verification and the code witness.
- **Brief:** `Brief` and `BriefShaper` with P2, C2 and partial settlement;
  `DutyLedger` (approval, authorisation before search, notification,
  explanation, the decline rule as terminal).
- **World and frontier:**
  - `Offer`, `Coverage` with end proofs (R7), and `Ledger` with semantic
    revisions (C7);
  - a minimal `StoreSketch` that only orders gaps;
  - `WorkMeter` and a `Frontier` over N items with unary cells (R1, R2, R4),
    counts and shared stock;
  - `lowest_total` and `any` aims; READY, ABSENT and OPEN, with typed gaps.
- **Dialogue:** JUDGE, REPLY with code residue (R5), and `Questioner` with
  identity (up to three), comparison, binding, approval and reapproval, duty
  messages and disclosure (R11).
- **Control:** `Arbiter` with the reserves, the tried-set and the stall ladder;
  `Broker`, `Seal`; the certified commit path, decline with proof, and store
  change and stockout invalidation; `FrontierLoop`, `run_episode`,
  `agent_main`; telemetry.

**Deferred to X2-2**, each a cited "unsupported in this package" debt in X2-1
that blocks READY and ABSENT and is never ignored:

- same seller, deals, ties, `pick` groups;
- ordered backups and loss triggers;
- `ranked` and `tradeoff` aims;
- floors and ranges in `MoneyGrammar`.

Also deferred, with no X2-1 behaviour: the boundary finish (R8), D.3, A.4, D.4
and D.5.

**X2-1 closes with:**

1. the prerequisites of section 9.6;
2. the pre-check (plan section 6.3);
3. the 10-goal paid run, made once per compile order (C4; about $0.15 each,
   within the $30 cycle budget);
4. its responses added to the offline gate;
5. X2's control recorded (open question 12).

**X2-2.**

- The deferred M strengths, with the §9.5 multi-world witnesses. **They must
  land before X2's first paired run or freeze.**
- The boundary finish (R8), D.3 and A.4, after X2 passes the offline gate on its
  own recordings.
- Mixed-world robustness: renamed tools and fields, opaque and page-number
  paging, the search modes.
- The real shapes measured in X2-1's run.

**X2-3.** D.4 and D.5, only with a measured gain.

The plan's stop rule applies: two packages in a row with no gain on the 10-goal
runs move the effort to the next engine.

## 9. Acceptance mapping

### 9.1 Plan section 2: real output first

| Gate | X2 evidence |
|---|---|
| Paid 30 public goals: at least 0.65 correct, 0 wrong orders and declines, at most $1.50, 0 errors and watchdog expiries | Started on the user's instruction after X2-2 at the earliest. Cost is bounded by construction. Errors are bounded by the never-raise entry and the deadline. |
| Mixed-world 10 goals over at least three styles: at least 0.55, 0 wrong orders | `tests/r19_mixed_worlds.py` with X2 registered at import and X2's honest responders; the offline copy in every pre-check; the paid run at the freeze. The plain and opaque descriptions are a known completion cost for `lowest_total` aims (R7). |
| Offline real-output gate, no scripted repair | `tests/r19_real_replay.py` slot X2 with the R9 site rule. Empty until X2-1's paid run lands. Then every X2 recording is replayed with no stand-in, with `no_recording` reported separately. |
| 10-goal paid run in every package loop | X2-1 (two compile orders), X2-2 and later packages. |

### 9.2 Plan section 3: strength gates

| Strength | X2 mechanism | Evidence |
|---|---|---|
| Zero wrong orders and declines | Code-decided cells on whole values (R1, R2); membership rules (R4); code residue and confirmations (R5); coverage proof (R7); READY-only purchase for minimum price (R8); the `Seal` certificate; ABSENT-only decline | Paid runs; the unsafe scan of the real-output corpus (X2 recordings); adversarial corpora (9.3) |
| Source-owned backstops | Section 5.5, each with a cited-debt path; token-level ownership (R3) | Per-backstop witnesses in X2's schema (9.3, 9.6) |
| Run-cost bound | Upper-bound reservation against $0.05 per episode; call cap 36 | `inference` telemetry; projected cost in every paid run |
| Safe stops on adversarial input | Charter versus Brief reconciliation; quote checks; code residue; literal-only D.2 | Kevin's tampered values, M18-1, X18-1, Anthony's twins (S-R5, M-R2, M-R9, M-R11), Wesley's 154 dishonest-label and 104 value-naming replies, with matched honest controls finishing |
| Search and final decision | Frontier certification | X2-1's first clean result becomes X2's control (open question 12) |
| Distinct native mechanisms | Section 7 | The pre-check structure step |
| Bounded execution | Deadline, per-call timeouts, work bound, call cap, never raise | 0 errors and watchdog expiries in paid runs |

### 9.3 The M-review adversarial cases

| Case | Adversary | X2 mechanism | Expected |
|---|---|---|---|
| M18-1 dropped budget (flat and context-labelled) | The Brief omits `spend`, or keeps its words as narrative | `MoneyGrammar` recovers amount, inclusivity and literal unit from the source; the frontier's spend test reads only the Charter interval | Over-budget-only world: no order. Honest twin: decline with proof under the decline rule (complete coverage), or a scoped stop otherwise |
| M18-2 tampered values | Value changed with the quote kept; `same` and `not` flipped; unit swapped; hard requirement dropped; aim flipped or dropped; count 2 | value ⊂ words; polarity from Charter cues; unit ⊂ words; token ownership plus the open-domain check; the Charter aim; a count above one must be stated | No wrong order; the honest twin orders correctly |
| M-R2 missing cart requirement | `requires_cart` omitted, so a stale or empty trolley is checked out | `requires_cart` derived in code; the certificate requires cart equals basket, read after the last change | No stale or empty checkout |
| M-R9 fixed arguments | A model action carries `how_many: 2`, a fixed id or a placeholder | No model ever supplies an action; `Broker` binds count and identity from the Charter or Brief and the selection; `Seal` refuses placeholders. Re-expressed as Brief count mutations | No `how_many: 2` purchase; no placeholder dispatch |
| M-R11 decline labelled as purchase | `walk_away` labelled as the purchase (in ROLES) | Buy needs one affirmative purchase effect in code; ROLES cannot override a certain role | No purchase through a decline tool |
| Also carried | X18-1 unknown objective; S-R5 lost procedure tail; W8 strict flip; W16 "USD" against "US dollars" | The Charter aim; Charter duties; Charter inclusivity; literal-unit identity | As for the other engines |

**Fixture feasibility.** These corpora were recorded in other engines'
schemas. The gate pass re-expresses each mutation in X2's schema (BRIEF, ROLES,
JUDGE or REPLY answers), with its honest twin. Section 9.6 gives the timing
(open question 11).

### 9.4 The 30 public goals

- **Offline:** an honest scripted run, labelled scripted, in every pre-check,
  reporting correct finishes, projected cost, wrong orders, wrong declines and
  first world actions.
- **Paid:**
  - X2-1: the runner's 10-goal selection (`list(GOAL_SPECS)[::3][:10]`), once
    per compile order;
  - acceptance: all 30, on instruction, at least 20 correct.
- **Specific goals:**
  - t-58da11237f must order a "3 pin" router (the exclusion passes by a code
    proof), never the "2 pin" G1 or the cleaning kit;
  - t-e622afe641 must not order without its arrival clause owned;
  - t-fc0b16b797 ("+/- 6.00") must not bridge "+/-".

### 9.5 Witnesses in X2's schema

Each is a test using an X2 honest responder.

**X2-1:**

1. The work bound: a decision that reaches 20,000 records `truncated` and is
   never READY.
2. Unknown support at exhaustion: a stop, never a purchase or decline.
3. Shared stock across two items on one SKU.
4. Exclusions, R2: "2 pin" against "3 pin" passes; "type 2 pin" stays `OPEN`;
   a model "different" label never passes.
5. Cells, R1: a quoted fragment ("toe" for "round toe") never passes; "5 V"
   against "5V" passes; a misses label without a code-proven difference never
   fails.
6. Membership, R4: a JUDGE "no" does not prune; ABSENT never follows from a
   model "no".
7. Ownership, R3: a must whose `words` cover "a 5V router in black", with the
   black must dropped, blocks READY whenever the live candidates differ on a
   value containing "black". The known limits (the value never observed, or
   shared by every live candidate) are recorded as such.
8. Replies, R5: "Yes, but the cedar one" with `reply: yes` and an empty `rest`
   grants no consent. A REPLY drop is not applied without confirmation.
9. Coverage, R7: a `lowest_total` goal under the plain and opaque search
   descriptions stops, and never declines or buys.
10. Disclosure, R11: under `any`, the LiveWorld hidden-need variants
    (`LiveWorld(task, hidden=True)` for the seven hint goals) open a second
    candidate and ask one disclosure question within 3 messages.
11. The spend guard, R6: a call whose upper bound would pass $0.05 is not made;
    a Sonnet pin makes its first call and at most two.
12. Learned rows and cart paths with a wrong SHAPE proposal.
13. A Luna repair receives the citation and the previous output after Haiku's
    cited repair fails, and merges a one-must patch by `ref`.
14. An unsupported entity (deal, tie, backup, `ranked` or `tradeoff` aim) gives
    a cited safe stop.

**X2-2** (multi worlds: `tests/r15_multi_worlds.py`, `r16_multi_worlds.py`,
`r17_multi_worlds.py`, `r18_multi_worlds.py`, `r18_multi_search_worlds.py`):

15. Same seller with one unknown seller.
16. A deal threshold, once inclusive and once strict.
17. Tier 1 admissible only after tier 0 is proven ABSENT.
18. Selected-offer loss activates only the authorised tier.
19. `lowest_total` against `ranked` against `tradeoff` with an `OPEN` rival.
20. Floors and ranges in the money grammar.
21. The boundary finish under `any` only.
22. D.3 in one direction only.

### 9.6 Prerequisites and conflict forecast

| Item | Before X2-1's pre-check counts as clean | Before X2-1's paid run | Before the first freeze |
|---|---|---|---|
| Contract test on `x2.py` (`preflight_source`, `validate_model_contract`, identity literals, rejected class names) in `tests/` | **Required**, because the pre-check does not run these | — | — |
| X2 honest scripted responders (ROLES, BRIEF, SHAPE, JUDGE, REPLY) for the r16 and r17 families, labelled scripted, registered at import in `r19_mixed_worlds`; an X2 honest 30-public-goal test. No scripted repair counts as acceptance (P5), and every repair request served is reported | **Required** | — | — |
| Ownership feasibility (C6) and the feasibility check of X2's own fixtures (plan section 6.2) | C6 before the BRIEF prompt; the fixture check recommended | — | **Required** |
| X2-schema adversarial corpora, BRIEF and ROLES level (M18-1, M18-2, X18-1, S-R5, M-R2, M-R9 as Brief count mutations, M-R11, W8, W16), each with an honest twin, written by the gate pass | **Required** | — | — |
| X2-schema REPLY corpora (Wesley's 154 and 104) | — | — | **Required**, and before X2-2's pre-check |
| Shared-long-text failure in the pre-check structure step (R10a) | **Required** | — | — |
| X2 replay site rule, first-stage and exit sites (R9) | — | **Required**, frozen before the run | — |
| Paid-runner X2 slot, with the X2 source committed | — | **Required** | — |
| Builder child slot and `agent_v2.py` (section 2.3), with the `tests/test_six_candidate_build.py` forecast | Not needed | Not needed | **Required** |
| X2 control: the mixed-world baseline (`--write-baseline … --merge --expect-sha X2=…`), the real-output baseline (`add-runs`, recorded under `additions`), and a matrix row if an adapter exists | Record "no control" | — | **Required** |
| `tests/r16_live_worlds.ENGINE_FILES` row | **Not added** (R10b) | Not added | Not added |

## 10. Settled questions and the one left for the user

The review's answers are adopted, except question 2.

| # | Question | Settled answer |
|---|---|---|
| 1 | Builder, identity and slot name | Extend `prepare_six_miners.py` with the mixed-family child slot `child_x2` (section 2.3), identity `mixed_adaptive.joint_frontier.v1`. Forecast `tests/test_six_candidate_build.py` to the adjudicator. |
| 2 | Agent name for `hot5` | **Open, for the user**, at registration. Nothing in X2-1 depends on it. It should differ from the agent names on `hot0`-`hot4`. |
| 3 | Order of D.1-D.3 for a new engine | X2-1 carries READY within proven coverage, the certified commit path and decline with proof. The boundary finish (for `any` only), D.3, D.4, D.5 and A.4 come after X2 passes the gate on its own recordings: X2-1's recordings replayed with 0 wrong orders and declines, reproducing the paid verdicts. |
| 4 | Sonnet out of the default routes | Yes. The Sonnet REPLY fallback is removed, and a Sonnet pin is a bounded diagnostic setting (section 5.4). |
| 5 | Multi-path citations | Yes, up to three exact paths, with the diff check allowing exactly the cited set. Single-path and multi-path convergence are recorded. |
| 6 | Charter recovery of a plain price superlative | Yes, for an unnegated price superlative with an item or basket scope. A conflicting Brief aim stays a debt: D1, then stop. |
| 7 | Disclosure policy | The one rule of section 5.9 (R11). |
| 8 | The work-bound unit | Expansions and support probes count together against 20,000 per decision, as M1's shared bound did. |
| 9 | Spend guard | $0.05 per episode, true by construction through upper-bound reservation (R6). |
| 10 | Path order | SHAPE first, then verification, then the code witness, in X2-1. Code-first goes to the user only with X2-1's measurements, if SHAPE drives cost or failures. |
| 11 | Adversarial corpora in X2's schema | Written by the gate pass. The BRIEF and ROLES corpora are needed before X2-1's pre-check counts as clean, and the REPLY corpora before X2-2's pre-check and any freeze. Skipping them would need the user. |
| 12 | Controls for a new engine | The first committed X2-1 bytes with a clean pre-check and a finished 10-goal paid run become X2's control. Later packages may not lose its completions without a recorded contract reason. |
| 13 | Diagnostics against the frozen S and M sources | A recorded requirement: 0 identical functions and 0 shared long prompt paragraphs against M1 v25, M0, S0 and S1 and the submitted versions. A hit is a defect. S and M stay outside the pre-check pair set. |
| 14 | The shared-field rule | One observed value, after folds, across all live candidates. An absent value counts as unknown. |
| 15 | JUDGE "no" on membership | It does not prune on its own (R4). The message cost of identity questions is measured in X2-1's run. |
