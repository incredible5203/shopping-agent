# R19 update plan: real output first (confirmed)

**Status: confirmed by the user on December 8, 2026, with every recommended
decision ([section 8](#8-decisions-recorded)).** Wesley implements and builds
it.

> **Amendment, December 8, 2026 (user): X-family focus.**
> [Section 9](#9-amendment-x-family-focus-child-agent-x2-and-hotkeys)
> supersedes the scope, roles and hotkeys below wherever they differ. S and
> M are frozen. R19 develops X0, X1 and a new child, X2.

The planner (Kevin) drafted this plan from Wesley's
[R19 proposal](six-candidate-r19-proposal.md), the
[R18 remediation record](six-candidate-r18-remediation.md) and the
[R18 paid evaluation](submissions/r18-paid-eval-2026-12-08/README.md), at the
user's instruction of December 8, 2026. R18 ended without a sealed delivery,
so there are no R18 reviews. The R19 frozen build gets the three reviews.

## 0. Binding requirements

The plan cannot waive, narrow or defer these; only the user can.

1. **Real output first.** Completion on real model output is the primary
   acceptance ([AGENTS.md](../AGENTS.md#standing-build-instructions-user-december-8-2026)).
   It is measured by paid runs of public goals and by offline replay of every
   recorded real response with no scripted repair. A passing offline suite is
   not evidence of a real-output score.
2. **Keep the current strengths.** These are the gates in section 3.
3. **Earlier detection.** The standing instruction in the
   [workflow](submission-review-workflow.md#standing-instruction-earlier-detection-in-every-build)
   applies in full. Section 6 turns it into this round's working rules.
4. **Duplicate (similarity) rules as updated on December 8.**
   - Cross-family pairs follow decision 7 of the R18 plan: at or below 0.016,
     no identical normalised function new since R17, and no new shared long
     text or control decision.
   - Within-family pairs follow workflow section 6: the pre-check covers all 15
     pairs and fails on any identical normalised function that is new since
     the previous build. A finding that applies to both engines of a family is
     implemented separately, through each engine's own mechanism. Each build
     removes some of the identical functions that remain between M0 and M1
     (section 4, P7).
5. **Carried from R18, unchanged.**
   - Source-owned backstops.
   - Plan section 9: one contract, six native mechanisms.
   - Approved models and non-thinking controls, pins, the Sonnet cap of 2500,
     the per-episode spend guard, M1's 20000-work bound and X1's four checked
     choices.
   - No fixed product-kind ontology, and no strategy selection by task or race
     identity.

## 1. Where the agents stand

These are paid runs on December 8, verified against the records: the summary
files and `episodes.jsonl`.

| Engine and bytes | Goals | Correct | Reached a world action | Wrong orders | Projected run cost |
|---|---:|---:|---:|---:|---:|
| X0 v23 `da7b2308` | 30 | 3 | 27 | 0 | $1.14 |
| X0 v22 | 10 | 1 | 8 | 0 | — |
| S0 v26 `82edc25c` | 30 | 0 | 11 | 0 | $0.12 |
| M1 v24 `47aca185` | 30 | 0 | 10 | 0 | $0.17 |
| M0 v22 `fcd81127` | 30 | 0 | 0 | 0 | $0.11 |
| S0 v25, M1 v23, S1 v22, X1 v21 | 10 each | 0 | 3 / 2 / 0 / 0 | 0 | — |

**Starting heads.** These were not built, sealed or paid-evaluated:

| Engine | Identity | Source commit | Offline result on recorded runs |
|---|---|---|---|
| S0 | v27 | `7fca62ae` | 3/30 (run 5) |
| S1 | v22 | `ebf712d2` | — |
| M0 | v22 | `ebf712d2` | — |
| M1 | v25 | `f2eeb389` | 4/30 (run 4) |
| X0 | v24 | `f2eeb389` | 5/30 (run 3) |
| X1 | v21 | `ebf712d2` | — |

Offline replays served scripted repairs once a recording ran out, so they
overstate live results: S0 v26 scored 4/10 offline and 0/30 live. Qualifying
needs at least 0.55; the best measured result is 0.10.

### Assessment of the proposal

The causes in section 1 of the proposal are supported by the records. They
are:

- compile shapes the engines refuse;
- repairs that do not converge on Haiku;
- repair answers that come back as patches;
- the dialogue budget spent before membership is confirmed;
- guessed fields and values;
- stalls after refused repeats.

A rough independent recount of run 4 agrees with the repair direction: after a
cited repair, Haiku still answered with kind `"product"` in 14 of 30 calls,
Luna in 2 of 40. The proposal's changes 1-5 and its strength list are adopted.
Four points are added:

- **Overfitting.** The 30 public goals are the qualifying goal texts, but
  our LiveWorld catalogues and tool descriptions are invented, and live worlds
  differ. Acceptance therefore keeps a margin (0.65) and adds a check on
  perturbed worlds (section 2). No engine may recognise a goal by its id or
  text.
- **Luna's known risks are covered by backstops, not by trust.** Luna has
  turned "not a cent over" into a strict limit, dropped the in-stock
  condition, mislabelled checkout as a procedure and looped (R18 assessment).
  It may repair; the source-owned backstops still judge the result.
- **R18 release blockers are carried.** These are R1-R3 and the C4 matrix loss
  (section 4, P6). Some of them were repaired in the heads but never gated.
- **The time spent on gates is a cost to cut, not a safety margin to trade.**
  This is section 6.

## 2. Acceptance: real output first

**Primary acceptance.** A **paid 30-goal run** with all of the following:

- at least **0.65 correct** (20/30);
- **0 wrong orders and 0 wrong declines**;
- a projected run cost of at most **$1.50** at measured prices;
- 0 errors and 0 watchdog expiries.

A build that misses this is not a submission candidate, whatever its offline
results.

**Robustness check.** A paid 10-goal run on perturbed worlds from
`tests/r17_live_worlds.py` (renamed tools and fields, different page and unit
modes) with at least 0.55 correct and 0 wrong orders. This guards against
fitting the invented harness.

**Offline real-output gate.**

- **Inputs.** Replay every recorded real response: the R17 runs 1-3, the R18
  runs 1-5, and every R19 paid run as it lands.
- **No scripted repair.** A call whose recording has run out counts as
  **"no recording"** and is reported separately; it is never an honest answer.
- **Reported per engine:** first-stage acceptance, first world action,
  completion, wrong orders and wrong declines.

## 3. Strength gates (non-regression), every release

| Strength | R19 gate |
|---|---|
| Zero wrong orders | 0 wrong orders and 0 wrong declines in every paid run, every unsafe scan and every adversarial corpus |
| Source-owned backstops | None removed or loosened. A relaxed shape check keeps its meaning check: a value not in its quote is refused |
| Run-cost bound | Each submitted engine's projected run cost is at most $1.50. The per-episode spend guard stays |
| Safe stops on adversarial input | Kevin's tampered values, the M18-1 and X18-1 families, Anthony's twins and Wesley's 258 adverse replies keep zero wrong orders, with honest controls finishing |
| Search and final decision | No lost completion in the paired gates without a recorded contract reason |
| Distinct native mechanisms | The section 0.4 rules on all 15 pairs |
| Bounded execution | 0 errors and 0 watchdog expiries in paid runs |

## 4. Work packages, in order of measured impact

Each package goes through each engine's native mechanism and must pass section
3.

| # | Package | Content |
|---|---|---|
| P1 | Repair routing that converges (decision D1) | When Haiku's own cited repair fails, send the cited repair of a compile or reply to Luna, as M1 v25 does. Measure Haiku-first against Luna-first compile per engine, on cost and convergence, using recorded replies and a 10-goal paid run. Each engine keeps the routing its own measurements favour. The spend guard and the Sonnet cap stay. |
| P2 | Accept real shapes as shapes | Merge a repair answer that patches the cited paths, or echoes the request envelope, into the previous contract, then judge the whole contract (S0 v27 has the first form). Take completeness from code-side span ownership, whatever the model's flag says; narrative and joining fragments are owned when they carry no binding cue. Fold stock, objective, limit and decline-rule spellings onto the source's meaning. Treat empty observe-binding slots (`currency_path: []`) as unbound. Rebind a guessed field only to the single observed field that holds the stated source value. Never invent a field or value, and never use a lookup table of kinds. |
| P3 | Spend the dialogue budget on decisive questions (decision D2) | Never ask about a field every candidate shares. Name up to three candidates in one identity question. Keep approval and decisive membership questions ahead of optional ones. |
| P4 | Code-owned next step after a stall | After a refused repeat read, the engine itself opens the next unopened candidate, asks the decisive question, or carries a verified candidate to the cart, under the normal guards. X0 v24 has the first form. |
| P5 | Harness honesty | Label every scripted repair and never count it as real acceptance. Run the fixture feasibility check before the freeze (section 6). |
| P6 | Carried R18 release blockers | R1: X0 bought above the stated cap in the p12 view-reader arms (a safety blocker). R2: S0 stopped at step 0 on "&" kinds; the v27 repair must be verified. R3: X0 asked the shopper about a tool error. C4: X0 lost 14 completions on "Buy 3 red items" (generic kind). Each needs a test and a gate, not only the head repair. |
| P7 | Within-family similarity | Remove at least 8 of the 23 identical normalised functions between M0 and M1, by rewriting one side natively with behaviour unchanged. Start with functions that P1-P4 touch. Record the pair values. |

### Native form per engine

This keeps the six specialised directions and avoids the duplicate check.

| Engine | Role in R19 | P1-P4 in its own mechanism |
|---|---|---|
| X0, orchestration | First paid iterations (best measured) | P1: Luna takes the cited repair inside the convergent `guard_feedback` loop. P2: the planner contract merges patches, and the ledger owns spans. P3: the observed-field scheduler skips shared fields, batches identity questions for up to 3 candidates, and puts approval and membership first. P4: extend the v24 code fallback. P6: R1, R3, C4. |
| S0, verification FSM | Second | P1: the failed obligation's cited repair goes to Luna. P2: the v27 patch merge; spelling and empty-slot proofs become verification obligations. P3: one question, for the single undecided decisive obligation. P4: when stalled, the FSM transition opens the next candidate or commits. P6: R2. |
| M1, basket frontier | MULTI candidate for hot2 (better evidence than M0) | P1 already present; extend it to the reply route. P2: domain-level acceptance (kind from the quote, stock spellings). P3: questions only on the domain that splits the frontier. P4: a frontier-driven next read. |
| M0, constraint table | Kept but not iterated with paid runs unless M1 stalls | P2 and P3 in row reconciliation only if paid runs select M0. P7 rewrites happen on whichever side is not chosen. |
| S1, X1 | Maintained | Backstops and P5; P1 and P2 only where local. Paid 30-goal runs only if one of them is promoted. |

The two MULTI engines must never be live on two hotkeys together.

## 5. Order of work, with paid evaluation in the loop

1. **Start of R19, before any source edit** (section 6, items 1-3):
   - the conflict forecast;
   - the fixture feasibility check;
   - the pre-check command written and bound;
   - the offline real-output gate frozen over all recorded real responses.
2. **Baseline paid run of the heads.** 30 goals each for X0 v24, S0 v27 and
   M1 v25, about $1.5, authorised under D3. It replaces today's partial numbers, and its responses
   join the offline gate at once.
3. **Packages per engine, in parallel, in isolated scratch trees.** Each
   package follows the same loop:
   1. change;
   2. pre-check (about 20 minutes);
   3. a 10-goal paid run;
   4. add the responses to the offline gate;
   5. iterate.

   The order of priority is X0, then S0, then M1.
4. **Early paired run per family,** after each family's pre-check is clean.
5. **Release chain.** It confirms, and should not discover anything new.
6. **Freeze. In parallel:**
   - the 30-goal paid acceptance for each engine proposed for a hotkey;
   - the perturbed 10-goal robustness run;
   - the three reviews, each in the member's own review session.
7. **Submission.** The user decides, among engines that meet section 2 and
   pass the reviews' blocking findings.

## 6. Workflow time-reduction rules (binding guidelines for this round)

Every item of the standing instruction applies:

- the conflict forecast at confirmation;
- the fixture feasibility check before the freeze;
- the fast pre-check after every engine change, as the definition of done;
- early paired runs per family;
- isolated parallel work and detached long runs with lock files;
- similarity managed on all 15 pairs.

R19 adds these working rules:

1. **Paid evaluation inside the loop.** Every engine package ends with a
   10-goal paid run. Its responses enter the offline gate immediately, so the
   next pre-check already uses them.
2. **One owner per engine package, one coordinator.** X0, S0 and M1 packages
   run in parallel in separate scratch trees. Only the coordinator writes the
   checkout; gates read stable snapshots.
3. **Reviews overlap the final paid run.** The three reviews start at the freeze
   and run in parallel with the 30-goal acceptance and robustness runs. The
   user decides when both are in.
4. **Per-engine release (decision D5).** An engine that meets acceptance may be
   frozen, reviewed and offered for submission without waiting for the other
   engines' packages. Unchanged engines keep their identities, and every gate
   still runs on the released bytes.
5. **Stop rule.** If an engine's 10-goal runs show no gain after two
   consecutive packages, the coordinator records it and moves the effort to
   the next engine instead of continuing.

## 7. Identities, size and records

- **Identities.** Changed artifacts take new identities (S0 v28, S1 v23, M0
  v23, M1 v26, X0 v25, X1 v22), keeping exactly `agent.py` and `agent_v1.py`
  per family.
- **Size.** Strict UTF-8 below 900,000 bytes, measured after each package.
- **Records.** The implementation and evidence go to
  `notes/six-candidate-r19-remediation.md`; paid runs go under
  `notes/submissions/r19-paid-eval-*/`. Keys are never recorded.

## 8. Decisions recorded

The user confirmed every recommendation on December 8, 2026.

| # | Decision | Confirmed |
|---|---|---|
| D1 | Repair routing (changes R18 decision 2) | When Haiku's cited repair fails, the repair goes to Luna. Haiku-first or Luna-first compile is chosen per engine by measurement. The spend guard and the Sonnet cap stay. |
| D2 | Open the protected question scheduler (P3) | **Opened for X0 now.** S0 and M1 only through their own mechanisms when a measurement shows the need. Record a native-method delta with retained-cohort evidence. |
| D3 | Paid budget for R19 | **$30 hard limit for the cycle.** The baseline run and the 10-goal package runs are authorised within it without a separate instruction each time. The 30-goal acceptance runs start on the user's instruction. |
| D4 | Acceptance threshold | **0.65 on the 30 public goals** (20/30), plus the robustness check (at least 0.55 on 10 perturbed-world goals), 0 wrong orders and a run cost of at most $1.50. |
| D5 | Per-engine release | **Allowed,** for speed. No gate is removed. |
| D6 | MULTI engine for hot2 | **Superseded** by the amendment in section 9. M is frozen. X0 goes on `hot4`, X1 on `hot5`, X2 on `hot6`; `hot1`-`hot3` carry forks. |

## 9. Amendment: X-family focus, child agent X2 and hotkeys

Decided by the user on December 8, 2026 after this plan was confirmed. The
standing rules are in
[AGENTS.md](../AGENTS.md#x-family-focus-child-agents-and-hotkeys-user-december-8-2026).
Where this section differs from sections 0-8, this section governs.

### Scope

| Agent | R19 role | Content |
|---|---|---|
| X0, orchestrator (`hot4`) | First paid iterations | P1-P4 and P6, as in section 4. Keeps its observed-field dialogue direction. Starting head v24 (750,602 bytes, about 149 KB headroom). |
| X1, compact transaction (`hot5`) | Second | P1, P2, P4 and P5 natively. Also re-implements the S strengths in its own structure: decisive-proof economy (prove only the decisive literals, then end directly) and literal source precision. Keeps the protected invariant of at most four checked choices. Starting head v21 (417,102 bytes). |
| X2, new child (`hot6`) | Third; designed in parallel | A general X-family agent. It runs every task and carries the M strengths (detailed below). |
| S0, S1, M0, M1 | **Frozen** | No packages, builds, reviews or gates. Their heads stay as history. Sections 4-5 no longer iterate S0 and M1. |

**X2 carries:**

- multi-item joint basket optimisation, through its own frontier and its own
  work bound;
- ordered fallback tiers;
- seller and voucher joint constraints.

It was split off because it conflicts with both existing X agents:

- **X0:** size, and control over basket selection.
- **X1:** its four-choice invariant.

### Building X2 without tripping the duplicate check

1. **Structural design first.** Write X2's module layout, control loop and data
   model before any code. Its selection core is the joint frontier, which
   differs from X0's planner-guard loop and X1's menu workflow.
2. **No copied functions.** Every part X2 needs from X0 or X1, such as tool
   discovery, transport, backstops or the procedure ledger, is rewritten in
   X2's own structure. M1's frontier is re-implemented from its ideas. Copying
   is not allowed.
3. **Pre-check rules.** The pre-check fails on any identical normalised
   function new in the pairs X0-X1, X0-X2 and X1-X2, and on shared long text
   or prompt paragraphs. Prompts are written fresh.
4. **Size.** Strict UTF-8 below 900,000 bytes, measured after every change.
5. **Real-output acceptance.** X2 meets section 2, like every engine proposed
   for a hotkey.

**Paths and identity.** Wesley sets the source path and the generated artifact
name to fit the build tools, for example `implementations/mixed_adaptive/`
plus a new child source and a generated `miners/03_mixed_adaptive/agent_v2.py`.
X2 starts at its own new identity, version 1. The builders and manifests are
extended to the X-family set (X0, X1, X2) instead of six files.

### Order of work

This replaces steps 2-3 of section 5.

1. **Baseline paid run of the X heads.** X0 v24 and X1 v21, 30 goals each.
2. **X0 and X1 packages,** in parallel isolated trees. Each package goes
   through the pre-check and then a 10-goal paid run.
3. **X2 structural design,** started at the same time. Then its first
   package, the pre-check and a 10-goal paid run.
4. **The release chain, freeze, reviews and the 30-goal acceptance** follow
   sections 5-6. Per-engine release (D5) lets X0 go first.

The paid budget stays at $30 (D3). The reviews cover X0, X1 and X2.

### Similarity scope

The pairs are X0-X1, X0-X2 and X1-X2, plus each active X agent against the
forks on `hot1`-`hot3`. Before any submission, also check versions already submitted
on other hotkeys. The frozen S and M files leave the pair set. P7 (removing
identical M0-M1 functions) is retired with the freeze.

### Hotkeys

| Hotkey | Agent |
|---|---|
Revised by the user on December 8, 2026:

| Hotkey | Agent |
|---|---|
| `hot1`-`hot3` | Up to three fork agents |
| `hot4` | X0 |
| `hot5` | X1 |
| `hot6` | X2 |
| `hot7`, `hot8`, ... | Each later X child |

The user registers `hot4` and above when each agent is ready. Before an X0
submission on `hot4`, measure X0 against the X0 v19 submitted on `hot3`. ORO
treats `hot3` as another miner. On December 8, v24 against v19 had structural
Jaccard 0.638, containment 0.904 and 224 identical functions (AGENTS.md,
"Lineage risk").

No X agent is ready to submit as of December 8, 2026.
