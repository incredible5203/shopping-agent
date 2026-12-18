# Offline evidence for the fork_4 v22 decision

[Plan and stop conditions](../../update-plan-agent-v22-2026-12-18.md) · [Frozen control](../../agent_v21.json) · [Machine checks and file hashes](out/verified.json) · [Selected trial](out/OTPRADLHVY.json)

These tests compare disposable code generated from the v21 freeze. They do not update a miner. The working tree must be at the v21 source and distribution for the shared scan. A future implementation needs a separate comparison against both physical files.

## Reading the evidence

- [candidate22.py](candidate22.py) reads three identical Git objects. [anatomy22.py](anatomy22.py) pins the final experimental bytes. [The index](out/anatomy22.json) lists class bases, method definitions and call sites, ordinary field readers and writers, and accesses through `self.env`. The index is conservative. Repeated definitions resolve through inheritance. Use the actual traces for observed execution.
- [evidence22.py](evidence22.py) validates 540 recorded stores using [pinned simulation inputs](../v21-plan/paid21.py). It records a task at the first cart edit and at exit. An empty history uses its final state for both. In [the projection](out/evidence22.json), `negative` excludes contradictions, `prefer` prefers exact positive observations, and `require` demands one for every named requirement. The projection deliberately supplies correct process completion to the offline grader. It does not rerun inference. `blocked` records a field conflict in the original cart. `mismatch` in the summary counts approval detector differences. The task group with that name means an incompatible cart at decline.
- [paths22.py](paths22.py), [reach22.py](reach22.py) and [prefix22.py](prefix22.py) use a different local corpus of 74 recordings. The drivers compare requests, trace callers, and preserve the original answer boundary. `OTPRAD` is the first reader-count discrepancy. [Its record](out/first-prefix.json) distinguishes a changed accessor count from a changed decision. [controls22.py](controls22.py) loads the established suites and uses a neutral label in the trace driver to avoid inherited experiment-name interpretation.
- [rank22.py](rank22.py) changes only the choice among exposed listings and varies the hidden truth. [owner22.py](owner22.py) supplies specific extraction results and tests writes to the choice ledger. Its unit of recovery is a safe edit. [opening22.py](opening22.py) drives separate full scripted shops, including two indistinguishable omitted fields with different truths and one legal late recovery. Outcomes are retained per task in [rank](out/rank22.json), [owner](out/owner22.json) and [opening](out/opening22.json).
- [permission22.py](permission22.py) runs a buyer through the actual order gate. [delivery22.py](delivery22.py) varies receipt shape and injects price, quantity or cancellation after the answer. [transport22.py](transport22.py) calls the simulation buyer on the actual question in a populated cart and varies the reply envelope. The short and wait controls deliberately replace the buyer text. [phrasing22.py](phrasing22.py) uses a separate set of instructions, restrictions, conditions and corrections. No changed question receives a historical continuation.
- [panels22.py](panels22.py) compares the original controls to archived results before examining changes. For the malformed-receipt adversary it retains unfinished episodes in the report instead of presupposing completion. [boundaries22.py](boundaries22.py) adds alternate approval duties, offers and payment consequences. [extended22.py](extended22.py) covers other tool counts. [overlap22.py](overlap22.py) supplies clocks or pending state as diagnostic interventions, never as new miner evidence.
- [scope22.py](scope22.py), [recheck22.py](recheck22.py), [kept22.py](kept22.py), [adjacent22.py](adjacent22.py) and [repeat22.py](repeat22.py) isolate older suites in dedicated processes. The v15 payment report is [payment15](out/payment15.json), distinct from the v21 [payment fixtures](out/payment.json). The old [shop flag](out/shop17.json) remains visible. Verification requires all three specific color corrections and unchanged stock behavior.
- Some files store all baseline rows and only changed trial rows. Reconstruct a trial by overlaying its rows on the baseline. For entry and stores a method-count change alone can create a row. Compare `wire` and the request counters separately. Some panels score only a boundary, so an absent completion field contributes no completion count. The 32 and 15 injected edit boundaries in checkout and charge are intentional. Never sum overlapping fixtures into one score.

## Experiment key

| Arm | Purpose |
| --- | --- |
| O, I, M | Closed-store opening reader, broader reader, and the adverse treatment of missing attributes. M modifies O or I. |
| T, K, L | Narrow recovery limit, blanket early stop, and lazy checks for unnecessary reader calls. |
| P, Q, R | Negative-only current payment evidence, deliberately permissive receipt, and retaining an existing block after an identical edit. |
| A, B, H | Explicit order proposal, global intent expansion, and the exact obligation restriction. |
| V, Y | Current delivery and order identity, then an explicit approval followed by an unconditional instruction. |
| D | Prevent a narrow class of misleading single-row offers. |
| `OTPRADL`, `OTPRADLH`, `OTPRADLHV`, `OTPRADLHVY` | Full retained controls for each successive candidate. The earlier hashes identify adverse or incomplete trials. Only the last is selected. |

## Reproduce

Run from `private/oro` with the existing Python environment and assertions enabled. The first command verifies the saved reports, regenerates the source identities and dependency index and repeats the projection from the compressed fixtures. It needs no local recording directory. The longer run requires the original local recordings and rewrites reports. Use a disposable checkout of this planning commit for regeneration. No network request or model key is needed. Peer inventories and timing depend on the machine and checkout.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v22-plan
lab=/tmp/oro-f4-v1/v22-plan
recordings=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"

python3 -IB "$z/candidate22.py" base OTPRAD OTPRADL OTPRADLH OTPRADLHV OTPRADLHVY
python3 -IB "$z/measure22.py" "$recordings" 6
python3 -IB "$z/prefix22.py" OTPRAD "$recordings" > "$z/out/first-prefix.json"
python3 -IB "$z/controls22.py" OTPRAD history "$recordings" > "$z/out/history-OTPRAD.json"
for arm in OTPRADL OTPRADLH OTPRADLHV OTPRADLHVY
do
  python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/controls22.py" "$arm" static > "$z/out/originality-$arm.json"
  python3 -IB "$z/controls22.py" "$arm" scan "$recordings"
  cp "$lab/$arm-scan.json" "$z/out/gate-$arm.json"
  python3 -IB "$z/controls22.py" "$arm" history "$recordings" > "$z/out/history-$arm.json"
  for name in panels prefixes matrix interactions decisions limits trace
  do
    python3 -IB "$z/controls22.py" "$arm" "$name" "$recordings"
  done
  python3 -IB "$z/controls22.py" "$arm" collect "$recordings" > "$z/out/$arm.json"
done
python3 -IB "$z/verify.py" > "$lab/verified.json"
```

[measure22.py](measure22.py) accepts a list of report names after the worker count to rerun a subset. Its 46 jobs have separate logs in `/tmp/oro-f4-v1/v22-plan/panel-logs`. [verify.py](verify.py) asserts the retained checks and adverse comparisons and produces a digest for every archived Python driver and raw JSON report. Recheck the exact selected hash, row changes and approval boundaries before any future build. All these cases are now development evidence.
