# Reproducing the v105 review and v106 decision

22 December 2026 in Berlin · [Frozen control](../../agent_v105.json) · [Investigation](review-Codex.md) · [Decision](../../update-plan-agent-v106-Codex-2026-12-22.md)

**Current v106 plan.** Use the [revised decision](recheck/verified-Codex.json) and [additional checks](recheck/replay-Codex.sh). This directory retains the first-round measurements so the failed alternative can be reproduced.

Use isolated Python 3.12 with assertions enabled in private/oro at this decision commit. The first command checks the archived evidence. The second regenerates the analysis and replaces its evidence files. Use a disposable checkout for regeneration with the same comparison corpus and local recorded-response fixtures. The isolated agent variants are written to a fresh temporary directory. No live inference, signing or submission is part of the driver.

```bash
bash forks/fork_2/analysis/v106-plan/replay-Codex.sh --check
bash forks/fork_2/analysis/v106-plan/replay-Codex.sh
```

[The constructor](trials-Codex.py) takes the immutable v105 digest as input. The original profiles used the byte-identical distribution and scratch copies during verification. The default reproduction uses the numbered file. The graph and visits were checked against that file after the freeze. Counts for three catalog reads may vary with iteration order. [The repeat test](repeat-Codex.py) checks their location and the underlying visits and state transitions. CPU samples vary and carry no pass threshold. Team comparison counts reflect the available local archive.

## Follow one failure

1. Locate a row in [the primary ledger](ledger-Codex.tsv) or [chronological ledger](timing-Codex.tsv). The [primary cases](cases-Codex.json.xz) include both the original contract and uninstrumented observation. [The nested trace](ledger-Codex.json.xz) records state before and after the methods in that path. The [pair](first-Codex.json) and [call comparison](routes-Codex.json) give an independently successful control.
2. Use [the state index](state-Codex.tsv) and [conditional locals](conditional-Codex.tsv) to follow writers and readers. Query the graph for a specific field or look up a local using the spelling in [the inventory](variables-Codex.tsv.xz).
3. Inspect the [124 branch comparisons](branches-Codex.json), [timing changes](decisions-Codex.json), [individual effects](effects-Codex.tsv) and [seller histories](schedules-Codex.md). The full comparison keeps only differences from v105. [Its loader](full-Codex.py) reconstructs the baseline from the archived control chain and checks each panel digest against the numbered versions.

```bash
python3 -IB forks/fork_2/analysis/v106-plan/index-Codex.py Loom.cart_pause
xz -dc forks/fork_2/analysis/v106-plan/variables-Codex.tsv.xz | grep 'Interview.note_reply' | grep -w active
```

## Read the experiments

[The design](design-Codex.md) separates authorization, cost, identity, timing and exhaustion. [Focused interventions](contrast-Codex.json) test 11 variants. [Continuity](continuity-Codex.json) varies the timing and repetition of price replies. [The first buyer comparison](buyer-Codex.json) checks direct grants, separate clauses and non-grants. [The additional text experiment](literal-Codex.json) compares four ways to describe display text and their later releases. [The reconstruction experiment](intent-Codex.json) is observational. It never dispatches a delayed operation.

The initial variant **inscribed** is superseded by **scoped** after the [follow-up comparison](recheck/README.md). **stable** is the earlier, narrower wording trial. Both preserve the first protected basket. **both** refreshes it on later price replies. **strict** ignores a later edit grant. **pause** and **joined** test early blocking. Comparison against these rejected variants helps expose false improvements in aggregate pass counts. A zero in the chronological charge column does not mean that every other test family is clear.

[Verification](verify-Codex.py) reconstructs trial hashes and checks retained visits, deltas and controls. [Gate checks](gates-Codex.json) bind independent static, transport, compatibility and comparison results to the selected bytes. [The decision record](verified-Codex.json) is a plan artifact. Only v105 has been frozen.
