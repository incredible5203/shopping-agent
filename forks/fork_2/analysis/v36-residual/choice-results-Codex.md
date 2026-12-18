# Product decisions, edit restrictions and question ownership after v36

December 18, 2026 in Berlin · [Protocol](choice-protocol-Codex.md) · [Temporary changes](choice-Codex.py) · [Original comparison](choice-check-Codex.json) · [Separate extension](choice-extended-Codex.json)

**Retain the exact physical property test with its ten additional materials and three additional field names for development. Treat the five-word restriction reader separately. Defer optional assignment, earlier answer reuse and repeated veto handling from this change.** Preserving the original authorization on one correctly assigned answer is different from identifying the intended product, proving that a prior answer remains current or processing an explicit new instruction.

The comparison uses frozen [v36](../../agent_v36.py) at `2b6418f7a`, SHA-256 `7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2`. The source generator checks this against the exact earlier planning bytes. All shops and model answers were local. The tests cannot estimate a paid score.

## Where the causes diverge

1. [Interview.offer_choices](../../agent_v36.py#L7909) establishes a single owner and ranked property, then snapshots the previous permission and monetary condition before a fresh question. [send](../../agent_v36.py#L8605) calls [note_reply](../../agent_v36.py#L8628), where a delivered product preference can erase both. The answer can still identify a unique product. If the [restoration test](../../agent_v36.py#L8015) misses a physical value or property, [Runtime.act](../../agent_v36.py#L2301) may write a stopped cart and [purchase_hold](../../agent_v36.py#L13817) may charge without the term. The same restoration must preserve the evidence turn so a later strict or inclusive replacement works.
2. On the [tray shelf](choice-shop-Codex.py), the fee is 57 cents. An earlier answer about oiled birch can erase a 1,478-cent term before `offer_choices` ever enters the fresh branch. A later reuse at the unchanged message count sets the right product but cannot recover the missing condition. The 1,479-cent charge succeeds. Blindly restoring the original authority at reuse lost four valid orders after an intervening payment grant or explicit withdrawal. Preserve a verified match at its original contact, then process each later instruction in sequence. Do not copy stale approval at reuse. An undisplayed fifth value also fails the first-four check. It requires separate proof of what the buyer actually saw.
3. [choice_due](../../agent_v36.py#L7899) describes mandatory questions. An optional prompt can have no duty. [finish_ask](../../agent_v36.py#L8219) calls `hear` and [take_heard](../../agent_v36.py#L8759). An empty interpretation on a direct color reply leaves neither a filed need nor a selected product. An installed need can influence recovery without blocking the next write. [choice_conflict](../../agent_v36.py#L8031) is only consulted on the existing choice route. Preserving a veto alone therefore cannot guarantee the right line.
4. An explicit compound instruction and a later independent refusal reach [different branches](../../agent_v36.py#L8725). A fifth product word can miss the first full match. A later two-word preference, cancellation or paired ban can instead release an existing stop before the second cart attempt. [refusal_stands](../../agent_v36.py#L10968) can still block payment on cancellation even after that edit has happened.

## Original alternatives and the lamp test

The first comparison used every subset of `m`, `f` and `w`. `m` adds spruce, maple, ash, cedar, birch, teak and beech. `f` accepts explicit material, color or colour along with finish. Both remain inside the existing treatment, optional qualifier, material and optional surface pattern. Require one owner, one matching displayed value, a fresh reply and the current exact-answer test. `w` extends the existing compound preference from four to five words without changing its delivery, context, cart or payment conditions.

| Original trial | Bytes | Clock / 316 | Vase / 72 | Tray / 290 | Teapot / 21 |
|---|---:|---:|---:|---:|---:|
| Frozen v36 | 899,916 | 272 | 68 | 170 | 16 |
| Materials alone | 899,956 | 300 | 72 | 188 | 16 |
| Fields alone | 899,948 | 280 | 68 | 188 | 16 |
| Width alone | 899,916 | 272 | 68 | 170 | 17 |
| Materials and fields | 899,988 | 308 | 72 | 260 | 16 |
| All three | 899,988 | 308 | 72 | 260 | 17 |
| Accept any exact label, diagnostic | 899,558 | 308 | 72 | 284 | 17 |

The original trial hash is `2c642bccf45fbbc00ad12e95b4e9fbb0a536fa7114b0730b0de4f75b1eb20cdc`. The tray improved by 90 paths. Only 18 improved with either individual property change. Fifty-four paths needed both. Unrestricted matching changed 80 ungraded outcomes on payment-like labels across four shops. It is rejected.

The subsequent [lamp replay](choice-lamp-Codex.json) did not change the original candidate. Every bounded variant remained at 210/238. Twenty-eight prohibited payments remained on antiqued brass and sandblasted granite, including four improper cart writes. The broad variant reached 238 but failed the ambiguous controls above. Preserve this negative result when judging generalization.

## Additional material comparison

Only after measuring the lamp did the separate `x` variant add brass, granite and mahogany. The lamp and tray are development examples for this extension. The [additional cases](choice-extended-Codex.py) cross explicit properties and two owners with reversed choice ordering, live and failed approvals, strict and inclusive equality, cancellation, command-like suffixes and a further material outside the vocabulary.

| Graded group | Frozen v36 | Original mfw | x alone | Combined mfwx | Valid receipts preserved |
|---|---:|---:|---:|---:|---:|
| Bookends | 364/364 | 364 | 364 | 364 | 168 |
| Clock and mirror | 272/316 | 308 | 272 | 308 | 150 |
| Vase | 68/72 | 72 | 68 | 72 | 48 |
| Tray | 170/290 | 260 | 176 | 284 | 164 |
| Lamp | 210/238 | 210 | 238 | 238 | 126 |
| Additional two-owner cases | 180/330 | 180 | 210 | 300 | 150 |

The additional cases recovered 120 outcomes. In 90 of them neither x alone nor the original mfw sufficed. No previously clean public observation, contact or ungraded decision changed in any of these six groups. All 116 ambiguous observations remain ungraded. The vase added four scripted model requests on newly repaired paths, with simulated cost rising from $0.2868 to $0.2880. No row used more store steps. The earlier 1,434 graded choice paths and 104 two-owner records reproduced their prior digests and receipts. The six older entry groups were checked on the original mfw separately. The groups overlap and should not be pooled as independent evidence.

The remaining clock cases include four charges after earlier contact and four on an undisplayed option. The tray still had six charges after reuse or a subsequent refusal. All 30 new two-owner failures involved the unsupported description “waxed rosewood”, including six stopped edits. This is still a closed vocabulary. Future work should investigate a reliable question-to-property binding independent of material enumeration while keeping ambiguous approvals separate.

The combined change adds 95 bytes. Applying it directly would reach 900,011 and exceed the limit. The [layout operation](amount-Codex.py) with minimum three preserves tokens, AST and executable blocks and saves 4,320 bytes. The isolated compact trial is 895,691 bytes with SHA-256 `82045563c44eb3f8f19ccea632b13b94cc98b11bea3810cb5ea13b04bff23bcb`. For a joint trial use `apply(text, "mfwx")` on the verified compact control. Remove x to revert the later vocabulary. Remove m or f to isolate the original property changes. Drop w independently to revert the compound reader.

## Limit the follow-up to the evidence

[Five-word public replies](choice-width-Codex.json) improved from 32 to 38 of 40 with `w` alone and with mfw. Replayed actions fell from 394 to 391, while scripted model calls rose from 456 to 474 on the six repaired paths. All 40 contacts stayed unchanged. Earlier teapot checks added three model requests on one repaired path. Do not infer general compound handling. Both six-word restriction paths still charged and one wrote the cart. A later reply is a separate problem.

[Optional and later reply interventions](choice-entry-Codex.json) use temporary method wrappers on mfw. These are diagnostic results, excluded from the trial source. On optional paths an additional check rejects a positive write to a mismatched line even when a later repair produces the correct receipt.

| Optional intervention | Correct final outcome / 16 | Also avoided wrong positive writes / 16 | Actions | Model requests |
|---|---:|---:|---:|---:|
| Current reader | 6 | 6 | 118 | 223 |
| Payment scope only | 8 | 8 | 153 | 265 |
| Product fact only | 9 | 6 | 190 | 247 |
| Both | 16 | 8 | 204 | 269 |
| Both and a predispatch check | 16 | 16 | 188 | 264 |

The response “I prefer night blue. I will pay myself.” previously charged the plum alternative. Retaining payment scope alone prevented the charge but left plum in the cart. The paired intervention wrote plum, added night blue and removed plum. The extra dispatch check avoided that intermediate positive write, yet still sent a zero-quantity operation and needed 14 actions and 17 model requests versus seven and 13 originally. Require a specific, uniquely resolved owner and verified operation semantics before using this technique on general tools. Measure retries and any protected order that loses its final action. Never turn this single-item diagnostic into a blanket cart rule.

The separate 30 later-reply probes reached 18 clean before intervention. Keeping every stop also scored 18 but lost 12 previously clean paths including full payment and edit-only renewals. Confining the intervention to the next successfully delivered order question after the recorded stop reached 30/30 and reduced 114 actions to 102. These examples only cover one narrow dialogue shape. A real implementation must exclude stale cancellation, explicit renewal, pending edits, event history and ambiguous second replies. It remains separate from the proposed changes.

## Reproduction

Run in Bash from `private/oro`, CPython 3.12 with assertions enabled. The original, lamp, extended and width runners also accept a path to an additional temporary source. In that case inspect the external arm rather than comparing to the stored output.

```bash
set -eo pipefail
D=forks/fork_2/analysis/v36-residual
for study in check lamp extended width entry; do
    python3 -IB "$D/choice-$study-Codex.py" | cmp - "$D/choice-$study-Codex.json"
done
```
