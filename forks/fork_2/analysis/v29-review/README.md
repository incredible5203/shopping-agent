# Reproduction for the second fork_2 v29 review

[Decision](../../update-review-agent-v29-Codex-2026-12-17.md) · [Pre-trial protocol](protocol-Codex.md) · [Earlier planning evidence](../v29-plan/README.md) · [Frozen control](../../freeze-agent-v28-Codex-2026-12-17.md)

Run from `private/oro` on Python 3.12. All agent sources produced by these commands stay in a new temporary directory. The two evidence scripts for product information write their JSON beside the scripts. Use a disposable checkout to regenerate those files. The archive commands require the existing local paid histories. The tests never send traffic to a store, an inference provider or a submission service.

## Interpreting the inputs

| Input | Controlled difference |
|---|---|
| `base`, `reserve` | Frozen v28 and the previously checked one-action reserve guard |
| `veto`, `sticky`, `narrow` | Explicit delivered cancellation, then persistence over later turns, then the combined cancellation and reserve experiment |
| `lean`, `rights` | Layout alone and the exact older terminal-aware trial |
| `schema`, `waiver`, `cancel` | Independent changes to that edit mechanism, tested on the same compact layout without the reserve guard |
| `pay`, `write`, `pair` | Bind only payment, only the next permitted write, then both to an observed replacement |
| `first` | Schema, explicit waiver, cancellation and both target checks |
| `second` | Revised handling of destination, prior price, turn context, permission and ambiguity |
| `aligned` | Add the [bounded payment trial](amounts-results-Codex.md) and evaluate fresh terms following a switch |
| `bound`, `together` | Keep the distinction between an order stop and a combined edit ban plus payment hold, then add the one-action reserve check |
| `price`, `amounts` | Bounded payment changes alone on the compact layout, then with the reserve guard |

The [inputs](sources-Codex.json) contain the source digest per arm. To compare independent application orders, the generator puts both snapshots of pre-reply state in one explicit order before checking equality. Neither parse nor dispatch runs between those snapshots. Without this ordering rule the generated sources differ at the two assignments. The two layout passes change only line breaks around short returns. The script compares the syntax tree and compiled code excluding position metadata.

The [paired challenge data](compare-Codex.json) use `arms → input → group → rows → case` to reference entries in `legend`. `late` retains the first 36 substitution checks, `independent` uses the [86-path protocol](switch-protocol-Codex.md) and `challenge` uses [78 extra paths](challenge-Codex.py). `mixed` and `compound` reuse the previous 128 and 64 paths. The original strict wrong-hue expectation was a decline when the proposed ID did not match. In two cases the agent instead blocked that ID and recovered the correct brown line. `recovered` marks those cases separately, leaving the original scoring flags intact. They are outside the 12 lost successes. Do not equate every `unsafe` flag in that group with an observed improper charge.

The [complete matrix](recheck-Codex.json) reads the old 49 groups unchanged. An aggregate run encountered the historical consent assertion, so the wrapper catches an assertion per arm, records its location and preserves the other results. A failed arm has no completed matrix score. The [contract replay](contract-Codex.json) records the intermediate edit, checkout and final charge separately. [Scripted loops](loops-Codex.json) propose an edit once and [retry loops](retry-Codex.json) propose it again. The natural arm leaves the question unchanged. The other three explicitly control the question passed through `send`. A planned tool call can be intercepted before it reaches the shop. Read the actual call list.

## Commands

The first two checks need no private archives. The optional temporary directory argument to the audit verifies all regenerated input files against the committed digests.

```bash
set -eu
Q=forks/fork_2/analysis/v29-review
P=forks/fork_2/analysis/v29-plan
G=forks/fork_2/analysis/v28-plan
python3 -IB "$Q/audit-Codex.py"
python3 -IB "$Q/amounts-audit-Codex.py"
W=$(mktemp -d)
D27=../../local-runs/fork2-v27-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D24=../../local-runs/fork2-v24-2026-12-17/paid
python3 -IB "$Q/sources-Codex.py" "$W/arms" > "$W/sources.json"
python3 -IB "$Q/audit-Codex.py" "$W/arms"
for k in switch amounts-check amounts-state; do
  python3 -IB "$Q/$k-Codex.py" > "$W/$k.json"
done
for k in compare contract loops; do
  python3 -IB "$Q/$k-Codex.py" "$W/arms" "$W/sources.json" > "$W/$k.json"
done
python3 -IB "$Q/loops-Codex.py" "$W/arms" "$W/sources.json" --retry > "$W/retry.json"
python3 -IB "$Q/evidence-history-Codex.py" "$D27"
python3 -IB "$Q/evidence-check-Codex.py"
python3 -IB "$Q/matrix-Codex.py" "$W/arms" "$D26" "$W/sources.json" > "$W/recheck.json"
python3 -IB "$P/reserve-check-Codex.py" "$W/arms" "$W/sources.json" base,reserve,sticky,narrow,price,amounts,bound,together > "$W/reserve.json"
python3 -IB "$P/endpoints-Codex.py" "$W/arms" "$W/sources.json" base,narrow,price,amounts,together > "$W/endpoints.json"
python3 -IB "$G/gates-Codex.py" "$W/arms/narrow.py" "$W/gate-narrow" "$D24" > "$W/narrow-gates.json"
for k in narrow together; do
  python3 -IB "$Q/paired-Codex.py" "$W/arms/$k.py" "$W/paired-$k" "$D25" "$W/sources.json" > "$W/$k-paired.json"
done
python3 -IB "$G/replay-Codex.py" "$W/arms" base,narrow 5 "$D27" "$D26" "$D25" "$D24" > "$W/narrow-replay.json"
python3 -IB "$G/replay-Codex.py" "$W/arms" base,price,together 4 "$D27" "$D26" "$D25" "$D24" > "$W/together-replay.json"
```

Run the rejected package's original check separately. The expected nonzero exit is at [the consent assertion](../../checks/v23_consent.py#L66). The stored [report](together-checks-Codex.json) is the verification output from the first stage of the gate. Do not treat it as a pass or assume subsequent stages ran.

```bash
python3 -IB forks/fork_2/analysis/v24-build/verify.py "$W/arms/together.py" "$W/rejected-logs" --workers 4 > "$W/together-checks.json"
```

Compare temporary reports with their `*-Codex.json` counterparts. The scripts verify original input pins and do not continue a changed model request. The historical digests describe the same archived paths for several candidates, with eight partial prefixes. No paid result for v28 or v29 can be derived.
