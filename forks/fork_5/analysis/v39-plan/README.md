# Evidence for the fork_5 v39 decision

20 December 2026 · [Decision](../../update-plan-agent-v39-Codex-2026-12-20.md) · [Initial protocol](protocol.md) · [Checks and counts](summary.json) · [v38 freeze](../../agent_v38.json) · [Review archive](../../../../winners/research/race57-59-claude-review/README.md)

This directory contains an offline decision study. The release remains v38. Source variants live only in memory or a disposable directory. No wallet access, provider calls, submission or live checkout. `agent_v38.py`, `agent.py` and `dist/agent.py` are byte-identical to the frozen control. The historical v14 control is pinned separately. Other lines' code and downloaded reference agents were never executed.

**[Follow-up decision](after-v38/README.md)** supersedes the original T selection. The new [question cases](after-v38/scope.csv) and [purchase traces](after-v38/purchase.csv) distinguish a safe fallback from a dropped second instruction. Only K is selected for implementation. Run `python3 -IB forks/fork_5/analysis/v39-plan/after-v38/verify.py` in addition to the checks below.

## Read the evidence

| Question | Records and limits |
|---|---|
| What changed in the field? | [Competition](competition.csv), [live snapshot](race60.json). The latter retains selected public fields and the response digest for 20 December at 11:30:58 UTC, plus a ten-race history extract. An empty field for an absent version is not a zero. The public endpoint changes over time. |
| How often does the same question receive different words? | [Nine-world counts](dialogue.csv), [pair index](pairs.csv), [forms](questions.csv), [transitions](transitions.csv). In the pair index, `episode.step` uses the zero-based episode position within the race file and published step number. Race 59 files are sorted by filename. The pair index includes only groups of two or more. `stable` is a parsed field, scope, relation and value agreement under the handoff's pattern rules. Similar answers to different questions can concern a different field. |
| How does code process those differences? | [16 controlled transitions](settlement.csv), [18 equivalence pairs](equivalence.csv), [188 dependency entries](related.csv), [full graph](dependencies.json.xz). The transition fixture fixes the model extraction and isolates the next state. No label here is a benchmark for a live model. The static graph uses name resolution and can list multiple possible callees. |
| What did Claude actually test? | [Preserved results](handoff.csv), [task comparison](coverage.csv), [replay](stores.csv), [contract probes](contracts.csv). Checksum verification and the saved score formula are reproducible from the archived pack. Only this family's local code is loaded into the stub harness. |
| What can safely change? | [Selection conditions](selection.csv), [width and order](width.csv), [single-contact transfer](focus.csv), [new inventory](products.csv), [resource pressure](pressure.csv), [moved contracts](transfer.csv), [reused module](schedules.csv). In products, templates 0 and 1 explicitly ask about a named attribute and template 2 is indirect. The alternate contract uses a previously accepted description. The split contract pairs new descriptions with separate calls. |
| Why reject broader permission? | [Receipt decisions](receipts.csv), [currency pairs](units.csv), [approval scenarios](approval-stores.csv), [wrong product or missing duty](challenge.csv). A branch result indicates that an obligation is covered. An order requires a later successful gate. In the payment challenge the simulator lacks a seller disclosure rule, so the separate violation column takes precedence. The condition and negative controls are intentionally unorderable. |
| What remained unchanged? | [T inherited suite](inherited-T.json), [overly conservative P](inherited-P.json), [rejected QA](inherited-QA.json), [layout and identities](layout.txt). The history group retains three known strict legacy mismatches under the existing verifier. A separate static comparison checks current scope, reachability and the v38 peer inventory. The other 241 groups compare frozen records, normalizing only instrumentation coordinates where necessary. |

## Trial key

| Arm | Operation |
|---|---|
| B, 14, X | v38, v14, layout-only v38 |
| S, D | Explicit shared modes, separate terminal descriptions |
| L | Narrow a final unproven list to the first field |
| Q, A | Extend the quoted question with a direct grant, extend the grant on a short question |
| QA | Combine those local receipt checks |
| P | Pick the shopper's named field in a single-contact request, with an overly broad exclusion of “without” |
| T | The initial recommendation. Rejected after omitted questions and lost successes on compound requests. |
| U, W, **K** | [Further trials](after-v38/bounded.py). U checks literal labels. W also checks surrounding instructions. K preserves W behavior and fits the historical comparison. |
| Other uppercase combinations | Apply all named transformations. The bypass and nine-change diagnostic are Claude's disposable ablations. The suffix-only control applies the two broad approval patches. |

Each store trial starts a fresh simulator session with a scripted model and a simulated clock. The model can see the synthetic answer key. A degraded script can still obtain information from a visible reply, and the script may count the answer as disclosed even when HEAR drops it. A changed question is answered afresh. Model requests are regenerated. The displayed monetary charges estimate inference from simulated token counts. `amount` records the simulated basket charge separately. `actions` is a truncated hash of the ordered tool and argument sequence. Grade, items, event, contact, budget, limit and wrong-purchase checks are independent of that digest. The schedules compare recorded outcomes and action digests with fresh modules. Similar or repeated panels must not be added together as an independent sample.

## Reproduction

From the private repository root on the planning commit, use Python 3.12 with assertions enabled. The quick check reads the committed evidence and all three control files.

```sh
Q=forks/fork_5/analysis/v39-plan
python3 -IB "$Q/check.py"
```

The commands below regenerate local evidence. Use a disposable checkout when comparing it with the saved files. The archive is verified before extraction. Its utility rewrites scratch paths in a temporary directory. The simulator self-test opens one local loopback listener. The miner harness itself disables sockets. The final three runs are CPU intensive. No current data fetch is needed.

```sh
Q=forks/fork_5/analysis/v39-plan
R=winners/research/race57-59-claude-review
W=$(mktemp -d)
D="$W/review"
python3 -IB "$R/verify.py" --prepare "$D"
python3 -IB "$D/iso/fork5/work/verify.py"
python3 -IB "$D/iso/fork5/work/verify_earlier.py"
python3 -IB "$D/problem_pack/test_simstore.py"
(cd "$D/iso/results/work" && python3 -IB formula_test.py > "$W/formula.out" && diff -u formula_test.out "$W/formula.out")
python3 -IB "$Q/variants39.py" > "$Q/layout.txt"
for study in evidence dialogue questions semantics contracts store fresh challenge width focus products pressure
do
    python3 -IB "$Q/$study.py" "$D" || exit 1
done
python3 -IB "$Q/consent.py" "$D" receipts
python3 -IB "$Q/consent.py" "$D"
for arm in QA P T
do
    python3 -IB "$Q/inherited.py" "$arm" || exit 1
done
python3 -IB "$Q/check.py"
```

`evidence.py` normally uses the stored Race 60 excerpt. The original source was [current](https://api.oroagents.com/v1/public/races/current), with [history](https://api.oroagents.com/v1/public/races/history?limit=10) and the [completed Race 59](https://api.oroagents.com/v1/public/races/c3f2e235-bbae-48dc-9819-de94bb461a04) cross-checked against the archive. Keep a new retrieval in a new dated snapshot. The current row is mutable. Reproduction of historical evidence must not silently substitute a later race.

## Review corrections

The first whole-class layout changed the indentation of an exact test instrumentation marker. Limiting the whitespace change to later method bodies preserved it. A study module initially shared an import name with the historical suite and was renamed before the final runs. The receipt trial originally checked approval prohibitions on unrelated questions, introducing unnecessary helper calls. The final comparison checks the quote pattern first. Neither test expectation nor the original archived review was altered. After the cross-family test revealed a missing procedure and wrong purchases, QA was excluded even though its inherited checks could pass. The implementation and release gates still require live peer comparison, original private tests and independent source and distribution replays.
