# Offline evidence for the revised v50 decision

[Decision](../../update-plan-agent-v50-after-race60-Codex-2026-12-21.md) · [Frozen control](../../agent_v49.json) · [Race 60 synthesis](../../../../winners/research/race60-Codex_jasmine/generalization_jasmine.md) · [Input hashes and totals](summary.json)

The study tests what happens when the same requested shopping operation is expressed through different store declarations. The simulator is the checked [historical store](../../../../winners/research/race57-59-claude-review/README.md). Only the team's numbered control and temporary variants execute. No archived winner, provider, wallet, live store or submission is involved.

## Reading the evidence

* [The generator and episode driver](trial60.py) pin the control, reuse the earlier A/B intervention and v39 fixture editors, and generate temporary files. [Static checks](static60.py) produced [sizes, hashes, equivalent compiled units, reachable definitions and semantic differences](static.json). B and EF use the original layout. All other variants use X. Source equality is checked on import. The three v49 files must agree.
* [The format table](formats.csv) compares 20 variants against v49 on the same 774 observations each. The `all` row contains the other rows. [The case table](cases.csv) shows the chosen pair per task, script and interface, including resource changes. Charge is the simulated final cart amount. Estimate is the harness inference cost estimate. A blank charge means no reported total. The first accepted call requires a simulator log entry without an error. Reaching the first-move function alone is insufficient.
* [The adverse driver](probes.py) compares 18 variants. [Safety columns](safety.csv) count order sends across 80 empty-cart proposals and actual simulated purchases for each of nine additional shopper clauses across eight interfaces. The first mock ends on any send. A send cannot establish settlement. In the clause tests, the original merchandise grader does not know the added instruction. Read the actual messages and final actions. `negative`, `reported` and `unrelated` are controls where a valid purchase should remain possible. `no_contact` adds a contact ban to a request that also requires clarification. A decline respects the hold without solving the task.
* Each adverse run also includes a separate structural panel of 144 pair checks, 18 per interface. These compare `closing_pair`, the resulting role map and `ending_args`. Among the five newly opened interfaces, 15 valid, reordered or swapped cases activate the right pair and 75 adverse cases have neither ending ready. Older short and basket patterns are measured separately. Some accept missing lists or optional reasons under existing rules. These tests do not send a malformed order.
* [Visits and products](visits.py) checks five variants. For each, 12 isolated results must match 52 reused-module visits over four schedules, down to calls, estimates, action digests, events and holds. The earlier product test supplies the catalog and independent cheapest feasible item. The only changes to the store design are the B paraphrase pair and the step limit in both the request and simulator. Each arm has 72 trials at each of 30 and 10 steps. Compare the three named product topics and actual disclosure.
* [Packed evidence](evidence.json.xz) is compressed JSON of the per-variant results under `pan`, `updated` and `visits`. The shopper records include final IDs, quantities, total, action digest, holds, reader outcome, messages used and resource counts. The visit records keep the schedules and fresh-module references. The driver asserts every repeated comparison before writing. [Verification](verify60.py) checks the selected transitions, rejects unexpected losses and regenerates the human-readable tables from this evidence. A packed-record check does not re-execute the store.

### Variants

The selected label **`CNDRIVK`** names the following edits. It is an experiment key. None of the labels or case identities enters the agent.

| Key | Intervention |
|---|---|
| B, X | Frozen v49 and equivalent layout inside `Runtime`. |
| C | Match a bounded trailing end-of-visit clause after checking the whole action. |
| N | Recognize timed refusal names only with a corroborating description and pair. |
| D | Recognize paired order-the-cart and end-without-an-order expressions. |
| Q, V | Q blocks matching terminal names outside the assigned roles. V also blocks them on incomplete pairs. Test a reversed single role, both complete roles, each missing role and an empty map with a proposed order and a proposed decline. |
| G, R | G holds payment for absent customer contact on a signaled question or a request for approval with no recognized approval step. R reads hyphens consistently on both sides. G alone lost valid approvals when the recorded duty said “go-ahead”. |
| H, I | H holds a disclosure keyword anywhere. I limits the hold to a clause starting with an instruction, allowing a bounded leading “before” phrase. H loses the negative and reported controls. |
| K | Use the pair's existing `changed` decision to include previously extended pairs in the payment hold. Otherwise only the newly added recognition rules set the flag. |
| EF | The [earlier answer-only candidate](../v50-plan/trial50.py), checked against its original digest. Adding it to the selected variant changes no observation in the new panels. Earlier correction-specific results remain separate. |

The initial answer-only evidence and the v39 fixtures are retained byte-for-byte. The earlier permissive experiments remain documented in their own decisions. The new pack records both failed safeguards and useful changes. Arms with only a guard that never becomes active in a particular control do not independently establish its safety.

## Reproduction

Use an isolated checkout of this decision from `private/oro` with Python 3.12 and assertions enabled. The first block checks the recorded evidence and the pinned controls. The second runs the simulator afresh, storing intermediate files only in a new temporary directory. The store harness and problem inputs are hash checked. Scripted requests are regenerated on every branch.

```sh
set -e
P=forks/fork_5/analysis/v50-race60
J=winners/research/race60-Codex_jasmine
python3 -IB "$J/verify_jasmine.py"
python3 -IB "$J/crosscheck_jasmine.py"
python3 -IB forks/fork_5/analysis/v49/verify.py
python3 -IB forks/fork_5/analysis/v50-plan/verify50.py --full
python3 -IB "$P/static60.py"
python3 -IB "$P/verify60.py"
```

```sh
set -e
P=forks/fork_5/analysis/v50-race60
T="$(mktemp -d)"
LAB="$T/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$LAB"
python3 -IB "$P/trial60.py" "$LAB" "$T/pan"
python3 -IB "$P/probes.py" "$LAB" "$T/updated"
python3 -IB "$P/visits.py" "$LAB" "$T/visits"
python3 -IB "$P/verify60.py" --compare "$T"
```

All controls are local. The frozen v49 verification checks stored historical evidence. The new static check uses that release's model list. Fresh peer and provider checks, physical source and distribution replays, and a new freeze remain future build work.
