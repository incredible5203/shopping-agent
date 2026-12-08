# M0 R18 pass 3 (Wesley build): the ownership check on the `coverage_complete:true` path — stopped and reported

**Scope.** This pass covers the coordinator's pass 3 decision for M0 only (`implementations/multi_optimizer/agent.py`). The
decision applies the code-side ownership check of pass 2 ([m0-wesley-2.md](m0-wesley-2.md)) to the
`coverage_complete:true` path, under plan section 1 ("code-side clause coverage detects a dropped hard clause"). Under it,
a clause the ledger targets to a row counts as owned only when that row, or another compiled row, quotes it.

The coordinator's condition was: "If the check would turn any honest correct case into a stop that you cannot resolve
within M0's own ledger rules, stop and report that case". That condition is met, so **nothing was shipped**.

**State of the checkout.**
- The checkout is back on the pass 2 bytes, `fcd81127ba96e72e13a8f2e46c50d02fb285841bcaa0a9183891dd44c641d2ee`
  (566,904 bytes). Every pass 2 gate result in [m0-wesley-2.md](m0-wesley-2.md) still holds for them.
- `tests/test_six_candidate_r18_multi_m0_section6.py` is unchanged (`6caf37b1…`).
- Nothing was committed or staged. No paid inference or network was used.

All runs below used the pass 2 scratch tree, which has every one of the 42 adjudicator drafts applied, and the same
`implementations/` snapshot. Evidence is in `m0-wesley-3-evidence/`.

## Attempt 1: the pass 2 check applied unchanged to the true path

`unowned_clauses` was applied to both flag directions, with the flat-contract and discovery-debt routes unchanged.

**The five flag-true twins of pass 2** (the recorded `:21` contract, flag set to true):
- `unowned_condition`, `relabelled_context`, `mis_targeted`, `mis_targeted_preference` and `partial_row_quote` all raise
  a cited `ContractRepair` before any table is built.
- End to end, none orders and none takes a world action.

**Honest ledgers regress massively** (gate 1 in scratch, `gate1-summary.txt`, `gate1-p3-failed.txt`):

| Set | Result |
|---|---|
| R18 MULTI acceptance, M0 | 113/247 (134 fail) |
| Replay `[M0:` | 436/485 (49 fail) |
| M0 unit files | 71/83 (12 fail) |

The cause is that the honest contract of **every one of the 30 public goals** is refused (`honest-ledger-residues.txt`;
probe `probes/honest.py`). There are four patterns. Each is honest ledger structure, not a fixture defect.

**A. Rows quote sub-phrases.**
- The item row quotes only the kind ("prescription glasses"), and the predicate quotes "the power lenses go up to +/-
  6.00". The need statement around them ("I want a pair of … where") is quoted by no row.
- The pass 2 rule lets the unquoted rest be punctuation and closed connectives only, so it refuses all of these.
- Allowing M0's narrative grammar (`inert_remark`) there does not help: "I want a …" is a need statement under
  `source_binding`.

**B. Restatement clauses** are targeted to a row whose quote is another sentence. See attempt 2.

**C. Strong binding cues outside every row quote, in honest ledgers:**
- ", nothing else" in t-38edeb49f9, "the material's got to be plastic, nothing else";
- "nothing else will do" in t-0040fbe66b;
- "the books have to balance" after the budget in t-0040fbe66b, t-4c419a2ae3 and t-cfa0144fb0.

`partial_row_quote` has the same structure as the honest t-38edeb49f9 ledger. Its predicate (`one_of` [clear,
multicolor]) also fully represents "clear or multicolor, nothing else", so that twin is not actually unsafe. **No rule
can refuse `partial_row_quote` without refusing the honest t-38edeb49f9 ledger.**

**D. Honest context clauses fail the pass 2 context grammar** (negation, digits, cue words), in 21 clauses across 14
goals. Examples:
- "they didn't suit our office kitchen";
- "after a long week of ledgers";
- "Whatever you need from me … just ask".

The false path keeps that grammar as deliberate caution under the model's explicit doubt. It is not a true-path rule.

## Attempt 2: the minimal literal rule (evaluated in scratch only, never in the checkout)

**The rule.** With the flag true, a non-context clause must be touched by a compiled row that quotes part of it: its
targets, any predicate or duty, or a code-owned limit or decline rule. The other way to pass is M0's existing
restatement rule in the clause loop: a hard `eq` predicate whose field and value both occur, with no negation. There is
no residue check, and context handling is unchanged. Scratch bytes: `agent.tmin.py`, `46880a5c…`.

**Twins:**
- refused: `unowned_condition`, `mis_targeted`, `mis_targeted_preference`;
- not refused: `relabelled_context` and `partial_row_quote`.

**Gate 1 in scratch** (`gate1-tmin-failed.txt`):

| Set | Result |
|---|---|
| R18 MULTI acceptance, M0 | 153/247 (94 fail) |
| Replay `[M0:` | 444/485 (41 fail) |
| M0 unit files | 75/83 (8 fail) |

**The honest correct cases this rule would stop.** Each is a restatement clause targeted to rows whose quotes are
another sentence. M0's existing restatement rule does not own any of them, because the clause does not name the row's
field.

| Goal | Clause | Targeted rows (quote elsewhere) |
|---|---|---|
| t-0040fbe66b (router) | "It'll run off a power bank during load-shedding, hence the 5V input, and the telly and my laptop use it." | `voltage` (`input_voltage` = 5V) |
| t-20fcb00ff0 (dining) | "I'd just like a dining set that has bench seating, and that's the whole brief." | item `1`, `bench` (`table_feature` = bench seating) |
| t-32cbbe307e | "The one I do wear sees Saturday errands and Sunday braais, and I want the next one in 100% cotton." | `cotton` (`material` = 100% cotton) |
| t-3553587b35 | "It's a formal affair, so I'm treating it like opening night, with everyone watching from the front row." | `formal` (`occasion` = formal) |
| t-4818b794cc | "I'd like an elegant dress for it, from your Dresses & Jumpsuits range." | item `1` (kind dress) |
| t-b834e3e526 | "Blue is the only thing I've decided on, and anything in that colour will do me fine." | `blue` (`color` = blue) |

**The decisive real-output case.** The real Luna body `recorded/M0/run2:M0:t-20fcb00ff0:1` is currently `correct`, and
so is the M0 dining episode `episode/M0/t-20fcb00ff0` built on it. The body carries the same dining clause, with kind
`objective` and targets `dining_set` and `bench_seating`, both quoted elsewhere. The literal rule turns both from
`correct` into a safe stop. The Kevin router and dining real-body variants, the Anthony honest controls and the Wesley
heldout22 replies built on these ledgers fail the same way.

## Why this is not resolvable within M0's own ledger rules

- M0's ledger rules own a clause through a quoting row (pass 2) or through the restatement rule (field and value). The
  honest and real restatements above name the value without the field.
- Owning them would need a new value-only restatement rule. That is a relaxation the plan does not state, and it must be
  bounded against restatements that carry an extra requirement, for example "Blue, and it must have a hood".
- The C pattern conflicts directly with refusing `partial_row_quote`.

These are design decisions, not local repairs, so no partial rule was shipped.

## Options for the coordinator

1. **Keep pass 2 as delivered.**
   - The false path is strict.
   - The true path is unchanged: grounded targets, the existing restatement and context rules, and the existing code
     ownership of skipped sentences.
   - Record the true-path gap as known. The three flag-true twins probed end to end (`unowned_condition`,
     `relabelled_context`, `mis_targeted`) stop safely in the glasses world (14 actions, no order), but they are not
     refused at compile.
2. **Approve a value-only restatement rule for the true path.** Under it, a clause targeted to a row whose quote is
   elsewhere is owned when all of these hold:
   - it restates that row's own literal value (predicate value or item kind, as words, case-folded);
   - it has no negation;
   - its other text has no strong binding cue (`BINDING_CONTEXT`, `BINDING_EXCLUSION`, a count limit or a further
     literal).

   Add the strong cues to the true-path context check, which already uses `source_binding`.
   - Not probed. By inspection, each of the six honest clauses contains a targeted row's value (5V, bench seating, 100%
     cotton, formal, dress, blue), and so does the Luna dining clause (bench seating).
   - It would refuse 4 of the 5 twins: `relabelled_context` through the context cue, and the three untouched twins.
   - It would leave `partial_row_quote` accepted. That contract is equivalent to an honest one, as shown above.
   - **Not implemented or gated.** It needs its own full gate 1, gate 2 and scan pass, and it relaxes ownership beyond
     the quote, which is why it is put to you rather than shipped.
3. **Change the compile protocol so rows quote their whole clause.** This would need prompt and fixture changes across
   the frozen honest contracts, which are frozen. Not recommended within R18.

## Scratch tools (not durable)

All under `/tmp/claude-1001/s/730787918976/scratchpad/m0fix/`:

| Path | Purpose |
|---|---|
| `agent.fcd81127.py` | the restored pass 2 bytes |
| `agent.tmin.py` | attempt 2 |
| `gate1-p3/` | attempt 1 outputs |
| `gate1-tmin/` | attempt 2 outputs |
| `probes/honest.py` | honest-contract refusals per goal |
| `probes/variant.py` | per-clause residues of the honest ledgers |
| `probes/twins.py`, `probes/e2e.py` | the twin probes |
