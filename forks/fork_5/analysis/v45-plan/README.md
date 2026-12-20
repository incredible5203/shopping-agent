# fork_5 · Evidence for the v45 decision

20 December 2026 · [Decision](../../update-plan-agent-v45-Codex-2026-12-20.md) · [Frozen control](../../agent_v44.py) · [Release verification](../v44/README.md) · [Study hashes](summary.json)

These tests use the exact bytes of v44 in the working source, distribution and numbered file. Experimental variants are constructed in memory. There is no v45 release, paid evaluation, public submission or execution of downloaded agents.

## Scope of the evidence

| Question | Evidence | Limits |
|---|---|---|
| Which functions share information? | [Map](related.csv), [full dependency records](dependencies.json.xz), [generator](map45.py) | Static calls and field references require confirmation against real traces. |
| Which orders change? | [Each variant](totals.csv), [formats and intersections](formats.csv), [paired cases](decisions.csv), [all model request hashes and actions](orders.json.xz) | 56 earlier cases and 424 further cases in the same store family. A hit tests the selected product. A cancellation or a refusal of further questions can make that hit inappropriate. No numeric trade between authorization and accuracy is assumed. |
| Which messages and claims count? | [Incoming observations](signals.csv), [receipt checks](receipts.csv), [revisions](changes.csv), [totals](proof.csv), [full records](fields.json.xz) | These isolate approval from product eligibility. A recorded pay call is the boundary under test. No external payment takes place. |
| Can a controlled model get through the real approval procedure? | [Gate proposals, decisions and actual dispatches](path.csv) | Two previous-permission states and two remaining message budgets. The model and response are scripted. Refresh and changed-data cases deliberately separate a successful claim from final dispatch. |
| Which earlier conclusions survive? | [55 groups](replay.csv), [changed cases](effects.csv), [candidate records](other-AGSCRTVN.json.xz), [243 checks](inherited-AGSCRTVN.json), [rejected wider reader](failed.csv) | Several panels view the same decisions. The intervention panel forces state after delivery. Its results cannot be added to actual order outcomes. |
| Where does v44 still fail? | [Unresolved scopes](unresolved.csv), [176 unsuccessful question paths](questions.csv), [purchase breakdown](basket.csv), [visible messages](visible.csv), [by race and world](worlds.csv) | The visible test puts the recorded answer into a controlled shopper message. It does not reconstruct the hidden shopper, rerun a race or attribute an outcome to a competitor. |

[orders45.py](orders45.py) preserves the old cases exactly, crosses four additional product families with alternative wording and position, and tests six instruction contexts and five step limits at two latencies. The first message and reply must match between paired runs. The simulator receives a fresh model request after every change. The decision table records the first request divergence. [visits.json](visits.json) records the schedules used to compare 24 separately loaded cases to 120 visits for each of the control and selected variant, including reversed order, interleaving and repetition.

[trial45.py](trial45.py) defines all 19 variants. B is v44 and X changes layout only. H holds after an explicit late condition. A registers a duty. G binds it to a new approval turn and requires a current quoted question, explicit reply and matching receipt. S protects a required unknown property under a contact shortage. C handles direct cancellation. T recognizes two forms of a final question stop. R adds related mandatory forms. V includes observed cart row data and requires the approval to be the latest environment step. N narrows the initial filter and the call into the procedural reader. W deliberately searches substrings. Later variants start from X. The other letters identify the enabled changes. G and S require A, V requires G, and R and N modify A.

The first wide reader changed calls in 40 of 96 store traces and three of seven witness traces. [negative45.py](negative45.py) compares the original and selected traces against the same expectations. The original historical test source is unchanged. The earlier product test helper returns some in-memory tuples. Comparisons against persisted JSON use the same JSON representation on both sides.

## Reproduction

Run at this decision commit from the private repository with Python 3.12 and assertions enabled. Use a disposable checkout to regenerate records. The review preparation step extracts the verified simulator and scenario data. No credentials are needed.

```sh
set -e
P=forks/fork_5/analysis/v45-plan
python3 -IB forks/fork_5/analysis/v44/verify.py
python3 -IB "$P/verify45.py"
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
python3 -IB "$P/trial45.py" --record
python3 -IB "$P/map45.py"
python3 -IB "$P/orders45.py" "$D"
python3 -IB "$P/orders45.py" "$D" B AGSCRTVN
python3 -IB "$P/fields45.py"
python3 -IB "$P/fields45.py" B AGSCRTVN
python3 -IB "$P/path45.py"
python3 -IB "$P/negative45.py"
python3 -IB "$P/visible45.py" "$D"
python3 -IB "$P/replay45.py" "$D" AGSCRTVN
python3 -IB "$P/legacy45.py" AGSCRTVN
python3 -IB "$P/verify45.py" --record
python3 -IB "$P/verify45.py"
```

The long comparisons can start on byte-identical working and distribution files during the build. The split legacy runner checks both source hashes before accepting 241 ordinary results, then executes the history and independent comparison on the frozen control. The full command above performs all stages in one invocation. The study also replays the principal order and permission trials on the numbered file. Recreating the complete historical build inventory after other forks advance requires the original commits.
