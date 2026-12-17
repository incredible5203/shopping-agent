# Isolated D20 observations

The [final comparison](summary.json) found no changed observation across 929 checkout and 113 KL decision points. All 109 accepted states agreed with the independent full audit. Neither proposed veto had an isolated graded exposure. Leave both out of any release decision until they meet the stated evidence threshold.

The [pinned result](summary.json) for `2a7e0061…` provides **no graded support for either new hard veto**. Across all four arms, no observed fault, incident evidence, payable amount or block status changed. B alone, E alone and both together each added zero isolated and zero overlapping reasons and removed none. These histories cannot establish whether the new checks improve the outcomes of a held contradiction or a direct price instruction. Preserve the existing permission and charge controls. Keep the candidate isolated.

| Archive | Histories | Accepted passes / failures / unknowns | Comparable / incomparable accepted preflights | Unscored histories | Unscored and incomparable |
|---|---:|---:|---:|---:|---:|
| Checkout | 104 | 46 / 38 / 3 | 60 / 27 | 25 | 24 |
| Basket | 22 | 11 / 11 / 0 | 22 / 0 | 0 | 0 |

All 109 accepted states matched the complete candidate audit. The 929 checkout and 113 basket observations include model proposals, dispatch attempts, repeated checks and wire calls. They overlap and do not supply additional grades. The experiment leaves approval identity, conditional budgets and alternative discovery fixed. It cannot establish their safety or coverage.

## Reproduction

Run in `private/oro` with assertions enabled. Use a staged candidate with completed source, inheritance, team and reachability checks. Set `P` to the [v12 reviewed output directory](../../v12-build/README.md), `S` to the new candidate directory and `SHA` to its independently recorded digest. Choose an unused output path.

```bash
D=forks/fork_3/analysis/v13-build/audit
python3 -IB "$D/check.py"
python3 -IB "$D/veto.py" "$P/agent.py" "$P/audit.json" "$S/agent.py" "$SHA" "$S/veto.json"
python3 -IB "$D/check.py" "$S/veto.json" "$S/audit.json" --summary "$S/veto-summary.json"
cmp "$D/summary.json" "$S/veto-summary.json"
```

The [reader](veto.py) uses the [v10 observer](../../v10-build/audit.md) and its pinned v8 repair controller. Only the detached proposal observer changes. The controller receives matching recorded replies, retains its own decisions and plays every action. Each arm must reproduce the v12 audit's typed exchanges, steps, reads, messages, endings and amounts. The observer sees the visible evidence and evaluates purchase faults before transmission. Independent grades enter afterward. Each accepted order contributes once. Refused attempts, repeated envelopes, declines and unaccepted proposals receive no order grade.

The control runs the candidate with the two relevant observer methods restored from v12. B enables the candidate's `allocation_faults`, including its effect on owner assignment. E enables the candidate's `record_refusal`, including the subsequent checkout evidence. BE enables both. The control retains all other candidate changes, so attribution covers these two method changes only. A removed reason is recorded separately. An additional reason is isolated when the control has no blocker and the other single change contributes none. The combined column uses the control alone as its comparator. The accepted-order ledger retains the explicit reasons in all four arms.

A majority requires strictly more independently graded failures than passes among isolated exposures. A zero denominator, a tie and a majority of passes all leave a new hard exclusion unsupported. Unknown grades remain separate. Existing procedure, permission and evidenced price safeguards still apply. The [cross-check](check.py) requires exactly the same accepted-state hashes as the integrated candidate's full audit. It checks which preflights are comparable independently from which episodes are unscored. Results at an unmatched boundary describe the original controller's proposal only. They do not predict how the candidate would continue.
