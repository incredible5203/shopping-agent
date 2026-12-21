# Reproduce the fork_2 v97 review and v98 decision

21 December 2026 in Berlin · [Frozen control](../../freeze-agent-v97-Codex-2026-12-21.md) · [Failure analysis](review-Codex.md) · [Decision](../../update-plan-agent-v98-Codex-2026-12-21.md) · [Trial design](design-Codex.md)

## Coverage before interpretation

| Axis | Observed contrasts | What the contrast cannot show |
|---|---|---|
| World and order | 22 primary groups, additional fee and recovery conditions, trail lighting, outdoor and cards. Compare isolated, mixed and reversed orders on fixed subsets. | A different mix of merchants or live model responses can change the rates. |
| Inventory versus requested contents | Single, held, partial, homogeneous and mixed requests, different quantities, variants, alternatives and linked items. [The primary dimensions](residual-Codex.json) count requested item lines and units independently. | A one-line task can have several approvals. Requested variety alone cannot measure catalog variety. |
| Seller and action interface | Set and relative changes, shared and distinct completion, direct and finishing routes, corrected quantities, absent or invalid totals, shipping, positive fees and ambiguous fields. | A new schema may change the meaning of an omitted field. Never infer absence of fees from an empty response. |
| Customer and sequence | Approval, conditional price, withdrawal, edit only, quote, seller, failed delivery, new permission and later refusal. Same closing instruction before and after the edit opportunity. | An earlier unauthorized edit remains an error even if the ending looks correct. Free-form and multilingual coverage is incomplete. |
| Resource and outcome | Compare individual actions, quantities, payment, receipts, pending work, steps, local requests, contact and final state. Report internal attempts separately. | Deterministic stores do not estimate the cost or reliability of a different dialogue model. |

## Audit trail

* [The primary ledger](residual-Codex.json.xz) retains every failing key and representative actions by script. [Static state](state-Codex.tsv), [function index](functions-Codex.tsv), [all variable sites](variables-Codex.tsv.xz), [flow](flow-Codex.json.xz) and [runtime reads and writes](trace-Codex.json.xz) refer to the unchanged numbered source. For all 35 failure and script combinations [the matched traces](first-Codex.json.xz) include an observed success from the same panel and the differences between their inputs. The [component log](components-Codex.json) covers objects outside the main instance. An unobserved static path may still execute elsewhere.
* [The compact contrasts](contrast-Codex.json) use a shared control plus deltas in [the archive](contrast-Codex.json.xz). The six source hashes and order digests pin the experiments. [Chronological replay](complete-Codex.json) covers seven complete groups. It uses [the original buyer histories](../v96-review/histories-Codex.json.xz), [split decisions](../v96-review/split-Codex.json.xz) and [v97 changes](../v97-build/authority-Codex.json.xz). [Independent combinations](interactions-Codex.json) test the two interventions in the same visit and the protected comparison.
* [State transitions](path-Codex.json.xz) contain the before and after values for five alternatives. Each instrumented run must produce exactly the ordinary visit. [The distribution check](screen-Codex.json) runs the selected source in another order against all 30 groups. [The verifier](verify-Codex.py) reconstructs the candidate identities, action comparison and count summaries. None of the overlapping studies may be pooled.

## Local commands

Run from `private/oro` at this decision commit under isolated CPython 3.12.15. The first block checks the archives. The second regenerates study records in the repository. Disposable agent files stay under the temporary directory. No network, wallet, live purchase, submission or model service is required.

```sh
J=forks/fork_2/analysis/v98-plan
bash forks/fork_2/analysis/v97-build/replay-Codex.sh --check
python3 -IB "$J/profile-Codex.py" --check
python3 -IB "$J/repeat-Codex.py"
python3 -IB "$J/index-Codex.py" --check
python3 -IB "$J/verify-Codex.py"
python3 -IB "$J/index-Codex.py" Loom.cart_rule
```

```sh
set -eu
J=forks/fork_2/analysis/v98-plan
q=$(mktemp -d)
mkdir -p "$q/profile"
python3 -IB "$J/profile-Codex.py" --repeat "$q/profile"
python3 -IB "$J/repeat-Codex.py" "$q/profile"
python3 -IB "$J/first-Codex.py"
python3 -IB "$J/trials-Codex.py" "$q"
python3 -IB "$J/experiment-Codex.py" "$q"
python3 -IB "$J/path-Codex.py" "$q"
python3 -IB "$J/interactions-Codex.py" "$q"
python3 -IB "$J/screen-Codex.py" "$q" joint
python3 -IB "$J/trials-Codex.py" "$q/full"
python3 -IB "$J/experiment-Codex.py" "$q/full" --complete joint
python3 -IB "$J/verify-Codex.py"
```
