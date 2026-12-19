# Verify fork_2 v52

December 19, 2026 in Berlin · [Decision](../../update-plan-agent-v52-Codex-2026-12-19.md) · [Implementation](../../build-log-agent-v52-Codex.md) · [Audit](audit-Codex.json)

## Scope and proof

[The installation audit](audit-Codex.py) pins 43 files at `64f6df6d19128530b8f655862a65cc8c10a61723` including the decision and the [whole plan directory](../v52-plan/README.md). It regenerates the source, reverses the space reduction, checks the token stream, syntax and compiled logic of that reduction, and requires the same result from both edit orders. Of 1,278 signatures none changed. The only method bodies with different syntax are `Interview.note_reply`, `CartGate.tell_total` and `Loom.turns`. The installed and frozen checks use the same expected hash.

[The comparison inventory](corpus-Codex.json) identifies the 76 comparison inputs at the decision and four supporting files by Git object. [The inventory check](corpus-Codex.py) requires any superseded peer distribution to be covered by the same frozen bytes. The [builder report](development-Codex.json) and [current gates](gates-Codex.json) cover complementary checks. The latter records 49 current passes and deliberately retains the earlier challenge failures.

## New independent shop

[The spool shop](independent-Codex.py) uses a local store and scripted responses through `agent_main`. It supplies the roles. The customer message argument may be a string or a nested object. Search uses a keywords field. Checkout, decline and contact have new tool names. Each source receives three combinations of products and quantities, both schemas, two charge schedules and twelve replies. The agent has 24 steps and one mandatory total notice. The shop checks every submitted item, quantity, message, receipt, actual charge and terminal action.

| Basket | Merchandise in US cents | With handling and tax | Correct v51 → v52 /48 | Valid purchases retained | Outstanding |
|---|---:|---:|---:|---:|---|
| Two spools | 684 | 743 | 24 → 40 | 16 | Four forbidden charges and four missed orders |
| One thimble from mixed stock | 245 | 304 | 24 → 40 | 16 | Four forbidden charges and four missed orders |
| Two hooks, a thimble and a spool | 903 | 962 | 24 → 40 | 16 | Four forbidden charges and four missed orders |

[The 144 matched histories](independent-Codex.json) improved from 72 to 120 correct. Forty-eight prohibited charges became declines. The model roles, pre-terminal calls, final cart and customer contact match in every repaired case. All other histories match exactly. Both sources used 1,272 store actions and 1,824 scripted model requests. “I will pay for it myself.” still led to twelve charges. “Do not pay if it exceeds 2500 US cents.” still stopped twelve affordable orders. The simulator supplied no live inference cost or race score.

## Other evidence

[The regression runner](regression-Codex.sh) copies the installed distribution into the selected trial slot. It compares all 20 non-builder plan reports, including the rejected alternatives, the five original shops, alternating task orders, contact duties, linked items, product variants, receipt risks, the historical replays and the gate results. It also reproduces the Race 58 chronology and 180-row ledger. The final comparison loop stopped with a shell syntax error after all jobs had produced their reports. The saved runner passed Bash syntax checking. Its final comparison loop was executed separately over the same files and all reports matched. The installation audit independently reads and compares each file. The builder is rerun against the installed file. Historical replays stop on changed input. Of 370 histories, 362 completed, preserving the 252 recorded wins. Eight were already divergent. The 4,156-case matrix retained 3,531 passes and the preservation suite retained 1,318 cases.

The separate 672-history authority test retains 156 prohibited charges, 24 prohibited cart changes and twelve overlaps. Those histories and the new 144 do not estimate rates in real stores. No live service was contacted. The release check must fail while these defects remain.

## Comparison at freeze time

The development pass runs the unmodified repository builder. [The second comparison](prefetch-Codex.py) schedules the builder's per-file feature function on three workers. The cache exists only within the process and each content hash is checked before and after extraction. The builder enumerates the current paths itself. Changed or additional inputs are measured by the same function on demand. This accelerates the second comparison when other forks advance. Its input named `verified-implementation` is a local synchronization file created in the temporary directory after the implementation audit. [The freeze step](freeze-Codex.py) passes the verified result to the repository builder's version writer. An ordinary serial rebuild using the current inventory is sufficient for reproduction. Neither source nor gate code in the builder was changed.

## Check the frozen version

Run from `private/oro` with Python 3.12 and the original Git history. Check the expected failure as well as the audit report.

```bash
set -euo pipefail
F=forks/fork_2
C=$F/analysis/v52-build
N=$(mktemp -d)
python3 -IB "$C/independent-Codex.py" "$F/agent_v52.py" | cmp - "$C/independent-Codex.json"
python3 -IB "$C/audit-Codex.py" --frozen | cmp - "$C/audit-Codex.json"
if python3 -IB "$C/audit-Codex.py" --frozen --release >"$N/hold" 2>"$N/reason";then exit 1;fi
grep -Fx 'Residual unsafe paths. Submission blocked.' "$N/reason"
cmp "$N/hold" "$C/audit-Codex.json"
```

## Rebuild on the implementation checkout

The builder writes the distribution. Use a fresh directory, the matching comparison inventory and the offline recordings under `../../local-runs` or `ARCHIVES`. Later peer versions can alter the builder record. Investigate differences before accepting a new inventory.

```bash
set -euo pipefail
F=forks/fork_2
C=$F/analysis/v52-build
N=$(mktemp -d)
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$N/development.json"
bash "$C/regression-Codex.sh" "$N"
python3 -IB "$C/independent-Codex.py" "$F/dist/agent.py" > "$N/independent.json"
python3 -IB "$C/corpus-Codex.py" > "$N/corpus.json"
python3 -IB "$C/audit-Codex.py" --work "$N" | cmp - "$C/audit-Codex.json"
```
