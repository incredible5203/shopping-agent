# fork_5 · Evidence for the v49 decision

20 December 2026 · [Decision](../../update-plan-agent-v49-Codex-2026-12-20.md) · [Frozen control](../../agent_v48.py) · [Release verification](../v48/README.md) · [Study hashes](summary.json)

The study uses v48 as the control. Initial screening ran on the identical verified working and distribution bytes while the release checks ran. The final review pins the numbered file, build and freeze, checks the complete input inventory and reconstructs the comparisons. All proposals run in memory. The shopper harness and scripted model use the current request on every call. The grader’s original merchandise target may remain unchanged after a later cancellation or approval demand. The procedure and merchandise counts therefore remain separate.

## Where to look

| Question | Reproducible evidence |
|---|---|
| Which functions can affect this decision? | [Map generator](map49.py), [functions and state](dependencies.json.xz), [readable rows](related.csv). Incoming edges are possible calls. Use the actual actions for a causal claim. |
| Which orders changed? | [Source transformations](trial49.py), [hashes](sizes.json), [shopper design](shop49.py), [factor trials](shop.json.xz), [full ACR outcomes](full-ACR.json.xz), [totals](totals.csv), [format slices](formats.csv), [paired cases](paired.csv), [changes](changes.csv), [unresolved merchandise cases](open.csv). First tool and model differences are one-based, with zero for identical sequences. The raw records include the inputs to the hearing step, consumer events and actual tool arguments. |
| Why reject broader retries? | [Additional experiment](contrast49.py), [64 independent reply variations](holdout.json.xz), [108 visits per arm](visits.json). The cross panel uses an explicit correction after an extra contact. The transfer panel also tries three related replies the narrow correction rule cannot establish. A blocked or conditional communication can retain a static merchandise target. See the procedure columns before using a grade. |
| Can the reader replace the prior answer? | [Driver](answers49.py), [raw states](answers.json.xz), [1,320 probes per arm](answers.csv), [108 repeated exchanges](turns.csv). The first 1,120 probes cross language, envelope and model return. The other 200 cross request state, available alternatives and question phase. A few rows overlap by construction. The repeat test deliberately sends a second question. Effective facts exclude explicit drops. |
| Which payments remain valid? | [Driver](duties49.py), [full results](duties.json.xz), [totals](authority.csv), [states](states.csv), [grant and terminal tests](grants.csv). These isolates test authority while controlling independent inventory and pricing outcomes. |
| What happens outside the targeted dialogue? | [All 3,912 basket records](catalog.csv), [slices](catalog-groups.csv), [earlier purchase traces](../v48-plan/purchase.csv), [diagnostic interventions](exclusions49.py), [raw interventions](exclusions.json.xz), [first changed checks](exclusions.csv), [outcomes](interventions.csv). The diagnostic wrappers never enter trial or production code. Only rows with a recorded transition are stored after checking every instrumented baseline. The short panel reuses designs. The pricing and procedure panels must not be added into one score. |
| Did the rest of the agent change? | [Combined checks](inherited-ACR.json), [ordinary records by group](historical.csv), [strict path replay](locations.json.xz), [line offsets](locations.csv), [earlier 65 groups](other-ACR.json.xz), [19 subsequent groups](basket-ACR.json), [replay ledger](replay.csv). The ACS control tests the rejected split rule without R. All historical expectations and the original evidence37 assertion remain in place. |

## Reproduction

Use a disposable checkout of this decision with working and distribution files equal to v48. Start in private/oro with Python 3.12 and assertions enabled. The first verification checks the recorded results. Subsequent commands regenerate the trial evidence. Use fresh processes to keep the two store simulators independent. Any changed observation, including concurrent request order, requires review.

```sh
set -e
P=forks/fork_5/analysis/v49-plan
python3 -IB "$P/verify49.py" --full
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
python3 -IB "$P/trial49.py"
python3 -IB "$P/map49.py"
python3 -IB "$P/shop49.py" "$D"
python3 -IB "$P/shop49.py" "$D" --visits
python3 -IB "$P/contrast49.py" "$D"
python3 -IB "$P/contrast49.py" "$D" --full ACR
python3 -IB "$P/duties49.py"
python3 -IB "$P/answers49.py"
python3 -IB "$P/exclusions49.py"
python3 -IB "$P/location49.py"
python3 -IB "$P/basket49.py" "$D" ACR
for a in ACS ACR
do
    python3 -IB "$P/replay49.py" "$D" "$a"
    python3 -IB "$P/legacy49.py" "$a" --ordinary
done
python3 -IB "$P/legacy49.py" ACR --additional
python3 -IB "$P/verify49.py"
```

These are offline behavior checks. No competitor program, paid model, submission or wallet is needed.
