# fork_5 after v50 · experiments for the v51 decision

[Decision and rollback rules](../../update-plan-agent-v51-Codex-2026-12-21.md) · [Frozen control](../../agent_v50.json) · [Release verification](../v50/README.md) · [Counts and hashes](summary.json) · [Function map](related.csv) · [Full dependency graph](dependencies.json.xz)

The numbered control, distribution and working file are the same 898,258 bytes. Freeze commit `81987107e8cd9e4522ddbb29dbbb1800b8bb45b8`. The manifest records build tree `8279e3e78c4c09fd802d983270214e19fe9f61c2`, which contains the verified fork_5 changes from `9402e29bd`. The current source was never used as a replacement for a different frozen control. The rejected first and second v50 trials have their own digests and comparisons in [shared.md](shared.md). All later B rows use the final bytes. The proposal exists only as a temporary program.

## What was measured

| Evidence | Method and interpretation |
|---|---|
| [774 numbered replays](routes.csv) · [collector](routes51.py) | Rerun the same 23 synthetic designs across supported, modified and ambiguous endings and three scripted model modes. The wrapper observes calls to `dispatch_issue` and nested `order_view` without asking the agent an extra question or reading the store again. For each row the entire underlying record must match the [release controls](../v50/agent-transfer.json). The sample is the first rejected dispatch, otherwise the first dispatch, otherwise empty. Veto events can recur. Each episode has one outcome. |
| [Single shared operation](shared.md) · [final tests](shared_final_summary.json) · [cases](shared_policy.csv) · [held-out phrases](shared_holdout.csv) | Test the role map before any action, capture actual attempted sends, then replay complete visits. Keep candidate-specific checks with their original base. The final comparison has 54 summarized groups. The positive controls intentionally expose unsafe broad mappings. The first-send mock stops at a send and cannot measure a completed purchase. |
| [Answer schedules](dialogue.csv) · [individual edits](factor.csv) · [generators](dialogue51.py) and [factorial replay](factor51.py) | A new separate-tool description is applied to four product families. Test two answer positions, blank and conflicting structured readings, two price ranks and simulated latency. Rows with `policy=base` are the 304 matched schedules per arm. Three interventions contribute 96 additional ten-step rows per arm in the first table. The second table repeats B using the numbered file, adds E and F separately, then requires MEF to match every EF field except the arm name. |
| [Boundary study](pressure.csv) · [generator](pressure51.py) | For each of five alternatives use 72 cases at six step limits and 40 negative or conditional near matches. The full answer includes a conditional, a quotation, another owner, a late approval requirement or cancellation. Price and reader are paired on the boundary subset. Do not attribute those effects separately. |
| [Combined](combined.csv) · [generator](combined51.py) · [dispatch instrumentation](dispatch51.py) · [sent calls](dispatch.csv) | Each of four alternatives gets 64 matched cases under three interfaces. One deliberately removes both aliases immediately before normal resolution. The second wrapper observes `Loom.act`, `dispatch_issue` and `_EnvLane.call` and rechecks action sequence, steps, total, end, grade, contacts and cost. A proposal is distinct from a transmitted call. A merchandise hit can bypass the checkout checks. |
| [Joint transfer](transfer.json) · [replay](transfer51.py) | Compare MEF with every original release row, including action digest and simulated expense. Recheck the 80 incomplete maps, 144 schemas, 72 missed duties, 12 isolated visits, 52 interleaved visits, 144 product cases and 58 additional request or reply clauses. The separate shared study has a different 48-visit schedule. No pooling of these panels. |
| [Revisions](withdrawals.csv) · [edits](edits.csv) · [counterexamples](branches51.py) | Independent state transitions on the numbered file and temporary alternatives. The target direction is fixed independently of what the stub reports. The cart receipt is injected using the intended operation so a wrong outbound call cannot cancel a wrong receipt rule. Joint accuracy requires both. Combined DSR must reproduce the corresponding separate effects. No purchase score is inferred. |
| [State probes](diagnostics.txt) · [dependencies](residual51.py) | The call and field map covers 1,138 definitions and 536 fields. The 130 selected rows give callers, callees, source ranges, reads, writes and mutations across eight stages. Static edges are possible connections. The [public observation study](../../../../winners/research/race60-Codex_jasmine/generalization_jasmine.md) supplies saved examples for helper probes, with synthetic negative controls identified separately. |

Every end-to-end rerun starts with the same input and scripted policy. The simulator generates a fresh reply from the current request and store state. No later model response from another action history is spliced into a changed path. The scripted reader can use the fixture target. Product credit, recorded refusals, contact obligations and order authority must be read separately. `micro` is a simulated cost multiplied by one million. `amount` is in the store's units. Neither is a bill.

## Checks and reproduction

Use Python 3.12 from `private/oro` at the decision commit, with the original Git history and saved public observations. No remote model or wallet is needed. Use a fresh checkout for a replay of earlier versions. An altered working agent will intentionally fail the source check. These commands leave the recorded files unchanged.

```sh
set -e
P=forks/fork_5/analysis/v51-plan
python3 -IB forks/fork_5/analysis/v50/verify.py
for check in shared_check shared_history shared_confirm residual51 branches51 verify51
do
    python3 -IB "$P/$check.py"
done
W="$(mktemp -d)"
LAB="$W/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$LAB"
for check in routes51 dialogue51 factor51 pressure51 combined51 dispatch51 transfer51
do
    python3 -IB "$P/$check.py" "$LAB"
done
python3 -IB "$P/verify51.py"
```

[Shared-tool reproduction](shared.md) also documents generating the historical comparisons. Its record commands are intended only for a scratch checkout. [verify51.py](verify51.py) reconstructs the exact proposed sources, checks the frozen digest, validates episode keys and transitions, rechecks the combined transfer digests and compares the stored data hashes. The more expensive replay scripts regenerate individual episodes. None of the panels predicts an official score or confirms the cause of the submitted agent's missing actions.
