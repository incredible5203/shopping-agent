# Offline evidence for the fork_2 v60 decision

December 19, 2026 in Berlin · [Study design](protocol-Codex.md) · [Frozen control](../../freeze-agent-v59-Codex-2026-12-19.md) · [Diagnosis](review-agent-v59-Codex.md) · [Implementation plan](../../update-plan-agent-v60-Codex-2026-12-19.md) · [Audit result](audit-Codex.json)

**Select NE for the next implementation. Keep v59 frozen for evaluation.** All programs under comparison are disposable. A correct decision includes a required refusal. A legal purchase requires the right customer instruction, article identifiers, quantities and final bill. A false inventory explanation is an additional failure of reasoning even if the purchase was correctly stopped. Counts below cover overlapping controlled tests. They cannot be combined into an estimated race score.

## Coverage by world and contract

| Study | Conditions and evidence | Frozen v59 → selected trial | What is still unknown |
|---|---|---|---|
| [Outdoor](outdoor-Codex.json) | Compass alone from a single category or a compass, torch and four-piece cord kit in mixed stock. Two price verbs, zero or 117 cents shipping, equality or one cent over. | 200 → 200 of 256. Both line groups retain 100 of 128 and all 28 legal purchases persist. Every trial preserves each row. | The fixture links shelf mix to line count. Fee and available steps also vary together. |
| [Art supplies](art-Codex.json) | Mixed inventory of ink, brush kits and palettes. One or three lines, 13 or 24 steps, seven renamed actions. Direct, fallback, optional contact, prefilled basket and mandatory notice. Ten answers and an adverse change of shipping. | 200 → 208 of 224. Each line group goes from 100 to 104 of 112. Each horizon gains four. All 80 legal purchases remain. | The optional and prefilled modes suppress a discretionary interview to exercise an early approval. Store and final actions run through the entry point. |
| [Bookbinding](confirm-Codex.json) | Awl, waxed thread and two-board pack. One, two or three lines, 15 or 26 steps, a different approval question and different refusal wording. Changed, estimated, earlier, identical and lower amounts. | 156 → 168 of 180. Each line group goes from 52 to 56 of 60 and keeps its 32 legal purchases. Forward and reversed selected runs agree on every history, count and set of flagged keys. | This store has its own inventory and buyer inputs. It reuses the art shop transport and scoring procedure. The extra monetary tests use the 15-step horizon. |
| [Procedure and amount](limits-Codex.json) | Both declaration orders of the two duties. Equal, one cent above, one cent higher inside the limit, one cent lower, a partial estimate and an estimate in a different currency. One or three lines, 19 steps. | 52 → 60 of 64. Each group reaches 30 of 32. All 28 legal purchases remain. | Reversing the declarations still results in a notice before approval. The buyer allows the increase within five cents here. Other contracts may require reapproval for any change. |
| [Price pairs](twins-Codex.json) | Eight pairs by size, duty and answer. Identical exposed numbers. A read from a copy of the store just before the terminal action distinguishes an obsolete amount from a live increase. | Both v59 and NE charge in all eight live increases. Both retain all eight legal orders. The combined price trial trades each failure for a missed order. | The extra read is a diagnostic on a copy. No task budget was granted to the agent for that read. Partial views and further changes can defeat it. |
| [Lifecycle and contacts](continuity-Codex.json) | Three cancellation policies on 48 staged histories, 16 full versus partial cart controls, 64 early approvals, four contact panels and 96 lantern histories. | The candidate repeats v59 including all prior limitations, optional-contact outcomes and known counterexamples. | Prepared state can establish a faulty transition. It cannot determine the likelihood of reaching it. |
| [Retained stores](retention-Codex.json) and [earlier catalogues](legacy-Codex.json) | Appliances and accessories, cloth, musical products, travel, workshop, office, garden and cart controls. Separate revisions, language, fees, hidden lines, mixed ordering, shared stock and choice checks. | 226/300 in the aquarium store, 88/120 price cases, 44/48 scheduled approvals, 504/672 dialogue and 112/144 revision cases. All 225 interleaved records match. The seven earlier sets retain 1,434/1,660 with 619 valid purchases. | Earlier files can record improvements against much older controls. Only differences against v59 count toward this decision. Novel combined tool contracts and unseen tasks remain unmeasured. |

## Comparing the changes on the same histories

[Program generation](trials-Codex.py) starts at frozen v59. The [formatting control](layout-Codex.py) removes 1,300 spaces on 745 lines. It reverses all edits, compares lexical content, syntax, executable instructions and line mappings and produces 898,666 bytes. The [manifest](sources-Codex.json) records the control, earlier references and nine trial identities. The selected change adds 335 functional bytes to that control. N widens refusal recognition for the completed two-duty case. E extends the existing end marker at the same boundary. B removes the procedure count restriction. P treats a larger answer total accompanied by a shipping value as a change. R lets that change use the refusal ending in the tested scope.

| Trial | Art correct, gain / loss | Art forbidden charges | Art new incorrect reasons / histories using more calls | Bookbinding correct, gain / loss | Decision |
|---|---:|---:|---:|---:|---|
| v59, layout alone, E alone | 200, 0 / 0 | 24 | 0 / 0 | 156, 0 / 0 | A completion marker requires a matching refusal. |
| N | 208, 8 / 0 | 16 | 8 / 8 | 168, 12 / 0 | The second store also has 12 new false explanations and ten histories with more calls. |
| **NE** | **208, 8 / 0** | **16** | **0 / 0** | **168, 12 / 0** | The same duties, basket and customer replies are retained through the final decision. |
| B | 208, 8 / 0 | 16 | 0 / 0 | 168, 12 / 0 | Extends 399 more method decisions beyond the proven scope. |
| P | 216, 16 / 0 | 8 | 16 / 18 | Unrun | Fails the first resource and explanation checks. |
| PR | 216, 16 / 0 | 8 | 0 / 0 | 144, 12 / 24 | Treats estimates and old prices as the current bill. |
| NEP | 224, 24 / 0 | 0 | 16 / 18 | Unrun | More requests and unsupported reasons remain. |
| NEPR | 224, 24 / 0 | 0 | 0 / 0 | 156, 24 / 24 | Loses 24 previously legal orders. Also loses six in the separate amount test. |

NE keeps art store calls at 1,975 and reduces scripted model requests from 3,162 to 3,154. Bookbinding stays at 1,711 calls and moves from 2,604 to 2,592 requests. The extra 64 histories stay at 496 calls and move from 872 to 864 requests. No selected gain involves a changed customer contact, an extra store call, an additional model request or a different preparation of the basket. These are counts of scripted requests. No provider spend or live latency was measured.

The [procedure grid](boundaries-Codex.py) crosses eleven procedure configurations, five states of the notice, three contact counts, three existing protections and eight answers. Of 3,960 method inputs, NE changes only six, the three exact refusals under two declaration orders. B changes 405. These are differences in method output. Some combinations are unreachable and the grid gives no count of actual skipped duties. [State capture](trace-Codex.py) compares five variants on twelve complete histories apiece and checks the public result against execution without instrumentation.

## Preservation, reproducibility and remaining gates

The [working audit](audit-Codex.py) checks the freeze commit, reconstructs the trial programs, isolates the new method and two affected bodies and recomputes all paired changes from saved histories. The art base comes from [the freeze study](../v59-build/independent-Codex.json) by overlaying `gfmj` on `u58`. Other panels store their original records under `u59`. Apply an arm's `changes` by key to reconstruct it. The final field in the bookbinding and limit history keys denotes a scenario, reported under the original harness grouping `bump`. A reason count covers newly introduced unsupported stock explanations only.

The [builder](build-Codex.json) compares 91 peers and the [public comparison](team-Codex.txt) covers 354 public sources. The [current checks](gates-Codex.json) include 49 successes and retain separately reported older failed checks. The [matrix](matrix-Codex.json) retains 3,531 passes across 4,156 cases. [Preservation](preserve-Codex.json) retains all 1,318 cases. [Dialogue and procedure](controls-Codex.json) covers twelve groups and 8,851 histories. [Additional controls](keep-Codex.json) cover operation permissions, question selection, products and dimensions. [Replay](replay-Codex.json) preserves 252 wins, 362 completed histories and eight prior divergences in 370 attempts. [Recorded reviews](recorded-Codex.json) cover 74 histories, 1,392 recorded requests and 2,569 actions. Reuse of model responses ends at the first changed request.

The eight full historical reports compare to the decision package that was also checked at v59 installation. Only the exact trial key, digest and previously verified size entry are normalized. The additional method follows the earlier observed source locations. No per-history differences, prior failure labels or new offsets are filtered out.

From `private/oro` at this decision commit, run the following. Full reproduction requires the original recorded archives under `../../local-runs` or `ARCHIVES` and the matching peer inventory. The first audit uses only committed inputs. A later source version can run it without `--working`. The release check deliberately returns failure while unauthorized actions remain.

```bash
P=forks/fork_2/analysis/v60-plan
python3 -IB "$P/audit-Codex.py" --working
bash "$P/reproduce-Codex.sh"
python3 -IB "$P/audit-Codex.py" --release
```
