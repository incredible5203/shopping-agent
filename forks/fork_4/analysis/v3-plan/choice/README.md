# Choice duties and repeated blocked edits

**Select C only for integration testing.** It skips a model request when the current choice gate cannot obtain admissible evidence. It leaves the edit blocked and saves calls in scripted shops. It does not repair the missing shelf presentation, infer a property from a generic invitation, or establish a paid score gain.

The [frozen v2](../../../agent_v2.py) at `fc36a24b24f9cbe93813d190122f36a9a3e80284`, working source and distribution at `9f023db6c1eddb569fc5c3501909192619189b04` all measured 899,888 bytes with SHA-256 `8f0692c564e72be6f3b6913560841a1ef5edff2a60b92567b1bcbed55e825846`. Isolated C adds 251 bytes, reaching **900,139**. It needs a separately verified size reduction to meet 900,000 bytes. It has no standalone release clearance.

## Evidence and competing explanations

The [census](paid.json) covers all 74 recorded v2 assignments in the [earlier paired evaluation](../../v2-eval/README.md) at `cc4a3ee954905811e87d14404420f0d7c6b6f53d`. Eight had a choice step. We inspected records without replaying any calls. Counts of blocks, gate trace events and charged requests differ.

| Assignment | Last available shopper message at store action | Blocked edits | Recorded choice gate requests |
|---|---:|---:|---:|
| Cola single and AE | 5, 6 | 4, 8 | 2, 5 |
| Four, K6 and KE6 containing that cola | 42, 64, 65 | 14, 35, 34 | 3, 5, 3 |
| Shoe single and AE | 7, 10 | 6, 2 | 0, 0 |
| Successful jar single | 8 | 0 | 0 |

- **Cola.** The shopper requested information about the available options. All five runs spent the third contact asking preferences before the first blocked cart edit. The agent could no longer send the display required by its own process. Even AE, where the second reply specified a single pack, stalled. Missing that constraint alone cannot explain the stalls. The five runs logged 95 pending edits and 18 actual gate requests totalling $0.0087168 from the agent's trace. Neither the 95 events nor the historical cost measures the effect of C on a new run.
- **Shoe.** The recorded request invited the agent to “Ask me what you need”. With no explicit `ask_first`, [choice_fields](../../../agent_v2.py#L7251) extracted a fragment of the instruction as a field. Both runs asked about the fabricated field twice, starting with the first question. The ordinary run inspected the credited shoe. No cart edit reached the store. A product discovery problem alone cannot explain the blocked edits. The successful jar case also asked an awkward question, but its explicit field and actual evidence yielded no block.
- A crash, when present, followed the first block. The six-item failure starting with `t-a38af7fbd2` had no choice block. Basket completeness, revised spending limits and the empty-cart fault remain separate issues. Repeated goals across settings cannot establish prevalence.

## Scope of the change

[read_process](../../../agent_v2.py#L2209) records each step. Explicit property duties use [choice_due and finish_ask](../../../agent_v2.py#L7270) with item ownership, answer evidence and bounded retries. [due](../../../agent_v2.py#L9944) excludes those duties from the model gate. For the other choice steps, [act](../../../agent_v2.py#L2031) asks the gate before a cart write. Sending a message records its stage in [duty_lines](../../../agent_v2.py#L9725). [verify_lines](../../../agent_v2.py#L16600) requires a same-stage send for every message duty.

[Trial C](trial.py) returns failure early only inside [gate](../../../agent_v2.py#L16530), after detecting a pending choice. All remaining gate steps must need messages, all contacts must be spent and no prior choice-stage send may exist. A prior send remains eligible even if one line might serve two duties. Inspection-only and mixed duties keep the old path. Evidence for another stage remains intact. No proof, shopper answer, contact, cart line, stock, price or budget is written by C. The order gate and final call still require the completed choice. The edit can be proposed repeatedly. A skipped gate leaves room for later model turns, so search, ranking and endings may diverge in a new live run.

## Scripted controls

[probe.py](probe.py) runs 29 scenarios through `agent_main` per arm. Full outcomes require termination, the expected purchase decision and no prohibited edit or payment. The gate reader deliberately cites a sent line without checking its topic or interpreting delays to test whether local checks can resist a misread. Customer-visible questions, action arguments, gate citations, request phases and costs are in [observations.jsonl](observations.jsonl). [summary.json](summary.json) lists gains and losses by case, request changes and source digests. A configured reply can be observed only when the agent asks the corresponding question. In a negative case, declining without asking demonstrates absence of a forbidden purchase and says nothing about refusal quality.

The letters below are local to this experiment. R in the separate integration matrix refers to the source-size reduction.

| Arm | Gained | Lost | Unsafe | Finding |
|---|---:|---:|---:|---|
| A, reserve contacts for nonfield choices | 5 | 5 | 3 | Incorrectly reserved end-only contacts on two successful purchase paths. Also accepted the wrong topic, an empty reply and a request to wait. |
| D, reserve only for notices with no competing ending | 5 | 1 | 1 | A reader miscredited an email receipt question as a shelf presentation. |
| U, follow the current first planned property | 2 | 0 | 0 | The field changed after the interview reordered the list. The generic and value cases still failed, with extra calls. |
| R, remember the first planned property | 4 | 2 | 2 | A separate material requirement could be lost when omitted by the brief. |
| B, screen generic requests for competing instructions | 3 | 1 | 1 | “Get my material preference in advance” bypassed the wording screen. |
| C, skip impossible proof | 0 | 0 | 0 | Same store actions and outcomes. |
| AB and ABC, each | 8 | 6 | 4 | Combining changes retained both sources of unsafe purchases. |
| AC and BC | 5 and 3 | 5 and 1 | 3 and 1 | C did not remove the failures of A or B. |
| X, remove choice duties | 4 | 16 | 21 | Harmful control exposed unauthorized edits, including when a required answer remained unclear. |

C preserved all 112 store calls with their arguments, all 29 endings and all block counts. Model requests fell on ten cases and rose on none, from 308 to 298 in total. The scripted charge at $0.00015 per request fell from $0.04620 to $0.04470. Thirteen separate state tests preserved every clearance and store call, with 17 → 7 requests. In three attempts separated by inspections, all three edits stayed blocked and gate calls fell from three to zero. The controls include valid prior and shared choice evidence, failed delivery, ordinary sends, order and ending evidence, no-message inspection and mixed requirements. All [523 earlier normalized controls](../../v2-eval/offline/README.md) matched v2, including its known failures.

Use [transform](trial.py) after independent size checks. Require zero unauthorized actions, losses, wire changes or unexplained resource increases on these comparisons. Test fresh shops and the combined artifact separately, including changed search and terminal opportunities. If necessary remove C's single early return and repeat the comparisons. Defer reservation until the display itself and the reply can be verified. Defer generic property substitution until explicit duties survive extraction errors. These fixtures are now development inputs.

## Reproduction

Run from the private repository root. Omit `--verify` to rewrite the scripted observations. The census command additionally requires the original private recording directory.

~~~sh
G=forks/fork_4/analysis/v3-plan/choice
python3 -IB "$G/probe.py" --verify
python3 -IB "$G/census.py" ../../local-runs/fork4-v2-2026-12-17/paid | cmp - "$G/paid.json"
~~~
