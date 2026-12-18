# v21 development checks

The starting hypothesis is that v20 can see the right details yet accept an inexpensive row that contradicts a literal, category-bound requirement. The fixed cart checks cover quantities, price, options and revisions. The need checks can pass vacuously, match a subset or defer to a probabilistic judgement. An exact shopper constraint should disqualify an incompatible row before price ranking and again before consent or purchase, without creating any positive permission. The competing explanation is that the store did not expose a qualifying row. Measure exposure independently, then exercise the actual selection and cart boundaries.

Separate experiments test whether rejection is recoverable with the remaining contact budget and whether authenticated checkout history should depend on unrelated tool count. Reject any new payment, any lost valid action, any silent change to consent or any unexplained cost. Test a deliberately overbroad cross-category restriction and a permissive price rule. Preserve the observed failures even when a proposal is dropped. All inspected material is development evidence.

## Decision and evidence

[Final scope and root causes](../../update-plan-agent-v21-2026-12-18.md) · [Frozen control](../../agent_v20.json) · [Verification summary](out/verified.json) · [Paid local simulation](../../../../notes/race52-57-simulation-Codex/results-Codex.md)

- [paid21.py](paid21.py) checks compressed fixtures, code, both payment-stage pins and terminal results. [paid21.json](out/paid21.json) records original task IDs, first edit, final additions, detail and answer times, defects, contact paths, peer successes, model calls and charges. The optimum and grade are offline labels. `exposed` means a winning listing on each line and the decisive contents were returned, including an answer when required. An empty cart uses the decline boundary. A top-level brand can be visible on a search page. A different field needs an opened record. Step 0 denotes no exposure. An item can fail on a disallowed value despite an affirmative order reply.
- [shadow21.py](shadow21.py) is a diagnostic on unchanged public observations. It assumes correct routing and supplies the public ID key. It compares price alone, the explicit and reply predicates, the two older readers, a detail-only rule and positive evidence. `positive` requires actual named evidence where the parser found a term. The grading function separately evaluates the proposed basket with process flags fixed true. `force` instead keeps the recorded cart, question and consent. The fixture-specific category and budget reader belongs only to this diagnostic. `S` in the output is a hypothetical cheapest remaining row, independent of the actual selection heuristic.
- [candidate21.py](candidate21.py) starts from the committed v20 bytes. E and R add negative checks by origin. N treats an explicit null as missing. S uses both origins in the existing selection paths. J limits raw listing intake to non-replayed detail, offer and comparison results and covers a further specifications dictionary. W and C change payment protection. G, L and U are deliberately adverse alternatives. O and I are opening experiments before and after catalog identity learning. `ERSWC` missed nulls. `ERNSWC` lost valid orders on summary/detail transitions. Only `ERNSJWC` is selected.
- [fields21.py](fields21.py) uses seeded state, two limits and real cart calls in the inherited offline proxy. It calls `observe` on inspection responses, then exercises the regular picker or deliberately bypasses it. Graded purchases require the expected SKU and applicable guard. A forced decline earns no recovery. The control contains every row and other arms retain deltas. [source21.py](source21.py) tests summary replacement by direct detail or comparison. [entry21.py](entry21.py) drives `agent_main` with scripted completions and records phases, method counts, transmissions, costs and completion. It does not represent live model behavior.
- [duty21.py](duty21.py) counts field mentions with the simulation tokenizer and compares the real order-intent predicate to paid consent events. Its separate controls inject an extracted need, a wrong owner, missing extraction or an old unaccepted fact. The final model citation is deliberately affirmative. Only the same stage and a unique label can be distinguished directly by the tested functions. [permission21.py](permission21.py) compares broad basket intent with a controlled, explicit question. An independent purchase instruction after an unrelated question is kept ambiguous. Plain yes on a request to hold, display, share or confirm only a total is unauthorized.
- [legacy21.py](legacy21.py) compares original v20 fixture rows before any trial, then varies tool count and the unit. The extended harness changes only the width generator and fixture replies. [overlap21.py](overlap21.py) separately diagnoses old clock and stale-state problems. [anatomy21.py](anatomy21.py) maps shared state. Local aliases and dynamic dispatch still require review.
- [controls21.py](controls21.py) retains the original trace assertions under a neutral label. The v9 driver reserves letter W for an unrelated historical reader and initially expected two extra calls. All 27 current traces must match exactly. Older model histories use the original local recordings and stop at first divergence. All scripts here are offline.

## Reproduction

Run in `private/oro` with the repository's existing offline test dependencies and assertions enabled. [audit.py](../../../../notes/race52-57-simulation-Codex/audit.py) uses the committed evidence. The 74-history suites also need the local recordings in the path below. The quick verification reads archived reports and regenerates pinned identities, the state index and checksums. The remaining commands regenerate measurements. Timing values and peer counts can change with machine load and later repository state. Compare their gates and source hashes separately.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v21-plan
lab=/tmp/oro-f4-v1/v21-plan
recordings=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB notes/race52-57-simulation-Codex/audit.py
python3 -IB "$z/candidate21.py" base ERSWC ERNSWC ERNSJWC
for name in paid21 shadow21 duty21 fields21 permission21 entry21 source21 anatomy21 overlap21 scope21
do
  python3 -IB "$z/$name.py" | cmp - "$z/out/$name.json"
done
for name in paths21 reach21
do
  python3 -IB "$z/$name.py" "$recordings" | cmp - "$z/out/$name.json"
done
for name in checkout extended display
do
  python3 -IB "$z/legacy21.py" "$name" | cmp - "$z/out/$name.json"
done
for name in prior intersections interface replay reversal authority
do
  python3 -IB "$z/recheck21.py" "$name" "$recordings" | cmp - "$z/out/$name.json"
done
python3 -IB "$z/recheck21.py" timing "$recordings"
for name in choices shortages challenge payment
do
  python3 -IB "$z/kept21.py" "$name" | cmp - "$z/out/$name.json"
done
for name in choice16 entry16 stock16
do
  python3 -IB "$z/adjacent21.py" "$name" "$recordings" | cmp - "$z/out/$name.json"
done
for name in inventory endings dialogue groups17 width17 shop17
do
  python3 -IB "$z/repeat21.py" "$name" | cmp - "$z/out/$name.json"
done
for arm in ERSWC ERNSWC ERNSJWC
do
  python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/controls21.py" "$arm" static
  python3 -IB "$z/controls21.py" "$arm" scan "$recordings"
  python3 -IB "$z/controls21.py" "$arm" history "$recordings" | cmp - "$z/out/history-$arm.json"
done
for arm in ERNSWC ERNSJWC
do
  for name in panels prefixes matrix interactions decisions limits trace collect
  do
    python3 -IB "$z/controls21.py" "$arm" "$name" "$recordings"
  done
done
```
