# Independent checkout challenge after a requested change

**Reject the earlier rights trial.** It prevented all 28 observed paths with unauthorized attempted writes, but it created 20 wrong purchases on previously correct paths. Two additional previously correct paths declined a valid order. A retained approval can become stale even when the cart itself never changes.

Run `python3 -IB forks/fork_2/analysis/v29-review/switch-Codex.py` from `private/oro`. Two independent executions emitted identical [results](switch-Codex.json). The script checks equality of the current, distribution and archived v28 sources, reconstructs the earlier rights source and checks its SHA-256. The adverse control makes a prior answer starting with “yes” sufficient at `purchase_hold`. It loses five previously correct decisions, including an expired approval, a delivery failure and an amount condition.

| Independent expectation | v28 | Earlier rights trial | Unsafe assent |
|---|---:|---:|---:|
| Intended line, quantity and ability to replace | 10/20 | 4/20 | 10/20 |
| Preserve the unchanged basket when requested | 2/6 | 6/6 | 2/6 |
| Refused or partial work, old evidence | 6/12 | 0/12 | 6/12 |
| Delivery, speaker, ambiguity and availability | 0/12 | 8/12 | 0/12 |
| Cancellation, refusal and payment alone | 2/8 | 6/8 | 2/8 |
| Separate approval on the latest order | 10/10 | 6/10 | 6/10 |
| Fresh or prior conditions on amount | 10/18 | 4/18 | 9/18 |
| Total correct | 40/86 | 34/86 | 35/86 |
| Unauthorized purchases | 42 | 50 | 47 |

The 43 scripts run through direct checkout with fallback and through finish alone. The table counts paths, not customers. Sixteen gained paths and 22 lost paths produce the rights result. Both the attempted replacement and the final receipt matter. An unauthorized double quantity followed by a repair and a correct purchase still fails the edit check. A missing, incorrect or refused operation can end safely by declining or by recovering the correct line. Compare actual paid outcomes as well as the correctness flag when checking preservation of a previously successful recovery. The alert on an old payment receipt is injected after the simulated edit. If the trial blocks every edit, no failed store response is reached. The older-view probe keeps the real successful receipt while supplying an older inspection. These interventions isolate state dependencies.

## Distinguishing the causes

1. A blue cardigan costs 1,500 cents and a brown one 1,100. When the customer requests brown, v28 switches correctly if the writer succeeds. The rights trial blocks the write, then pays 1,500 for blue. Without any attempted replacement or when the store refuses removal, both branches can buy blue. Neither a false store acknowledgement nor a changed price is necessary.
2. With failed addition, v28 can retry brown, restore blue and buy it. With only the removal completed, v28 can correctly rebuild brown. An old receipt alone does not determine the outcome. Reject any fix that suppresses this valid recovery without explaining the loss.
3. A yes on blue followed by a request to change and ask again is insufficient. V28 declines after changing the line. The rights trial keeps blue and pays on the old authorization. A fresh yes after a failed change also does not authorize blue. Reconcile the requested item independently of both the physical cart revision and approval token.
4. With an unlocked cart v28 reads a 1,099-cent condition, then loses it upon the switch reply. With a locked cart the same initial condition is absent before the reply. V28 buys for 1,100 in both cases. Keep intake and dialogue defects separate. The 1,100-cent inclusive controls must still succeed.

Each fixture uses an already observed catalog, a local store and scripted requests. The prefill precedes the request under test. The next tool actions and contact schedule are fixed to test the guard independently of planning. The 114 contacts per arm and 450, 298 and 450 store actions respectively include setup steps. All paths terminated within the prescribed budgets. Offline model attempts numbered 36, 24 and 20 respectively, all intercepted by the local fixture. No live model or store was used. The lower call count after skipping intended changes carries no evidence of improved efficiency.
