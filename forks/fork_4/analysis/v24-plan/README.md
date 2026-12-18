# Offline evidence for the fork_4 v24 plan

[Decision, causal analysis and rollback](../../update-plan-agent-v24-2026-12-18.md) · [Frozen v23](../../agent_v23.json) · [Selected trial](out/CFLTG.json) · [Verification manifest](out/verified.json)

## Reading the evidence

[The generator](candidate24.py) reads three pinned v23 blobs from Git, checks identity and writes disposable agent files under `/tmp/oro-f4-v1/v24-plan`. Every change requires a unique source match. [The inventory](anatomy24.py) maps the before and after receiver, method and state references including `self.env`. The temporary trials leave the family source, distribution and freeze untouched.

| Label | Experimental difference |
| --- | --- |
| C, R | Preserve a recognized cross-unit total through a matching edit, or carry every recognized new total. |
| F, X | Resolve a deferred required word equal to the displayed value, or use a substring. |
| L, U | Lock a narrow class of rejected ordinary replies, or lock every cleared reply in that context. |
| G | Screen control instructions in both routes and narrow the test for an unrelated structured answer. |
| J, A | Extend the short interview to all action limits, or count an absent opening key as null. |
| T, W | Add two bounded shade checks, or reject any spelling difference. |
| `CFLT`, `CFLTG` | Rejected pilot and selected revision. Combinations enable all named changes. |

* [probe24.py](probe24.py) first reproduces the v23 reference row from [the build](../v23-build/out) or [v23 planning](../v23-plan/out) with its selected changes applied. A trial's `changes` replaces exactly those reference rows. A row may differ only internally. `changed` counts different transmitted actions and arguments. `extra` sums positive per-case call deltas before savings. `lost` and `added` count lost valid outcomes and newly wrong outcomes. `ungraded` counts protected wire changes. A payment success here is an explicitly required retry. Injected edits end at a transmission boundary. A stopped purchase is never credited as a correct decline by default.
* [selected24.py](selected24.py) compares seven panels with their local units and requires exact case equality. [safety24.py](safety24.py) challenges one-contact interviews using a previously unused listing, conflicting envelopes, command words as property values and ordinary longer sentences. [more24.py](more24.py) includes currency, repeated edits, fresh consent boundaries and compatible and incompatible descriptions. These are scripted shops. Graders for ambiguous answers and price controls retain their original scope.
* [batch24.py](batch24.py) runs 54 jobs. [carry24.py](carry24.py) replaces only the selected final variant in each of 35 v22 reports, normalizing the verified label, hash and sizes. Earlier experimental controls keep their original definitions. The timing job runs eight alternating pairs on 21 cases after warmup. [width24.py](width24.py) explains the retained `extended22` digest change, including the exact internal pending positions. [carryprice24.py](carryprice24.py) compares refresh decisions. [overlap24.py](overlap24.py) substitutes a real integer in the fixture or injects pending state after a response for diagnostic purposes.
* [pilot24.py](pilot24.py) repeats the original 52 exploratory jobs in a temporary sibling directory. The [pilot snapshot](out/early-batch.json) stores a SHA-256 over sorted JSON, the retained comparisons and totals for the eleven probe panels. The two tape reachability jobs were added for the final candidate. [controls24.py](controls24.py) also runs the shared static and behavioral checks on each trial. The [pilot reply failures](out/early-reply.json) remain visible even though both trials pass the common suites.
* [paths24.py](paths24.py) and [reach24.py](reach24.py) stop at request divergence on the 74 recordings. [window24.py](window24.py) and [edit24.py](edit24.py) separately analyze 540 previously recorded v20 tasks using the [local simulator](../v21-plan/paid21.py). The window observer calls the simulator only to grade a projected basket. The edit observer retains each SKU's last positive addition unless later removed, classifies public evidence and compares the cheapest observed match at each decision. A task may have several affected lines. The agents receive no hidden grades. No altered request receives a recorded continuation.
* [switch24.py](switch24.py) and [detail24.py](detail24.py) are seeded counterfactuals without live inference. `after_edit` releases a correction only after a cart change. The three detail feeds supply refreshed, omitted or cached values. Every adverse comparison remains available for checking the sensitivity of the preservation tests.

## Reproduce

Run in `private/oro` with the v23 freeze current and planning files present. The first verification checks the saved evidence, including Git provenance. The remaining commands regenerate reports in place and belong in a disposable checkout with local recordings available. No network or new inference is needed. The peer inventory and timing samples can change, so review them before replacing any manifest. Keep assertions enabled.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v24-plan
lab=/tmp/oro-f4-v1/v24-plan
recordings=../../local-runs/fork4-v2-2026-12-17/paid
mkdir -p "$lab"
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/candidate24.py" base CFLT CFLTG
python3 -IB "$z/probe24.py" new-items F L FL J FJ U X CFLT > "$z/out/new-items.json"
python3 -IB "$z/probe24.py" new-prices C R CFLT > "$z/out/new-prices.json"
python3 -IB "$z/probe24.py" new-offers T W CFLT > "$z/out/new-offers.json"
python3 -IB "$z/probe24.py" fresh-product F L FL J FJ U X CFLT > "$z/out/fresh-product.json"
python3 -IB "$z/probe24.py" fresh-payment C R CFLT > "$z/out/fresh-payment.json"
python3 -IB "$z/probe24.py" final-opening22 A F L FL FJ CFLT > "$z/out/final-opening22.json"
python3 -IB "$z/probe24.py" fresh-shade T W CFLT > "$z/out/fresh-shade.json"
python3 -IB "$z/safety24.py" reply CFLT > "$z/out/early-reply.json"
python3 -IB "$z/safety24.py" reply F L FG LG FLG CFLTG > "$z/out/buyer.json"
for name in price shade
do
  python3 -IB "$z/more24.py" "$name" > "$z/out/extra-$name.json"
done
python3 -IB "$z/selected24.py"
for name in edit24 width24 switch24
do
  python3 -IB "$z/$name.py" > "$z/out/$name.json"
done
python3 -IB "$z/pilot24.py" "$recordings" 7 > "$z/out/early-batch.json"
python3 -IB "$z/batch24.py" "$recordings" 7
for arm in CFLT CFLTG
do
  python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/controls24.py" "$arm" static > "$z/out/originality-$arm.json"
  python3 -IB "$z/controls24.py" "$arm" scan "$recordings"
  cp "$lab/$arm-scan.json" "$z/out/gate-$arm.json"
  python3 -IB "$z/controls24.py" "$arm" history "$recordings" > "$z/out/history-$arm.json"
  for name in panels prefixes matrix interactions decisions limits trace
  do
    python3 -IB "$z/controls24.py" "$arm" "$name" "$recordings"
  done
  python3 -IB "$z/controls24.py" "$arm" collect "$recordings" > "$z/out/$arm.json"
done
python3 -IB "$z/verify.py" > "$lab/verified.json"
```

Pass names after the worker count to rerun individual batch jobs. Inspect `$lab/<name>.log` on failure. [verify.py](verify.py) reconstructs the exact variant identities, graph, per-case changes, preservation comparisons, adverse examples and file hashes. Every inspected case is now development data. Repeat the trials on the physical candidate and add independent cases before any release decision.
