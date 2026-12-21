# fork_2 v93 implementation evidence

21 December 2026 in Berlin · [Approved scope](../../update-plan-agent-v93-Codex-2026-12-21.md) · [Build record](../../build-log-agent-v93-Codex.md) · [New water supply counter](filters-results-Codex.md)

## Source identity and coverage

[Reconstruction](implement-Codex.py) pins commit `1744d6d93d9c33989af48a421c0fa22d96d4ed44` and verifies 79 inputs. These are the 76 decision files, the approved plan and the two prior installed source copies. It checks v92 against its numbered artifact. After expanding the shared import and removing the three lines in the buyer reply handler, both original bytes and the original syntax tree must be recovered. The only new behavior sets a cart pause and retains the strictest applicable amount. The size-only control covers all 236 direct uses of the same regular expression library function.

The [execution check](execution-Codex.py) uses the source path supplied at invocation. It verifies all [48 observed histories](execution-Codex.json) against full uninstrumented actions and checks first-turn state at the changed statements. Complete and partial held orders have different outcomes. A strict tie, a tighter second amount, a genuine zero ceiling, literal instructions, a seller and a failed contact are independent controls. Conditional payment still passes through final validation.

## Paired and historical evidence

* The [ten full matrices](../v93-plan/README.md) regenerate the frozen control and implemented candidate. The selected program must match the previously scored visit, individual losses must remain zero and each saved difference must match. Additional tests cover interleaving, replacement inventory observations, second-stage hypotheses, response attribution, amended products, contacts, price revisions and stock. Fresh paired timing and garbage-collection samples check action reserves and completion under varying local workload. Exact clock readings are run dependent.
* The [new shop](filters-Codex.py) exercises the changes outside the original panels. The [ledger](filters-Codex.json.xz) retains every action. The script rechecks every 47th sorted visit in reverse order. Predictions and internal proposals are distinguished from posted writes, contacts and purchases.
* The [historical comparison](history-Codex.py) separately compares 13 result collections and reviews 470 changes of state in 96 traced histories after mapping line numbers and restoring the spelling of the standard library search call. Historical shop jobs were divided into three sets, followed by one alternating comparison over the complete results. The historical replay uses existing local recordings. No inference request was sent externally.
* The [installed gate](development-Codex.json), independently compiled trial, [team report](team-Codex.txt), [71 broad result digests](../v93-plan/observations-Codex.json) and [validation record](validation-Codex.json) agree. The previous five incomplete historical groups remain visible, including the inherited failing exit at 38/42. The 49 current local checks passed separately. The [verifier](verify-Codex.py) requires evidence before [archival](freeze-Codex.py).

## Reproduction

Run in `private/oro` with isolated CPython 3.12.15. The first three commands check the numbered source after later work. The last rebuilds the evidence in a disposable checkout of this version with the same peer inventory, old local recordings and loopback. It invokes the installed builder. The live validation used separate scratch directories and scheduled independent jobs concurrently. The replay script provides the corresponding ordered commands.

```sh
H=forks/fork_2/analysis/v93-build
python3 -IB "$H/implement-Codex.py"
python3 -IB "$H/execution-Codex.py" forks/fork_2/agent_v93.py
python3 -IB "$H/verify-Codex.py" --frozen
bash "$H/replay-Codex.sh"
```
