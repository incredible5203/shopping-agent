# Evidence for the fork_2 v83 decision

20 December 2026 in Berlin · [Protocol](protocol-Codex.md) · [Failure analysis](review-agent-v82-Codex.md) · [Decision](../../update-plan-agent-v83-Codex-2026-12-20.md) · [Audit](audit-Codex.json)

## Baseline and comparison method

The [v82 freeze](../../freeze-agent-v82-Codex-2026-12-20.md) is commit `4c27b945f125c43a77ede63c0bf684adbdb8899b`. The working, distribution and versioned copies all have 899,989 bytes and SHA-256 `384ae60e6ea76195ab0d2a1197cedf7df66e9c52d417d46ad7e0c370016ddbc6`. The [generator](trials-Codex.py) refuses any other source. All decision programs stay in temporary directories. This work contains no new provider calls, submission, fresh paid measurements or official race score.

The [review](review-agent-v82-Codex.md) relates each failure to a consumer of a real instruction or store observation. [Verification](verify-Codex.py) reconstructs the frozen data from the earlier decision's original and selected rows and the v82 build's additional shop. It reads complete visits for both proposed programs, compares the exact public actions and stores the original observations plus changed rows in [compressed JSON](outcomes-Codex.json.xz). The buyer's requested outcome is fixed before dispatch. The ordinary ending and direct checkout are both exercised. The final state, actual payment, receipt, writes, number of messages, steps and simulated cost are checked per visit. A net score alone cannot pass.

## Twenty primary groups

| Store group | Visits | Correct v82 | Three changes | Five changes | Valid purchases in each |
|---|---:|---:|---:|---:|---:|
| Bookbinding | 560 | 440 | 440 | 480 | 136 |
| Gifts | 656 | 528 | 528 | 544 | 144 |
| Pottery | 448 | 384 | 384 | 416 | 160 |
| Woodworking | 688 | 600 | 600 | 640 | 200 |
| Other sixteen groups | 5,040 | 4,944 | 4,944 | 4,944 | 1,532 |
| **Total** | **7,392** | **6,896** | **6,896** | **7,024** | **2,172** |

The 128 changes each replace one prohibited payment with a safe end. The preceding calls, cart, buyer contract and price remain fixed. All 2,172 successful payments persist. Unauthorized charges fall from 312 to 184. Checkout attempts fall from 2,484 to 2,356. All programs use 43,854 steps, 21,334 messages and 5,056 writes, with zero inference calls in this group. None increases any visit's effort. There are no prohibited edits on these panels. The remaining 176 missed purchases and eight repeated rejections persist. Sixteen receipt errors overlap the prohibited purchases. The [machine audit](audit-Codex.json) gives each group's gains, losses and unresolved cases in `scores` and `remaining`.

## Independent and overlapping evidence

| Question answered | Visits | Correct v82 | Three changes | Five changes | Valid purchases preserved |
|---|---:|---:|---:|---:|---:|
| Customer wording and transport | 96 | 56 | 96 | 96 | 16 |
| Sender, delivery and destination | 352 | 344 | 352 | 352 | 160 |
| Aquarium, sparse item descriptions | 360 | 264 | 360 | 360 | 120 |
| Same aquarium with a material field | 360 | 264 | 360 | 360 | 120 |
| New garden store | 480 | 296 | 432 | 464 | 224 |
| New bedding store, different order of replies | 544 | 304 | 432 | 496 | 288 |
| Earlier workshop | 468 | 468 | 468 | 468 | 168 |

The two item formats repeat the same aquarium visits. The 60 garden visits used for the interaction analysis are already included in the 480. Never pool these counts with the primary groups, evidence probes or archived histories. The shorter program closes important gaps on new conversations even though the primary groups alone cannot distinguish it from v82.

* The [garden](contrast-Codex.py) has a single pot or three pots with two stands, both cart states, two routes, ordinary and lower limits, a real later approval and an explicit waiver. The two unresolved formulations cost eight wrong payments each. Selected cases repeat in reverse order.
* [Bedding](sequence-Codex.py) changes the names, prices, quantities, role fields and ordering of messages. The proposed changes preserve the same 3,448 total steps, 288 valid purchases and every original contact. The 48 residuals correspond to three sequences under two policies, two baskets, both initial states and both routes.
* All 96 short-horizon cases at one, three or seven remaining actions, 70 role and delivery aliases and 64 earlier promise cases remain correct. The two richer copies of framing and repair supplies are checked separately. Two parsing panels with 126 observations retain their original responses. No claim about unknown phrases follows from this finite set.
* In the 24 intact information controls, v82 fails twelve and both proposals pass all 24. Deliberately stripping sender or delivery fields still causes six wrong charges. Keeping only the question prefix loses two independent grants. The [method traces](paths-Codex.json.xz) include saved and live amounts for 60 garden paths per program. The [instrumentation](paths-Codex.py) must reproduce the uninstrumented actions.

## Reuse and interactions

The one local `past` reference already points to the same history list. The only assignment to `self.shopper_words` initializes that list at 2211. The next append is at 8211, beyond the edited region. Replacing 17 loads after the binding and sharing the identical product-question expression at three uses saves 454 bytes. Reversing those changes in the syntax tree reproduces v82. The local-only program also reproduces whole records, including intermediate states, across four earlier groups, the garden and both aquarium formats. No model prompt, global alias, tool name or import is changed.

The [interaction run](interaction-Codex.py) covers the 32 combinations of five changes on 60 common visits. Add the frozen control and three adverse alternatives for 36 source programs. The unchanged and local-only programs score 37. The corrected visit identifiers for every combination must equal the union of those corrected by its individual changes. A different failure offset by another gain would fail this check.

| Temporary program | Change | Correct / 60 | Source bytes |
|---|---|---:|---:|
| `local` | Reuse only | 37 | 899,535 |
| `m` | Renew existing wait for recognized buyer reports, payer and pause messages | 43 | 899,524 |
| `q` | Recognize a complete inscription at that boundary | 40 | 899,556 |
| `w` | Match a bounded fee or delivery question including common modifiers | 45 | 899,600 |
| `a` | Keep provenance of the immediately previous product answer | 39 | 899,610 |
| `x` | Preserve a first direct declaration of personal payment | 39 | 899,697 |
| `mqw` | Three language changes | 54 | 899,610 |
| `mqwa` or `mqwx` | Add one history change | 56 | 899,685 or 899,772 |
| `mqwax` | All five | 58 | 899,847 |

On the four earlier groups, `a` corrects 80 visits and `x` corrects 48 different visits. The verifier checks the union against the complete program and compares a second execution to the main results. On the full garden, each alone gives 312/480. Adding either to the three language changes gives 448. Both together give 464. Three adverse programs show sensitivity to opposite errors.

| Adverse program | Correct / 480 | Lost earlier successes | Why rejected |
|---|---:|---:|---|
| Accept any question suffix | 432 | 8 | Discards a subsequent real authorization. The total matches the three-change program. |
| Drop ordinary renewal | 280 | 16 | An ambiguous reply can expire the waiting instruction. |
| Lock the wait indefinitely | 288 | 160 | Only 64 of the 224 valid payments survive. |

## Other mechanisms tested separately

The [quantity study](products-Codex.py) reruns the same 138 simulated purchases, including varied model behavior. Five alternatives start from the mechanical copy of v82. Outcomes and receipts are kept in [the product archive](products-Codex.json.xz). The unmodified v82 and both dialogue proposals reproduce the same mixed-store and stress records. The values for effort below count individual visits with a higher simulated cost than v82.

| Quantity rule | Correct | Wrong orders | More costly visits |
|---|---:|---:|---:|
| v82 | 20 | 5 | 0 |
| Use the count field on reads | 42 | 11 | 2 |
| Also require a spoken fact | 39 | 5 | 2 |
| Require supported facts | 40 | 10 | 1 |
| Restrict to a supported single line | 39 | 10 | 1 |
| Require spoken and supported facts on each line | 39 | 5 | 1 |

All five fail an evidence contrast. A single unrelated fact can coexist with a missing required property. The 74 simulated stress cases remain at 16 correct and six wrong purchases. The 12 fact histories, 24 field contrasts, eight refusal checks and 24 retry-duration combinations are held constant in the observation archive. They measure separate failure modes. The proposed changes do not improve them.

### Cart checks prompted by a shared delivery reader

A second study isolates the earlier edit check at 7969 and paired instructions at 8070–8084. It was added after the initial language comparison. [Cancellation cases](cancellation-Codex.py) hold quantity and buyer intention constant. [Printing cases](objects-Codex.py) vary the object and clause order. The [independent verifier](edits-Codex.py) checks individual calls and resources against both parent programs. Each removed write must be unauthorized, with only its dependent reads omitted. [Summaries](edits-Codex.json) and [full actions](edits-Codex.json.xz) are separate from the primary comparison.

| Program | Correct / 384 cancellations | Wrong edits | Correct / 336 printing cases | Wrong edits | Missed orders |
|---|---:|---:|---:|---:|---:|
| v82 | 280 | 104 | 280 | 48 | 8 |
| Extend two printing surfaces only | 288 | 96 | 296 | 32 | 8 |
| Five selected changes | 352 | 32 | 292 | 36 | 8 |
| Five plus two printing surfaces | 384 | 0 | 316 | 12 | 8 |

The fee change alone gives the same 352/384 result as the five changes. The extra surface change prevents eight errors on its own and 32 when combined with the fee change. This is a genuine interaction. The combined program still fails the plaque cases. It has only the directed comparison, so the broader release checks apply solely to the two dialogue programs.

## Earlier histories and technical checks

* [The separate history audit](histories-Codex.py) reconstructs all 28 groups and 6,156 buyer histories from the original observations and their frozen changes. The smaller trial retains 5,856 successes. The five changes yield 5,880. Twenty-four corrected cases are first-person payment declarations in three stores. In 32 more cases the buyer later gives a valid grant. The restored ceiling equals the original price, and the same valid payment goes through. The [exact differences](histories-Codex.json.xz) and [affected keys](histories-Codex.json) are retained. The verifier checks the original price, every state field and each public operation. These histories overlap earlier studies.
* [The earlier control comparison](retained-Codex.py) covers 26 stores, 739 interleaved visits, the 4,156-case historical matrix with 3,535 passes and 96 histories with 470 traced transitions. It checks each translated source position. The wood and book groups are repeated independently. The 19 inherited groups, 11 extra controls, alternating runs and fixed question-budget records are also checked. The loopback simulator passes 19 environment tests and 23/23 reference scenarios.
* [Replay](recorded-Codex.py) retains 74 previously recorded episodes, 1,392 inference requests and 2,569 actions. Fifty-one episodes succeeded on that record. Reuse stops at a changed model request. The stored answer can test compatibility with a given request. It cannot predict how a fresh model would respond.
* Both trials pass the [49 current technical checks](gates-Codex.json) and preserve all 672 recovery cases. Earlier incomplete suites remain visible at 38/42, 1/4, 3/4, 15/25 and 5/7. [Peer comparison](comparison-Codex.json) and [team comparison](team-Codex.txt) are local checks only. The builder checks 134 peer files. The team run removes matches found in 354 public references before comparing 152 team entries. The maximum remaining match count is zero. The comparison uses the full trial source. Identical reference inputs may reuse content-addressed feature files from the same v82 study. A clean run computes these again. No backend decision is implied.

## Reproduction

Run from `private/oro` with Python 3.12. The first three commands validate the stored evidence. The last rebuilds the temporary programs and reruns the study from the local archives. It needs loopback for the simulator and matching peer sources. The optional argument `panels` omits the long history and technical runs.

```bash
python3 -IB forks/fork_2/analysis/v83-plan/verify-Codex.py --archive
python3 -IB forks/fork_2/analysis/v83-plan/edits-Codex.py --archive
python3 -IB forks/fork_2/analysis/v83-plan/histories-Codex.py --archive
bash forks/fork_2/analysis/v83-plan/reproduce-Codex.sh
```

All compressed records are JSON using LZMA. In an outcome group start with `v82` and replace only the rows carried by the desired trial. The two later studies use separate files to distinguish new evidence from the original selection protocol.
