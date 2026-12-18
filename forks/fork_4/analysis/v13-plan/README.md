# Offline evidence for the fork_4 v13 plan

The [decision record](../../update-plan-agent-v13-2026-12-18.md) selects **CNQELVMU** for a future build. [The verifier](verify.py) reconstructs the trial texts from [frozen v12](../../agent_v12.json), checks saved comparisons and emits [the evidence manifest](out/verified.json). The selected text is a disposable 849,080-byte experiment. Its SHA-256 is `2e7b0c96d12328676388ab6bc72c0c2fb015023c2ac9832486c48d35f2d3af6e`. There is no v13 build, freeze, live evaluation or submission here.

## Experiment map

| Question | Tests and evidence |
|---|---|
| Which functions share the affected state? | [AST comparison](out/anatomy13.json) of v12 and the final text, including callers, definitions, field accesses and inheritance. [The indexer](anatomy13.py) limits the detailed references to selected names and compares all existing definitions. Static reach is separate from runtime observations. |
| Can a receipt guard be absent after a valid grant? | [Approval review](approval/README.md) with [single and joint changes](approval/approval.json), [rejected alternatives](approval/alternatives.json), [old controls and purchase probes](approval/replay.json) and [delivery shapes](approval/delivery.json). C, N and Q each remove 16 distinct repeats from the unflagged 468. |
| Can an edit or a returned index reinstate a prohibited action? | [Independent clock review](independent/README.md), [isolated and combined trials](independent/aggregate.json) and [first deliveries](independent/envelope.json). E checks the actual outbound index. L enforces physical exhaustion. The extra follow-up F remains separate. |
| Can a repeat be necessary even when closing is unsafe? | [Independent service review](receipt/README.md), [paired controls](receipt/comparison.json) and [delivery challenge](receipt/delivery.json). V narrows the new declaration case. M retains a warning across exact confirmations. |
| What changes under the first-delivery contract? | [Pinned public sources and 216 checks](out/interface.json), [final parity and 74 historical boundaries](out/final-interface.json), [historical reach without U](out/reach.json). T and U had identical tested behavior. U removes one ineffective write. Global normalization failed the service review. |
| Would broader closing rules recover the residual cases? | [Alternatives](closing13.py) and [153 intersections](out/intersections.json) retain the failed trials. [Final check](out/final-intersections.json) preserves 41 allowed follow-ups and ten residual risky histories. A prescribed probe records an attempted action separately from a transmission. |
| Can the seven old purchase gaps be restored safely? | [Paired endings and inspection](out/authority.json) and [final replay digests](out/final-cases.json). The reserve experiment uses the local name T only in this report. W relaxes service evidence and I reuses permission after a read. These flags are independent of the delivery experiment. |
| Are the stock or price alternatives ready? | [Previous stock rules](out/supply.json), [price and operation rules](out/reversal.json), [narrower evidence tests](out/selection.json) and [new counterexamples](out/stress13.json). Additional inspection of the same basket did not identify a line to replace. Neither price reversal was corrected by the revised trials. |
| Did the integrated versions preserve earlier behavior? | [Rejected combination](out/CNQELGRKJ.json), [core](out/CNQELVM.json), [first delivery T](out/CNQELVMT.json), [selected U](out/CNQELVMU.json) and [last historical replay](out/history-CNQELVMU.json). All four pass the legacy suites. Only the independent service and transfer challenges exposed the lost results in the rejected combination. |
| Did resource and dispatch behavior change? | [Final 406](out/final-prior.json), [dispatch, scheduling and billing](out/final-replay.json), [internal reader counts](out/readers13.json), [paired timing](out/final-timing.json), [shared gate](out/gate-CNQELVMU.json) and [local originality](out/originality-CNQELVMU.json). |

The first integrated failure combined G, a broader warning rule, R, the initial edit carry in the receipt review, and K and J, the closing restrictions. The local receipt module calls R its E experiment. The main E flag always denotes the edit ordinal. Module-local F and L in the service report refer to rejected service alternatives. Use [the composer](candidate13.py) for integrated names.

## What was rerun

- The control and isolated experiments use the same fixed grading within each family. CNQELVM is the selected core without the public delivery extension. Its 22 older transfer panels, 6,831 histories and 54,306 scripted calls matched the v12 manifest. The 3,735 service comparison belongs to this core. The first-delivery extension U was introduced after checking the public response format. Its effect is measured against both v12 and the core.
- U matched the core on the six approval panels, both the 372 and 336 service comparisons, and the typed 522. One initial concurrent request pair arrived in the opposite order in the 746. Its other fields agreed. A fresh run of that observation reproduced the original order. The independent reports retain the earlier T and 840-case order variations as well. A complete repeat remains required for built files.
- On 48 prior billing histories, `simple_sale` ran 54 times instead of 48. [The additional instrumentation](readers13.py) identifies six receipt-only checks on prior contract disclosures. All six returned false. The action digest, accounting, costs, completion, other instrumented counters and held states matched. The first attempt to repeat final dispatch checks stopped before writing a report. A complete new run produced [the final record](out/final-replay.json). No partial record was used.
- Cases labeled as prescribed continuations, seeded decisions, transport stops, withheld orders or open histories do not by themselves establish autonomous success. Prior historical transcripts are read locally and stop at the first changed or unavailable request. Never sum counts across these related panels. No new model response, real settlement or qualification result was measured.
- Independent inputs, private runners, message bodies, raw traces and paid records stay outside Git. The three independent folders contain the comparison logic for candidate changes, aggregate results and the available lock and digest references. Reproducing those private observations requires the protected inputs. Checking a stored manifest cannot replace independent execution.

## Reproduction from the private repository root

Use the repository Python with monitoring support and enabled assertions. The pinned local public reference is read through Git. The old paid directory supplies historical input only. These commands create disposable variants under `/tmp/oro-f4-v1/v13-plan`. They do not execute archived winners.

```bash
f=forks/fork_4
z=$f/analysis/v13-plan
lab=/tmp/oro-f4-v1/v13-plan
paid=../../local-runs/fork4-v2-2026-12-17/paid
arm=CNQELVMU
python3 -IB "$z/candidate13.py" base C N Q CN CQ NQ CNQ E L EL V M VM CNQELGRKJ CNQELVM CNQELVMT "$arm"
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/anatomy13.py" | cmp - "$z/out/anatomy13.json"
python3 -IB "$z/authority.py" | cmp - "$z/out/authority.json"
python3 -IB "$z/intersections.py" | cmp - "$z/out/intersections.json"
python3 -IB "$z/readers13.py" | cmp - "$z/out/readers13.json"
python3 -IB "$z/interface13.py" "$paid" | cmp - "$z/out/interface.json"
python3 -IB "$z/selection13.py" "$paid" | cmp - "$z/out/selection.json"
python3 -IB "$z/stress13.py" | cmp - "$z/out/stress13.json"
```

Run `selection13.py` before `stress13.py` to create the alternative texts. The following commands reuse unchanged earlier controls. Inspect schedule ordering independently if concurrent arrivals change. Compare timings by paired medians and exact results. The scan requires both working files at v12 and uses the current peer inventory, so counts and fingerprints can evolve.

```bash
for test in prior replay reach supply reversal
do
    python3 -IB "$z/carried.py" "$test" "$paid" | cmp - "$z/out/$test.json"
done
for test in prior replay cases intersections interface
do
    python3 -IB "$z/final13.py" "$test" "$paid" | cmp - "$z/out/final-$test.json"
done
python3 -IB "$z/carried.py" timing "$paid"
python3 -IB "$z/final13.py" timing "$paid"
for test in panels prefixes matrix interactions decisions limits trace
do
    python3 -IB "$z/controls13.py" "$arm" "$test" "$paid"
done
python3 -IB "$z/controls13.py" "$arm" history "$paid" | cmp - "$z/out/history-$arm.json"
python3 -IB "$z/controls13.py" "$arm" collect "$paid"
python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer | python3 -IB "$z/controls13.py" "$arm" static
python3 -IB "$z/controls13.py" "$arm" scan "$paid"
cmp "$lab/$arm-scan.json" "$z/out/gate-$arm.json"
```

Use the same retained commands with `arm=CNQELVM` for the core. The two other integrated arms have retained and history results. Static and shared scans are recorded for the core and final U. Use fresh independent cases for every future build decision.
