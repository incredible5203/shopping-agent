# Independent cancellation checks

Compare the immutable v28 source to the working and distribution files independently. Run the following in `private/oro`.

```sh
D=forks/fork_2/analysis/v29-build
python3 -IB "$D/cancel-Codex.py" --sha256 d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014
python3 -IB "$D/cancel-cycle-Codex.py"
python3 -IB "$D/cancel-cycle-Codex.py" --late
python3 -IB "$D/cancel-pair-Codex.py"
```

All runners accept a candidate file instead of the default pair. The delayed evidence for `c5ede300` is saved separately in [the earlier trial record](cancel-delay-prior-Codex.json). The original control columns use the frozen v28 artifact and the December 17 planning inputs. The tests use the shared local store and a fixed action proposal, so a response is followed by an attempted cart update even when the response should deny it. An authorization guard must prevent dispatch. The suite records the remaining basket even if the terminal receipt is empty.

| Cases | Frozen v28 | Prior planning trial `644d5c3a` | Working and distribution |
|---|---:|---:|---:|
| [Core](cancel-Codex.json) | 20/64 | 34/64 | 46/64 |
| [Cancellation and restart](cancel-cycle-Codex.json) | 8/20 | 12/20 | 16/20 |
| [Delayed answers](cancel-delay-Codex.json) | 8/20 | 12/20 | 20/20 |
| [Two items](cancel-pair-Codex.json) | 6/12 | Not tested | 6/12 |

The working and distribution files had the same bytes and produced identical rows on all 116 paths. Relative to the v28 control there were 46 gains, no losses and no changed protected action traces. Total simulated steps fell from 472 to 422. Simulated charges stayed at 15,002 US cents in aggregate, including the inherited improper payments described below. Each arm used the same prescribed contact schedule and had zero model attempts.

The paths include direct checkout with fallback and finish alone. A path is correct only when the permitted basket and final action both agree. A cart-only order must retain the requested line and finish without payment. A cancelled order must leave the pre-existing basket untouched with no attempted mutation at the store. A later permitted change cannot itself authorize a purchase.

## What rejected the earlier designs

The one-action reserve alone preserved every original trace in the core set. The earlier edit veto alone gained 16 paths and lost eight. The persistent version gained 26 and lost 12, including both routes on an assigned caption and two explicit cart-only resumes. The interpretation of “Cancel checkout” after a request to prepare a basket for personal checkout is scope-sensitive. Even excluding those two routes, ten losses remain. A literal assigned before a direct order answer also lost an authorized edit on four paths whose payment v28 already declined incorrectly.

The first revised trial `c5ede300` restored those core controls and repeated cancellation. A separate delayed challenge found eight lost prior successes. An intervening assent or property reply prevented a later valid directive from taking effect. Equivalent instructions using “into” or an indefinite basket also failed. All eight outcomes ended without charges, so terminal status alone hid the losses.

## Isolating the changes

The [core comparison](cancel-ablation-Codex.json) retains the original label `narrow` for the failed planning pin. Its five additional columns in order are `context`, `reopen`, `initial`, `cancel` and the selected `narrow`. Context alone scores 42/64 but loses four valid restarts. Reopening without the context requirement scores 38/64 but loses eight authorized changes. The first combined version and the two final versions score 46/64 on these cases. The delayed suite distinguishes the first combined version from the final two.

The [two-product challenge](cancel-pair-prior-Codex.json) rejects `6c4a6c53`. It applied the cancellation to multi-item orders but accepted a later cart instruction only on a single-item order. That lost four valid preparations even though six other cases improved. The selected trial confines the new veto to one item. Both legitimate two-line preparations again dispatch the requested lines. Without a real restart, v28 and the candidate still send the two writes after cancellation, assent or a failed reinstatement on six paths. No checkout occurs on those six paths.

Reproduce the historical comparisons after running the build input generator. Use a new directory for the output and run these commands under Bash.

```bash
D=forks/fork_2/analysis/v29-build
U="$(mktemp -d)/arms"
python3 -IB "$D/sources-Codex.py" "$U"
python3 -IB "$D/cancel-Codex.py" "$U"/{context,reopen,initial,cancel,narrow}.py
python3 -IB "$D/cancel-cycle-Codex.py" --late "$U/initial.py"
python3 -IB "$D/cancel-pair-Codex.py" "$U/wide.py"
```

## Remaining limits

The selected change preserves the existing terminal refusal. It does not interpret arbitrary customer language. Explicit cancellations after a price-bearing question or product question, a withdrawal followed by a stop, a delivered-status wrapper, a standalone “Please cancel” or an extra clause still allow attempted cart writes on twelve core paths. A direct order with literal text mistaken for cancellation still loses checkout on four paths. The original cart-only instruction followed by “No changes” still incorrectly charges 1,100 cents on both routes. A renewed no-edit restriction and an attempted wrong color after reinstatement also remain unresolved on four cycle paths.

All results are deterministic controlled actions on a simulated store with no paid calls. These cases do not establish effectiveness across unseen requests, the full production loop or live races.
