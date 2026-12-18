# Evidence for the fork_2 v35 plan

December 18, 2026 in Berlin · [Frozen v34](../../freeze-agent-v34-Codex-2026-12-18.md) · [Decision protocol](protocol-Codex.md) · [Development plan](../../update-plan-agent-v35-Codex-2026-12-18.md) · [Audit](audit-Codex.json)

The working version remains v34. The proposed changes were built in temporary directories. The experiments retain counterexamples because a single wrong payment, invalid edit, lost valid purchase or new delay on a protected route can invalidate a change. The panels overlap and use different judgments. Their totals cannot estimate a race score.

## Follow an instruction to a shop action

| Question | Evidence |
|---|---|
| When does a price condition disappear, and can a previously approved item change? | [Buyer and store instructions](conditions-results-Codex.md), [amounts and cart mutations](limits-final-Codex.json), [quoted releases](relay-final-Codex.json) |
| What if a new restriction arrives while a cart edit is already being considered? | [Entry and nested selection](entry-results-Codex.md), [direct and automatic endings](entry-joint-Codex.json) |
| Why does a renewed restriction fail after a stock event or a partial grant? | [Dialogue transitions](stock-results-Codex.md), [first divergence](stock-trace-Codex.json), [component removals](stock-factor-Codex.json), [independent audit](stock-audit-Codex.json) |
| Can a correct selection still erase a limit or change the wrong item? | [Offer and ownership analysis](choice-results-Codex.md), [finish controls](choice-joint-Codex.json), [two owners](choice-owners-joint-Codex.json) |

The [static inventory](structure-Codex.json) lists 63 methods, 64 call targets and access sites for 45 tracked state fields in v34. Line numbers refer to the frozen control except for the proposed edits and the new contact marker. The [scope check](structure-Codex.py) verifies both Git objects from the build. It compares tokens, syntax and 2,095 compiled blocks for the layout change, checks 1,282 signatures and requires all behavioral changes to stay inside the four named methods. The inventory describes possible dependencies. The shop traces establish which ones the tested paths actually used.

## Combined checks

- The [generator](sources-Codex.py) recreates the [frozen control and all 32 subsets](sources-Codex.json) of the five changes on the compact layout. Applying each subset in reverse order produces the same file. [Six groups of 246 cases in total](joint-Codex.json) compare public traces and per-row errors across all 33 sources. The specialist studies use additional stores and rejected alternatives.
- The [49-group comparison](matrix-Codex.json) retains 3,177 correct results of 4,156 on frozen v34, layout alone, each single change and the complete proposal. [Earlier groups](preserve-Codex.json), [endpoints](endpoints-Codex.json) and [reserve work](reserve-Codex.json) match the control. The [paired comparison](paired-Codex.json) retains 792 identical records. Inherited failures remain visible in the reports.
- The [isolated build](build-Codex.json) and [local checks](gates-Codex.json) pass. All 74 [v29 recordings](grid-Codex.json) reproduce, including the 51 recorded wins. In the [earlier series](past-Codex.json), 288 of 296 reproduce with 201 recorded wins. The two v25 and six v24 divergences are unchanged. Replay stops at the first discrepancy and supplies no new continuation. No live model was contacted.

## Reproduce

Run from the `private/oro` Git root with CPython 3.12 and assertions enabled. Keep the v34 build commit and the earlier analysis folders. The following commands need no paid archives. They regenerate the proposed sources, compare the structural report, verify stored records and exercise the expected refusal to approve release.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v35-plan
K=$(mktemp -d)
python3 -IB "$T/entry-verify-Codex.py"
python3 -IB "$T/stock-audit-Codex.py" | cmp - "$T/stock-audit-Codex.json"
python3 -IB "$T/choice-audit-Codex.py" --control "$F/agent_v34.py" \
    --panel "$T/choice-joint-Codex.json" --owners "$T/choice-owners-joint-Codex.json"
python3 -IB "$T/audit-Codex.py" | cmp - "$T/audit-Codex.json"
code=0
python3 -IB "$T/audit-Codex.py" --release > "$K/report" 2> "$K/why" || code=$?
test "$code" = 1
cmp "$K/report" "$T/audit-Codex.json"
grep -Fx "Release blocked by remaining authorization failures" "$K/why"
```

Run `bash "$T/reproduce-Codex.sh"` on the planning snapshot to repeat the central experiments, build, historical recordings and group comparisons. The [script](reproduce-Codex.sh) uses the existing local v24, v25, v26, v27 and v29 archives under `${ARCHIVES:-../../local-runs}`. Use the reproduction sections in the entry, stock and offer studies for the separate store runs. Later changes to the set of locally compared agents can affect build metadata. The development plan requires rerunning all comparisons on any future installed build.
