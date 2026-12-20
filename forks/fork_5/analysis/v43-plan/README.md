# From the frozen fork_5 v42 to the v43 decision

[Decision](../../update-plan-agent-v43-Codex-2026-12-20.md) · [Frozen source](../../agent_v42.py) · [Release verification](../v42/README.md) · [Selection and hashes](summary.json)

This directory contains offline comparisons. All alternatives are generated in memory from the same 898,746 bytes. No file here is a numbered agent or an instruction to submit one.

## Protocol and interpretation

* The [full graph](dependencies.json.xz) covers all definitions and tracks state. The [view by stage](related.csv) includes incoming calls, outgoing calls and reads, writes or mutations. A static edge alone does not demonstrate a decision. Each replay uses real Interview and Loom methods under the stated fixtures.
* [Trial generator](trial43.py) · [Sizes](sizes.json). B reads v42, X changes indentation in Chains and Follow. The syntax trees and all 2,019 compiled units match. A takes an empty interpretation at the first position of a two-field question, D allows either position and K also handles an isolated crowd flag. Each passes the new fact to ordinary scheduling. P and Q respectively use D and K but suppress reordering for a recovered fact. T retains the previous first-topic retry if only a crowd flag was returned and the answer names the second field. R adds whole-sentence requirements and set/keep constructions. V adds short exact alphanumeric values. J allows a bounded reference to the current product and emphatic commitments. These three can be added to the single-field rule alone. N deliberately uses a single matching catalog value anywhere in the reply and bypasses the sentence and meaning checks. It is a negative control.
* [Reading](reading.json.xz) contains stored-condition, target-aware and explicit action results by arm. [Decisions](decisions.csv) list every stored-condition run of B and the selected arm. [Products](products.json.xz) and [language](language.json.xz) retain each tool, argument, event, final order and model request digest. Every changed request is answered from the new state by a deterministic simulator. No later recorded model output is spliced onto a changed prefix. The test selector in [reader41](../v41-plan/reader41.py) chooses using active equality clauses and public catalog rows. It is an experimental consumer. The separate target-aware selector can choose correctly even when those clauses are missing.
* [Totals](totals.csv) and [breakdown](by-product.csv) report gains, losses and signed resource changes from B. [Changed cases](changes.csv) lists changed records of Q, K, N, TRV and TRVJ plus lost successes or newly wrong orders of any arm. IDs in the parsed panel index the original 670 designs. Other panels are zero based. `first_model` is one based, with zero denoting no recorded request difference. Micro-units are simulated model charges, not the merchandise price. The 300 product cases include 32 scope controls whose hidden target may be unavailable under the request. The 432 language cases contain 144 gradeable statements and 288 probes. On a probe the hidden test target is deliberately left in place for the simulator. The only criterion is preservation of the baseline trace. Neither its apparent grade nor a purchase there establishes that the shopper authorized the result.
* [Dispatch cases](cases.csv) use the actual delivery and hearing methods, a scripted model object, known catalog and controlled receipt callbacks. [Signals](signals.csv) counts a positive only for the precise expected stored clause. An unsupported change means the active facts differ from B in an ineligible case. [Cold hearing](cold.csv) isolates a rejected draft that touched counters before confirming dispatch. It reproduces a fixture failure. No live exception rate is inferred. [Visits](visits.json) stores four run orders. Each invocation checks complete case equality against an isolated module.
* [Visible fields](visible.csv) join the archived reply hashes to previously observed product attributes. [Summary](public.csv) and [worlds](worlds.csv) use different denominators. A two-topic question produces two rows, one per property. The 317 follow-ups are a subset of 565 recognizable single questions. The 1,608 two-topic turns add 3,216 property opportunities. A hypothetical single-item task, exact request, clear envelope, empty interpretation, two contacts and for single questions an eligible prior split are supplied. The product name is approximated by the question text. Coverage is conditional on those assumptions and the available pre-turn detail records. It cannot establish the historical miner's private state or predict an order.
* [Other panels](other-TRVJ.json.xz) contain the remaining 39 earlier groups. The outer filename identifies the code. Inner arm labels are retained by historical drivers. [Order mechanisms](orders.csv), [paired cases](pairs.csv) and [newly wrong outcomes](risk.csv) join the earlier cart experiments only after checking their frozen control digests. The family switch changes products, sellers and attributes together. The step margin is added to the number of requested lines. Changing the line count therefore changes both obligations and the absolute step allowance. The interventions F, IEF and NIEF are historical evidence. They are never applied to a numbered release.
* [Unresolved demands](unresolved.csv) tracks the 173 remaining misses. [Withdrawal experiment](stop43.py) and [results](stop.json.xz) vary two products, field order, an ordinary request, a prior approval duty, a prior contact ban and eight responses under a scripted first crowd flag. Five non-global messages include a topic restriction, reported speech, a reversed instruction, a split and an unrelated item. The post-delivery interventions set the existing contact flag, with optional current-order pause. This isolates consumers of the flag. The shopper simulator continues to disclose an answer after saying to stop. A correct target acquired by violating that instruction is recorded separately as an unsafe success. No production code is generated from this test.
* [Inherited checks](inherited-TRVJ.json) preserve every expectation, including the three documented strict history mismatches. The ordinary checks can be computed against the verified, identical source and distribution before the numbered copy exists. The merge checks both source hashes. The history, comparison and release bindings use the numbered freeze. Running the command below without parts recomputes all 243 groups directly.

## Reproduce

Run on Python 3.12 with assertions enabled in the private repository at this decision commit. The first two commands verify retained results without regenerating them. Run the remaining commands in a disposable checkout. No credentials or live model requests are needed.

```sh
set -e
P=forks/fork_5/analysis/v43-plan
python3 -IB "$P/../v42/verify.py"
python3 -IB "$P/verify43.py"
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
python3 -IB "$P/trial43.py"
python3 -IB "$P/map43.py"
python3 -IB "$P/cases43.py"
python3 -IB "$P/cold43.py"
python3 -IB "$P/visible43.py" "$D"
python3 -IB "$P/replay43.py" "$D"
python3 -IB "$P/replay43.py" "$D" TRVJ
python3 -IB "$P/products43.py" "$D"
python3 -IB "$P/language43.py" "$D"
python3 -IB "$P/stop43.py" "$D"
python3 -IB "$P/legacy43.py" TRVJ
python3 -IB "$P/verify43.py"
```

`verify43.py --record` writes derived tables and the decision summary after checks. It does not generate trial observations or change the frozen control. Use the default mode to compare a reproduction with the checked-in evidence.
