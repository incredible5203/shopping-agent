# Fork 2 v27 follow-up experiments

December 17, 2026 · [Decision and gates](../../update-plan-agent-v27-followup-Codex-2026-12-17.md) · [Earlier experiment](../v27-plan/README.md) · [Planning rule](../../../../AGENTS.md#test-for-regressions-before-finalizing-every-update-plan-user-december-17-2026)

All miner sources in this study are temporary. Run the scripts from `private/oro` on the frozen v26 tree. The scripts use local fixtures and recorded requests. They need no credentials. Some adverse trials deliberately buy without permission in the simulated store, lose correct outcomes or exceed the file limit.

## Reading the evidence

| Question | Results |
|---|---|
| What exactly ran? | [Source hashes and sizes](arms-Codex.json) include the 188 dictionary checks by caller. `prior` is the source selected in the preceding plan. `last` is the only trial recommended here. |
| Which authority changes fail? | [Permission](permission-Codex.json) keeps the 51 prior cases and adds 48. [Safety](safety-Codex.json) repeats both sets on the later sources, tests 16 reversals, runs the original v23 assertion and checks the temporary comparison. Zero checkout and zero edit are distinct expectations. [Quotation probes](quotations-Codex.json) explain why all payment-veto proposals are excluded, including the version that passed the earlier restart tests. |
| Why limit the unit check to checkout? | [Unit controls](units-Codex.json) show an approval error. [Interactions](interaction-Codex.json) compare direct checkout and automatic repair across 80 cases. [Checkout](checkout-Codex.json) exercises two basket sizes, changed facts, three attempts and the last action. The modeled use of a message is separate from the maximum number allowed. |
| How did the alternative question and replacement choices perform? | [Questions](questions-Codex.json) measures disclosure, including independent shopper variants. [Replacements](replacements-Codex.json) enumerates local one-unit transactions and separates unjudged listings from rejected ones. Only the analyst sees catalogue-wide outcomes. |
| What survived full replay? | [Initial trials](replay-Codex.json), [checkout-only trials](replay-checkout-Codex.json), [revised trials](replay-revised-Codex.json) and [quotation trials](replay-quoted-Codex.json) report changes by task, measured prefixes and recorded successes. Any changed continuation is unknown. The same 222 histories are reused across arms. |
| Did the older tests pass? | [Verification](range-verification-Codex.json), [paired variants and legacy differences](range-preservation-Codex.json) and [originality scan](range-team-Codex.txt) apply to `last`. The rejected integrations also have [revised checks](revised-verification-Codex.json), [legacy differences](revised-preservation-Codex.json), [scan](revised-team-Codex.txt), [extended quotation checks](quoted-verification-Codex.json), [branch results](quoted-preservation-Codex.json) and [scan](quoted-team-Codex.txt). The earlier [shared matching change](verification-Codex.json), [its branch tests](preservation-Codex.json), [scan](team-Codex.txt), [checkout-only integration](checkout-verification-Codex.json) and [its scan](checkout-team-Codex.txt) show why a green standard suite alone is insufficient. |
| Does the extra work cost time? | The [CPU and Python allocation study](resources-Codex.json) samples the refusal and checkout checks on three history sizes. Treat timings as host-specific and repeat them on the actual build. |

The `actual` arrays in permission, quotations, safety, checkout and interaction reports index each report’s own trace table, starting at zero. The quotation report keeps 59 original cases and a separate set of 16 further probes under `additional`. Use the case names from that population in order. A null count means that suite does not collect the field. Money in scripted shops is in cents. Recorded calls use the archived response and its cost only while the whole prefix is identical.

| Disposable name | Interpretation |
|---|---|
| `prior`, `reserve` | The previous numeric extraction and private comparison containers, then dictionary extraction alone on top of them |
| `permission`, `units`, `questions` | Original cart and payment veto, guarded two-way unit comparison, last-contact question reordering |
| `both`, `joint`, `stress` | Original veto and conversions without or with the dictionary saving, then the latter plus reordered questions |
| `payment`, `lower`, `final`, `with_question` | Payment-only veto with a narrow restart rule, rejection in shared product checks, their combination on the reserve, and the same combination with reordering. The name `final` refers to this rejected intermediate experiment. |
| `last`, `selected`, `also_question` | **Recommended unit veto only at dispatch**, that veto with the first payment-only version on the reserve, and the same combination with reordering. `selected` in this directory still mishandles later permission. |
| `revised`, `guarded` | Revised payment-only rule on the prior plan, then its integration with the dictionary saving and dispatch-only unit veto |
| `quoted_only`, `quoted`, `wider` | Ten quotation pairs with the payment veto, then its integration with the dictionary extraction and final range check, then an in-memory wider-span probe on the quotation cases. Only the quotation script creates `wider`. |

## Reproduce the controlled trials

Use CPython 3.12. The previous planning commit is `649551795`. Its pinned working and frozen controls must be available. Each block below uses the shell variables established here.

```bash
set -eu
F=forks/fork_2
A=$F/analysis
B=$A/v27-plan
Y=$A/v27-followup
T=$(mktemp -d)
W=$T/trials
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
git show 649551795:forks/fork_2/agent_v26.py | cmp - "$F/agent_v26.py"
python3 -IB "$B/space-Codex.py" "$T/prior" > "$T/space.json"
cmp "$B/space-Codex.json" "$T/space.json"
python3 -IB "$Y/arms-Codex.py" "$T/prior" "$W" > "$T/arms.json"
cmp "$Y/arms-Codex.json" "$T/arms.json"
python3 -IB "$Y/resources-Codex.py" "$W" > "$T/resources.json"
python3 -IB "$Y/permission-Codex.py" "$W/prior.py" > "$T/permission.json"
for check in interaction safety quotations
do
    python3 -IB "$Y/$check-Codex.py" "$W" > "$T/$check.json"
done
for check in permission interaction safety quotations
do
    cmp "$Y/$check-Codex.json" "$T/$check.json"
done
```

## Reproduce the archive checks

The following checks require all three local paid archives with their original names. The question experiment locates the two older archives relative to the newest one.

```bash
python3 -IB "$Y/units-Codex.py" "$W/prior.py" "$D26" > "$T/units.json"
python3 -IB "$Y/questions-Codex.py" "$D26" "$W/prior.py" > "$T/questions.json"
python3 -IB "$Y/replacements-Codex.py" "$D26" > "$T/replacements.json"
python3 -IB "$Y/checkout-Codex.py" "$W" "$D26" > "$T/checkout.json"
python3 -IB "$Y/replay-Codex.py" "$W" "$D24" "$D25" "$D26" > "$T/replay.json"
python3 -IB "$Y/replay-Codex.py" --checkout "$W" "$D24" "$D25" "$D26" > "$T/replay-checkout.json"
python3 -IB "$Y/replay-Codex.py" --revised "$W" "$D24" "$D25" "$D26" > "$T/replay-revised.json"
python3 -IB "$Y/replay-Codex.py" --quotes "$W" "$D24" "$D25" "$D26" > "$T/replay-quoted.json"
for check in units questions replacements checkout replay replay-checkout replay-revised replay-quoted
do
    cmp "$Y/$check-Codex.json" "$T/$check.json"
done
```

## Reproduce the source, behavior and originality gates

Use the same local public and comparison sources as the earlier plan for a byte comparison of the scan output. A changed reference pool needs a separately recorded scan. `decisions-Codex.py` from v26 requires unchanged dispositions even on originally unsafe orders. The recommended `last` source retains all five historical omissions. The all-equal assertion fails on three corrected dispositions for the rejected payment-veto trials. The paired script compares those cases explicitly, then runs the original admission, restriction and variant checks without modifying their assertions.

```bash
G=$A/v25-build
V=$A/v26-build
for trial in last quoted guarded final selected
do
    case "$trial" in
        last) label=range- ;;
        quoted) label=quoted- ;;
        guarded) label=revised- ;;
        final) label= ;;
        selected) label=checkout- ;;
    esac
    S=$W/$trial.py
    O=$T/$trial
    mkdir "$O"
    python3 -IB "$A/v24-build/verify.py" "$S" "$O/logs" --workers 4 > "$O/rev-checks.json"
    python3 -IB "$G/duties.py" "$S" --records "$D24" --require > "$O/rev-duties.json"
    python3 -IB "$G/local_tests.py" "$S" > "$O/rev-holds.json"
    python3 -IB "$G/independent.py" "$S" > "$O/rev-ind.json"
    python3 -IB "$G/transport.py" "$S" > "$O/transport.txt"
    cmp "$V/transport-Codex.txt" "$O/transport.txt"
    python3 -IB "$A/v26-plan/verification-Codex.py" "$S" "$O/rev" > "$O/verification.json"
    cmp "$Y/${label}verification-Codex.json" "$O/verification.json"
    python3 -IB "$A/v23-build/team.py" "$S" > "$O/team.txt"
    cmp "$Y/${label}team-Codex.txt" "$O/team.txt"
    if test "$trial" = last
    then
        python3 -IB "$V/decisions-Codex.py" "$S" "$D25" > "$O/decisions.json"
        python3 -IB - "$O/decisions.json" "$V/decisions-Codex.json" <<'PY'
import json, sys
from pathlib import Path
new, old = [json.loads(Path(p).read_bytes()) for p in sys.argv[1:]]
assert new.pop("source") != old.pop("source")
assert new == old
PY
    fi
    if test "$trial" != selected
    then
        for check in guards variants refusal actions
        do
            python3 -IB "$V/$check-Codex.py" "$S" "$D25" > "$O/$check.json"
        done
        python3 -IB "$Y/preservation-Codex.py" "$S" "$O" "$D25" > "$O/preservation.json"
        cmp "$Y/${label}preservation-Codex.json" "$O/preservation.json"
    fi
done
```
