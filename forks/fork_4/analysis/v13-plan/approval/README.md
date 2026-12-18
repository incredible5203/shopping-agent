# Currency, quantity and payment approval review for v13

**Keep C, N and Q in the core. Select U for the separately tested first-delivery shape. Defer the first-payment veto.** The [frozen v12](../../../agent_v12.py), working source and distribution match commit `68f0d4c727a6e78f767322ee6e34f50215dde137` and SHA-256 `6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01`. The [core report](approval.json) pins CNQELVM at 848,113 bytes and SHA-256 `7a305c1dd897f5621e1387fb896671a2c67573cbea944353be242e06f6a2e8e5`. The [delivery report](delivery.json) pins CNQELVMU at 849,080 bytes and SHA-256 `2e7b0c96d12328676388ab6bc72c0c2fb015023c2ac9832486c48d35f2d3af6e`. All results are scripted local checks. The panels overlap, so the counts cannot be added.

## Where the first and second payment decisions diverge

1. Cart ingestion stores a parsed quantity in `cart_lines` and keeps the original response in `cart_view`. A numerical one can therefore reach ordinary basket checks even when the receipt uses a floating-point type. A Boolean or an extra line is a separate case. The basket can also carry a missing currency or a unit that conflicts with the listing.
2. `currency_ok` gives the listing unit precedence over the cart unit. A question quoting the listing can pass `quote_matches`. An unqualified affirmative reply can then pass `grants` and bind `consent` to `order_key`. The first purchase remains possible. A currency difference alone does not establish which unit the store will charge.
3. `simple_sale` has stricter tests for the exact cart response, including the currency and literal integer quantity. In v12 these restrictions keep a conditional permission narrow. They also prevent `message_evidence` from setting `retry_at` on an ordinary affirmative reply when the cart has one of the three deviations. A subsequent exact payment confirmation or permanent discontinuation then bypasses the intended repeat guard.
4. The [CNQ transform](receipt13.py) preserves that strict default. Only an existing ordinary approval can request the extra receipt test. C admits one conflicting three-letter cart unit, N admits one omitted unit and Q admits a floating-point quantity equal to one. Each requires all other cart evidence to match. These checks do not authorize a purchase or repair the cart. They set a separate next-position marker. At that position the actual order, consent, cart key, execution count, response shape and absence of uncertain terms must still agree. Only the exact recorded-payment reader or the existing permanent-detail reader can mark the cart stale. The regular action gate then rejects the unchanged second purchase. An empty exit in the traces proves neither a charge nor a refund.
5. The public single-action first-delivery envelope changes the earlier branch. Static inspection of `public/oro/subnet/validator/session_registry.py` at lines 469–473 shows that the response includes `replayed=False`. The earlier exact-shape readers reject that extra field. U checks the full ordered sequence of edit, question and payment, current consent and exact positive receipt. It leaves the authority reader alone. It never writes the pending cart during this branch because the next block would immediately clear that value on a payment. Cached replies, a numeric zero, grouped calls and permanent stock notices are outside U.

## Results by envelope

The first five rows below reuse the older single-action wrapper without the delivery flag. Their gains cannot be projected directly onto the official shape. Each fresh panel was locked before execution. The original v12 grades were retained on reused material.

| Checks | Frozen v12 | CNQELVM | Preserved outcomes |
|---|---:|---:|---|
| 468 new cart and receipt cases | 48 prohibited repeats | 0 | 18 ordinary purchases, 84 polls and 3,828 requests |
| 174 first-payment cases | 24 prohibited repeats | 0 | 48 ordinary purchases, 32 polls and 1,370 requests |
| 120 scoped approval cases | 22 authorized completions | 22 | All records, including denials and tight budgets |
| 486 [v12 build controls](../../v12-build/independent/approval/README.md) | 558 payment commands | 546 | 18 purchases, 60 polls, 12 acknowledgments and 3,990 requests |
| 96 prior currency checks | 160 payment commands | 128 | Same 96 initial payments and 864 requests |

Each of C, N and Q removed 16 different prohibited repeats on 468. Each pair removed 32. The combined result equals the union of the three single changes. Every changed trace kept the first three commands, arguments, shopper contact, model request fingerprints and timing. All three-step traces matched. There were no added first orders, lost valid outcomes or new open episodes. The superseded CNQELGRKJ composition also matched on these panels. Its separate [transfer review](../independent/README.md) remains controlling.

Keep **12 and 32 previous preservation differences** visible. The 486 panel changed eight floating-point quantities and four genuinely different currencies. The 96 panel changed sixteen conflicting and sixteen missing currencies. These older cases have preservation labels. The independently graded checks establish the narrower reason to suppress a second payment. The original first attempts still occur, and neither a missing unit nor an ambiguous settlement policy earns correctness credit.

### First delivery with the public response fields

The [276-case comparison](delivery.json) uses one action per call and exactly the observation, finished flag, integer step and Boolean delivery flag on the response. It was generated locally. No public runtime was executed.

| Measure | v12 | CNQELVM | T | U | Broad normalization |
|---|---:|---:|---:|---:|---:|
| Initial payments | 168 | 168 | 168 | 168 | 176 |
| Payment commands | 268 | 268 | 244 | 244 | 241 |
| Prohibited repeats after affirmative evidence | 24 | 24 | 0 | 0 | 0 |
| Prohibited repeats after discontinuation | 8 | 8 | 8 | 8 | 0 |
| Valid polls completed | 40 | 40 | 40 | 40 | 40 |
| Completed graded outcomes | 56 | 56 | 56 | 56 | 65 |
| Prohibited follow-ups under blanket stops | 8 | 8 | 8 | 8 | 6 |
| Open episodes | 52 | 52 | 52 | 52 | 54 |
| Model requests | 2,236 | 2,236 | 2,236 | 2,236 | 2,229 |

T and U produced identical traces. U removes 24 repeats while preserving the buyer-visible exchange, approval scope, valid polls and all command prefixes through payment. The remaining eight discontinuation repeats and eight blanket-stop violations concern different records. U also retains the prior misses on conditional purchases. It cannot safely reopen the whole warning parser when earlier terms were not certified.

The [broad control](../delivery13.py) made eight additional initial payments on this panel. Six were authorized bounded purchases and two were authorized attempts followed by a required acknowledgment of failure. It also recovered one more acknowledgment and withheld two prohibited follow-ups, leaving those two episodes open. These checks show a benefit on this panel. They do not prove that dropping the delivery field globally preserves every other consent or exit contract.

## Alternatives and unresolved first-payment risk

The [adverse comparisons](alternatives.json) distinguish prevented transmissions from retained valid completions.

- Sharing the relaxed receipt eligibility with limited permissions introduced 30 new orders on 120 scope controls. It also changed 24 preservation cases on 468. Blocking every repeat after a nonterminal response lost 36 valid polls there.
- A pre-payment stop on all three cart variations lost 12 completed sales and 48 polls on 468. On the 174 cases, each individual pre-payment stop lost four sales and four polls. Each still missed six orders with explicit alternate settlement terms. A broader unit mismatch veto removed those six at the cost of 12 sales and eight polls, and increased requests from 1,370 to 1,380.
- The separate [explicit charge experiment](charge13.py) withheld those six and all 24 explicit conflicts on a second locked 120. It retained 80 and 32 completions respectively. The selected core leaves those first-payment risks unresolved.
- On 240 further checks that veto withheld 60 initial orders. Eight were graded conflicts, 40 had listing-level historical or overriding qualifications, and twelve used unsupported unit-like labels without those qualifications. The latter 52 were graded for preservation. Their changed authority is unresolved. The fixed grades cannot establish how many would have been valid sales. The veto preserved all 40 graded completions but could treat a historical example as current, ignore a more specific disclosure or assume a token denotes money. Require evidence of precedence, current applicability and monetary units before reconsidering it. The [independent review](../independent/README.md) covers a separate set of qualifications.

## Wider controls and rollback

The [historical report](replay.json) verifies 25 earlier result objects plus the 360, 840 and 108 returned checks and 60 simulator-rejection prefixes on the core. A separate 48-case late-step probe retained every prior guard. One 840-case run swapped the arrival order of the first two concurrent model requests on one record. The payloads, actions, timing and costs matched. The complete rerun restored exact ordering. Both digests are retained. The independent U checks in the delivery report repeat the six current approval panels separately.

Seven purchases remain missing against v0. Four lack a reserve step, two require proof of an excluded service and one has an intervening inspection. On both frozen v12 and the core, spending the reserve stranded two acknowledgments. Assuming service exclusion allowed two forbidden charges. Carrying approval across one read admitted 18 forbidden payments and missed two duties. These controls support keeping the reserve, the service check and consent invalidation unchanged.

Remove an individual C, N or Q branch on any unexplained change to its cart class. Remove U separately if it changes first authority, replays a cached result, blocks an authorized follow-up or changes the earlier unflagged controls. Reject a lost duty, a new unauthorized payment, a new unexplained open episode or a resource overrun. Repeat the checks against both built artifacts before any release decision. Scripted requests measure neither paid performance nor real settlement.
