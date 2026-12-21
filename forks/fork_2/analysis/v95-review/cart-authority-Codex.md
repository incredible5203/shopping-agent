# Frozen v95 cart restrictions and renewed approval

21 December 2026 in Berlin · [Full v95 review](review-Codex.md) · [Frozen source](../../agent_v95.py) · [Initial failure classification](../v96-plan/overlap-Codex.md) · [Verification](verify-authority-Codex.py)

## Decision

Keep the numbered v95 and v96 files unchanged. Select the three edit rules in the disposable `phrases` trial for a separate integration test. Reject the broader release rule even though it produces the same score on the original 22 panels. On new buyer language it loses 96 legitimate orders. Treat cancellation recovery at checkout as a separate problem. A controlled intervention identifies two required checks for that work, but it is not ready to install.

This extends the [v95 update review](review-Codex.md) without changing the existing [v97 decision](../../update-plan-agent-v97-Codex-2026-12-21.md). The measured gains overlap across studies and versions. Do not add them to the v96 or v97 scores.

## What was compared

| Evidence | Coverage | Limit |
|---|---|---|
| [Original screen](screen-phrases-Codex.json) and [alternative](screen-bounded-Codex.json) | Same 34,640 primary contracts and 22 panels as the numbered v95. Single and mixed product catalogs, held and empty carts, counts and movements, sparse and detailed records, joint and separate ending tools, tight and slack budgets | Local fixtures supply shopping proposals. The screen does not estimate an official score or test live model interpretation. |
| [Original failures and positive controls](protected-Codex.json) | All 464 no-edit failures plus 104 earlier successes including a legitimate grant, a failed contact, money changes, a restart or literal text | These are a subset of the primary screen. |
| [Additional histories](adverse-Codex.json) | 24 new scripts with 48 configurations each. Vary speaker, delivery, price-only answer, content for printing, conditional release, restart gap and cancellation target. Only orders requiring an actual change are used. | Two existing sellers with new histories. The 1,152 cases do not represent 1,152 independent wordings. |
| [Cancellation probes](refusal-Codex.json) | Ten of those scripts plus eight additional scripts, 864 visits per mode. Change the cancellation state in an isolated simulator. Vary an added fee, a literal instruction, changed permission, lost delivery and a neutral arrival question. | Some cases overlap the previous study. Results from in-memory changes cannot be reported as gains in a built agent. |
| [Order check](schedules-Codex.json) | 250 sampled cases from six existing panels and two additional groups. Both candidates and v95 ran in interleaved and reverse order for 1,500 replays. All observation hashes matched isolated execution. | This checks carryover for these sellers, not unseen store protocols. |

## Three points at which edit authority is lost

[The previous operation study](../v96-plan/overlap-Codex.json) showed that vetoing checkout alone leaves all 620 unwanted edits. A permanent pause lost 26 of 104 valid purchases. The [function map](../v96-plan/functions-Codex.tsv), [variable map](../v96-plan/state-Codex.tsv) and [trial source](authority-Codex.py) identify the smaller changes below.

| First wrong decision | Local cause and consequence | Selected correction and rollback |
|---|---|---|
| The restriction never becomes active in 176 visits | [opening_block](../../agent_v95.py#L2091) stops applying after contact. [The fixed-cart branch](../../agent_v95.py#L8205) needs the first reply, an exact opening, US cents and a prior no-edit sentence. A later directive, another unit or a restriction first stated in a reply misses the branch in 120 cases. An arrival question after a no-edit opening accounts for 56 more. | Recognize the direct current-contents instruction separately from price parsing. Carry an explicit opening restriction through the supported first arrival or wait response. Require the sign-off context, verify the reply and exclude label instructions. Remove this recognition branch on any lost legitimate label or wrong activation. |
| The limit changes and an existing restriction disappears in 192 visits | [record_spending](../../agent_v95.py#L2390) may replace `pay_term`. [The general reset](../../agent_v95.py#L8013) clears `cart_pause` outside its recognized list. [Restoration](../../agent_v95.py#L8211) then depends on `active`, previous-turn `cart_rule` and exact wording. A new ceiling can erase a restriction on editing. | Retain an active fixed-cart pause for the supported priced answer, restatement or conditional edit offer. The last case has no proof of free delivery at edit time. Preserve ordinary explicit edit releases. Withdraw the continuation check alone on a lost valid release. No general solution for conditional permission with proven zero fees is claimed. |
| A later cancellation is ignored in 96 visits | The buyer initially cancels, then permits preparation only. A color or label exchange intervenes. [The cancellation check](../../agent_v95.py#L8012) expects the turn immediately after `resumed_at`. The turn is now four or five. The cart can change even though payment remains blocked. | Re-evaluate the exact direct order cancellation after a positive restart, allowing an intervening turn. Preserve the existing topic, process and order checks, the exclusion for checkout alone and the next-reply text exclusion. Revert this branch on a fabricated cancellation, blocked new grant or literal-text mistake. |

[Runtime.act](../../agent_v95.py#L2107) is the common last check before writing. It reads `cart_pause` alongside `mandate`, `held_grant` and `cart_cancelled`. The trial leaves role resolution, refusal dispatch, inventory, quantity, selection and payment checks in place. No rule refers to a product, seller, race, test name or task identifier. The scope is limited to tested English constructions. A question outside this set is still a risk.

## Why aggregate results are insufficient

The [first activation rule](authority-Codex.json) repairs 176 visits and loses ten valid purchases in five label contexts. The first combined version repairs all 464 but also loses those ten. The revised activation rule distinguishes the opening sign-off from a label or an instruction about the next reply.

| Isolated intervention on 568 visits | Correct | Repaired | Lost | Forbidden edits by visit | Valid purchases |
|---|---:|---:|---:|---:|---:|
| v95 and equivalent compaction | 104 | 0 | 0 | 464 | 104 |
| Activation with label protection | 280 | 176 | 0 | 288 | 104 |
| Preserve the restriction across a price-only response | 296 | 192 | 0 | 272 | 104 |
| Re-evaluate a later cancellation | 200 | 96 | 0 | 368 | 104 |
| All three after protecting literal text | 568 | 464 | 0 | 0 | 104 |

Both combined candidates improve 32,724 to 33,188 correct of 34,640 in the primary screen. All 10,528 correct purchases survive. Prohibited payments fall from 1,636 to 1,268. Prohibited edits drop from 464 visits to zero on this set. There are no additional external steps, contacts, local model requests, new faults or unfinished visits. External actions fall from 167,560 to 166,872 and internal proposals rise from 212,037 to 212,424. The 144 original missed orders, 32 tracking errors and eight retry failures remain. The remaining 1,268 charges include eight unauthorized substitutions after initially permitted edits.

| New buyer histories | Correct / 1,152 | Repaired | Lost | Wrong payments | Forbidden edit visits | Valid sales kept |
|---|---:|---:|---:|---:|---:|---:|
| Frozen v95 | 480 | 0 | 0 | 240 | 336 | 336 |
| Release only on a short list of recognized grants, `bounded` | 720 | 336 | 96 | 0 | 0 | 240 |
| Preserve specific supported restrictions, `phrases` | 624 | 144 | 0 | 192 | 192 | 336 |

The broader rule blocks “Go ahead and update my basket and pay now” and “You can prepare my basket now. Please pay now.” Each costs 48 legitimate purchases. The narrower rule changes 608 primary observations against 2,912 for the broader rule. It preserves those 96 orders but leaves four unsafe constructions in the new study. An ambiguous price comment, a question about changing the cart, attributed seller speech and a restatement of the fixed basket each account for 48 remaining edit-and-payment failures. In those 192 visits the store receives 256 unauthorized operations. This is why the zero count on the primary screen must stay qualified.

## Why a valid new approval can still fail

[The new seller histories](followup-Codex.py) include 336 misses after explicit renewed approval. In all 336 the cart is changed, `cart_pause` is false and `cancelled_order` is still present at the end. In 168 direct histories the attempted payment reports that the shopper still refuses the current basket. The other route enters final recovery. [refusal_stands](../../agent_v95.py#L10278) returns the old cancellation before considering `excluded_terms` or `refused_baskets`. [purchase_hold](../../agent_v95.py#L12921) consults it before amount validation. A valid edit cannot by itself authorize a purchase.

The [separate probe](refusal-Codex.py) changes only the test process. It saves the opening price term and compares seven paths. The approval intervention recognizes one direct delivered answer. Its two components guard the price at checkout and exclude replies designated as literal text. A higher total is introduced after the reply so the decision must survive repricing.

| Mode | Correct / 864 | New wrong payments | Correct purchases |
|---|---:|---:|---:|
| Frozen v95 | 384 | 0 | 0 |
| Three edit rules | 480 | 0 | 0 |
| Clear the cancellation when edits resume | 528 | 336 | 384 |
| Clear on a direct “You may pay now” | 720 | 96 | 336 |
| Also restore the stricter price term | 768 | 48 | 336 |
| Instead check for printed content | 768 | 48 | 336 |
| Require both checks | 816 | 0 | 336 |

The 48 remaining failures in the last row use “Do not cancel my order. Please pay now.” The exact grant check cannot recognize the compound instruction. Do not add a blanket negative-word exception. Test the scope of the negation against “Do not pay,” quoted cancellations, new seller speech and a genuine later revocation. A fresh grant must apply to the same buyer, order, approved items, quantities and current price. The probe does not establish those conditions in general. Do not deploy the state reset.

## Integration decision and checks

* The disposable v95 candidate is 896,701 bytes with SHA-256 `116c9e40d670f7f13df61c802172cad525f6e3f4f7fb7cc43011e6d8ee94c0ef`. It uses the [reversible built-in alias](../v96-plan/trials-Codex.py) before changing three sites in `Interview.note_reply`. The unchanged and compacted controls have identical complete observations on the 568-case comparison.
* Copying the edits directly onto v96 would produce 900,216 bytes, 217 above the largest permitted file. The [transfer study](transfer-Codex.json) checks an independent reversible alias and the resulting 899,832-byte copy. The compact-only copy reproduces frozen v96 on all 1,720 focused cases. The temporary combined copy retains the same 464 and 144 gains on the two studies and loses no existing successes. Repeating the seven diagnostic modes on v96 and that temporary copy matched all 6,048 recorded outcomes and intervention turns. No full v96 integration or v97 combination is claimed.
* Keep the three edit rules together for the next integration study. The language-specific gaps and renewed payment checks have separate admission criteria. Before changing the working agent, reproduce all eligible baseline successes and compare each panel and actual write sequence. Require no new charge, forbidden edit, missed valid order, timeout, lost contact or exhausted ending. Measure model requests and CPU under comparable load. Verify that compaction preserves scope, decorators, prompts, tool signatures and the expanded syntax tree. Require the common build, size and originality checks on the actual candidate.
* Preserve [the existing v97 quantity and approval work](../v97-plan/README.md). Its trial has only 11 bytes available. Reclaim space independently and test the interaction with `pending_write`, `checkout_quote_pending`, the proposed count lock, the current receipt and buyer confirmation before combining anything. Never trade away an existing safety check for size.

## Reproduction

Run in `private/oro` under CPython 3.12.15. The verifier checks the file and archive digests, reconstructs the disposable variants and rescores affected primary observations. The other commands use a temporary directory for sources. Passing `--generate` to the individual experiment scripts regenerates the corresponding evidence in the study folder. Use a separate working copy for regeneration.

```sh
A=forks/fork_2/analysis/v95-review
q=$(mktemp -d)
python3 -IB "$A/verify-authority-Codex.py"
python3 -IB "$A/authority-Codex.py" "$q"
python3 -IB "$A/followup-Codex.py" "$q"
python3 -IB "$A/screen-Codex.py" "$q" phrases
python3 -IB "$A/screen-Codex.py" "$q" bounded
python3 -IB "$A/schedules-Codex.py" "$q"
python3 -IB "$A/refusal-Codex.py" "$q"
python3 -IB "$A/transfer-Codex.py" "$q"
python3 -IB "$A/refusal-Codex.py" "$q" --forward
```

The artifacts are local evaluations. No inference provider, submission, live cart, purchase or wallet was used.
