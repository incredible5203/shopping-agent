# Evidence from frozen fork_5 v18 · 19 December 2026

[Decision](../../update-plan-agent-v19-Codex-2026-12-19.md) · [Protocol](protocol.md) · [Frozen control](../../agent_v18.json) · [Summary](summary.json) · [1,270 paired rows](effects.csv) · [Verifier](verify19.py)

The [control](core19.py) pins the three sources, manifest and earlier evidence to freeze `3cdf2da42bec30df55c21bd5153a97202220bd30` and build `81be3025b3c0bc15ceb061d7b042724e54750a1e`. The [inventory](dependencies.json.xz) covers 1,129 definitions and 520 state fields. [trial19.py](trial19.py) uses unique replacements in memory and keeps the working release unchanged. All measured source hashes and sizes appear in `source` in the summary.

## Evidence map

* [probes19.py](probes19.py) supplies 32 question histories and 106 choice histories. A field list invokes the real composer. The intentional label mismatch in `skew` is distinct from the aligned reverse-order control. The supplied interpretation is independent of the raw message. The driver invokes customer contact, interpretation, selection, cart, permission and terminal calls.
* [owners19.py](owners19.py) injects one active later condition when the entrypoint first evaluates an edit. Each of the 16 states is tested for seller and origin, under advice and an independently chosen edit. This gives 64 rows. A paid line is correct only when the target and quantity match. The separate `cleanup_failure` field records a surviving cart after a requested cleanup. An unpaid basket can still violate that instruction.
* [edge19.py](edge19.py) contributes 52 counterexamples and positive controls. [fresh19.py](fresh19.py) contributes 36 more after the initial proposals. Both sets became development data. The [16 previously opened checks](confirm19.py) use the earlier cases and verify the regenerated control against the frozen results. [The 29 v18 interfaces](../v18/hold18.py) and [935 earlier comparisons](../v18-plan/effects.csv) complete the 1,270. The schedules reuse situations, products and readings.
* [last19.py](last19.py) keeps 28 confirmation rows outside that total. The first combined trial tested on this schedule included G. After historical review, G was removed and the remaining source digest was also fixed before replay. These cases are now open. G has no seller condition to act on here. The selected purchase and refusal outcomes are unchanged by its removal.
* [proof19.py](proof19.py) records method calls and executed lines in 15 scenarios per arm. The [v18](v18-proof.json.xz), [rejected seller change with the other edits](QPSLVEG-proof.json.xz) and [selected](QPSLVE-proof.json.xz) traces must reproduce their respective ordinary records exactly. Each source's line numbers refer to that particular in-memory program.
* [measure19.py](measure19.py) verifies the target, actual lines, stock, price, required contact, termination, steps, messages and simulated debit using the prior drivers. The ledger contains paid lines, both final carts, changed actions, request sequences, available suggestion differences and deltas from v18. A blank suggestion comparison means that driver has no suggestion field. Model responses are generated from each current scripted request. The simulated debit excludes injected interpretations.
* The [separate historical comparison](G-history.json.xz) isolates the effect of G. The original expectations stay intact. The verifier records every changed panel key and its two scores, then verifies all other histories under the original checks. The selected combination must pass those checks directly. Inspect the [historical injection](../v11-plan/panel11.py#L41), the [older edit store](../v14-plan/stores14.py#L100) and [the new injection](owners19.py) before interpreting the apparent conflict.

## Trial names

| Arm | Scope |
|---|---|
| Q, P | Recognize the opposite order of two adjacent fields and short polite forms respectively |
| S, L | Resolve a complete two-word phrase with a courtesy marker and a response naming its field |
| O, V | Require the full disjunction in the reading, or accept either retained member when both are explicit in the original |
| E, D | Enable empty-list recovery for supported forms. D omits the corresponding ordinary-list check to isolate discovery |
| B, N | Two rejected interpretations of a bare exclusion |
| G, T | Withhold unsupported seller and origin evidence even if absent everywhere, or require every absent field. Both rejected |
| R | Withhold an insert at the recommendation point. Rejected for repeated requests |
| QPNSLOEG | Failed on missing-value markers, a partial interpretation and the historical seller panel |
| QPSLOEG | Failed on a legitimate partial reading and the historical seller panel |
| QPSLVEG | Preserved the initially paired endpoints but failed the separate historical seller comparison |
| **QPSLVE** | Selected after removing the seller policy and rerunning the schedules |

## Reproduce from the private repository root

Files use `arm-group.json.xz`. [verify19.py](verify19.py) defines the exact experiment matrix. The default checks the pinned inputs, regenerates the source sizes, digests and dependency inventory, reruns the instrumented histories and recomputes all outcome and regression checks from the recorded files. `--only` executes selected named groups. `--full` additionally executes all experiments again including extensive historical and static comparisons. A fresh comparison needs access to peer data or the corresponding content-addressed fingerprints. Archived winners are parsed as data only.

```sh
python3 -IBu forks/fork_5/analysis/v18/verify.py
python3 -IBu forks/fork_5/analysis/v19-plan/verify19.py
python3 -IBu forks/fork_5/analysis/v19-plan/verify19.py --only v18-probe QPSLVE-probe v18-seller QPSLVE-seller v18-last QPSLVE-last
python3 -IBu forks/fork_5/analysis/v19-plan/verify19.py --full
```

All groups were run during collection. The main new probes and last checks were repeated from the immutable sources. The full command is provided for independent replay. No outside model request or live submission is part of this evidence.
