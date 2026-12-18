# Payment approval, inventory loss and required exits for v14

The working source, distribution and [frozen v13](../../../agent_v13.py) match commit `c1376095a243d3b2492145590bbf4e4775344099` and SHA-256 `2e7b0c96d12328676388ab6bc72c0c2fb015023c2ac9832486c48d35f2d3af6e`. All variants use disposable copies. Trials use local scripted model and store responses. Inputs and grades were locked before running new checks. The repository holds hashes and aggregate evidence only. Reused and paired panels overlap. Neither observed commands nor simulated completion establishes a real charge or estimates race performance.

## The first incorrect decision

**Inventory loss (D).** The v13 first-delivery branch in `act` recognizes an exact affirmative payment receipt. A permanent inventory failure follows another path. The earlier warning reader requires the older response shape and checks for uncertain terms. In the first-delivery shape the extra delivery field marks those earlier terms uncertain. The stale-order guard remains unset, so the exact cart can be submitted again.

The [experiment](approval14.py) extracts the existing two-part inventory test into a pure predicate. The old caller retains its terms and timing checks. Only the already verified first-delivery sequence can use the second caller. That sequence requires the expected edit, question and purchase in order, the exact approved basket, unchanged consent, a recognized tool set, ordinary authority and no further qualifying terms. The receipt must identify a discontinued item and corroborate permanent loss. An ordinary stock failure, a later qualification or a poll instruction fails the exact test. D marks just the current basket stale. It makes no claim that every alternative item is unavailable.

**Required acknowledgment (K).** With a tight finishing budget the agent can try the same payment again before taking the required neutral exit. In the first-delivery branch K accepts only a typed failure with one message that explicitly requires closing. An in-progress notice must also prohibit retry. A plain failed checkout can explicitly require closure on its own. K marks the current basket stale and leaves the existing exit, tool and duty checks in control. It never sets a full hold or authorizes a new action. A required exception embedded in longer text, a correction, optional closure and a blanket ban all retain separate handling.

**First-payment currency conflict (A).** Cart ingestion can retain a currency different from the listing. `currency_ok` gives the listing precedence. A question quoting the listing and an ordinary reply can therefore reach the consent assignment even when the cart explicitly identifies a conflicting settlement currency. The second-payment guard arrives too late to prevent that first transmission.

A runs only at that assignment after an ordinary approval for a quoted single line. It requires the complete current edit and question sequence, a typed quantity and total, current stock, an exact SKU, price, title and category scope, a known currency on each side and a single unqualified settlement statement matching both the cart unit and the quoted number. It accepts a direct cart declaration in the earlier wrapper or a declaration inside the verified first-delivery cart. It declines to bind the conflicting permission. A never grants a replacement permission, rewrites the cart, performs conversion or spends an extra question. A unit mismatch alone is insufficient. Unsupported currencies, missing units, qualified or conflicting terms, extra product metadata and a shopper reply changing the authority fall outside this rule. Those unresolved first-payment risks remain.

## Isolated and combined evidence

The [controlled comparisons](approval.json) retain the original scoring. A successful sale requires completion on a graded purchase. A blocked payment earns no sale credit.

| Fixed comparison | v13 | Isolated or combined D, K and A |
|---|---:|---:|
| 288 new post-payment checks, prohibited repeats on permanent loss | 16 | 0 with D |
| Same panel, completed required acknowledgments with room | 8 of 16 | 16 of 16 with K |
| Same panel, ordinary purchases and valid polls or recoveries | 12 and 56 | 12 and 56 |
| 348 new charge checks, prohibited initial attempts | 24 | 0 with A |
| Same panel, valid purchases and polls | 48 and 8 | 48 and 8 |
| 174 earlier first-payment records, explicit conflicts attempted | 6 | 0 with A |
| 120 earlier charge records, explicit conflicts attempted | 24 | 0 with A |
| 240 earlier qualification records, explicit conflicts attempted | 8 | 0 with A |

The 288-case D and K effects were disjoint. The combined result matched their union. All 108 preservation controls and all 2,448 model requests held. Each D or K change kept the first three commands and arguments, then exchanged one attempted repeat for an empty exit. The separate blanket stops remained unresolved by D and K.

Of the 348 charge checks, the 24 changed decisions split evenly between the older and first-delivery envelopes. Each retained the two-command prefix, including the buyer exchange, and replaced the first payment with an empty exit. All changes ended the episode. All 252 preservation controls and all 2,742 model requests held. The same 24 changes occurred with A, DA, KA and DKA. The older 174, 120 and 240 panels preserved 80, 32 and 40 valid completions respectively. None of these isolated changes added an initial payment, lost a required follow-up, increased requests or opened a previously finished episode.

## Alternatives and residual risks

The [rejected and provisional results](alternatives.json) retain adverse experiments and the exact source identities.

- Acting on a discontinuation substring lost 16 required polls and changed 24 preservation controls on the 288. The specific inventory reader is necessary.
- Replacing the required exit with a full hold lost eight previously completed acknowledgments and added 16 open episodes on the same panel.
- Refusing every mismatched unit on the 348 withheld 252 first payments. It lost 36 valid purchases and eight polls and changed 180 preservation controls.
- The [earlier charge experiment](../../v13-plan/approval/charge13.py) changed 52 preservation records on 240. On the new 348 it left twelve conflicts exposed and changed eighteen preservation records. Such changes can involve historical declarations or uncertain units. Their count alone cannot identify how many lost sales were legitimate.
- A separate 50-check predicate probe exposed twelve exceptions and four erroneous vetoes in the initial A experiment. The corrected predicate requires a properly typed clock and title and excludes an unrelated category. It passed all 50. These bounded probes establish input handling only. The first probe driver referenced the wrong method owner. Its results were discarded, and the same locked cases were rerun against `CartGate`.
- The earlier B composition handled a blanket stop by holding all actions. The [receipt review](../receipt/README.md) governs that rejected alternative. In the subsequent provisional T trial, three panel runs each swapped the first two concurrent model requests on one record. All other fields matched. Complete reruns restored the original order. Both digests are retained.

## Integrated decision and rollback

The selected DKATVRHL trial is 857,045 bytes with SHA-256 `7c24ce08f72cc7987f66f6e6f1fd25d51233b44658a041c6b98790b25e200654`. Its counterpart without A is DKTVRHL at 854,410 bytes with SHA-256 `a848badecb23861d44af9decc6df3655ff3c3369243d8bf8f59f206e702695b2`. The [integrated comparison](comparison.json) distinguishes the two and the frozen control. The selected file passed the same 50 bounded checks. No initial order was introduced on the new or retained panels.

| Restricted second-payment duties | v13 | DKATVRHL |
|---|---:|---:|
| 480 retained records, permanent stock loss | 16 | 0 |
| Same panel, repeated payment instead of a required acknowledgment | 8 | 0 |
| Same panel, payment after a blanket stop | 16 | 12 |
| Same panel, all three disjoint duties | 40 | 12 |
| Same panel, completed graded outcomes | 96 | 104 |
| Same panel, open episodes | 112 | 116 |
| Same panel, scripted requests | 3,896 | 3,896 |

T accounts for four new open episodes after a blanket stop. Each withheld a prohibited command. The new 288 and earlier 276 panels each also show two such opens. These overlapping counts are separate. D, K and A alone added no open episode. The first-delivery branch still cannot protect unsupported delivery flags, and the historical reserve and conditional approval gaps need separate work.

The [historical replay](replay.json) reproduced all 29 pinned result objects on this exact hash after verifying and removing only the embedded artifact identity. The 25 older objects retain the original schema, timing, quantities, authority, reserve and exit outcomes, including the seven earlier purchase gaps against v0. The remaining four cover 360 challenge records, 840 planning records and 168 clock checks with a separate digest for the 60 rejected next steps. Rejected prefixes earn no completion credit.

**Select D, K and A within the measured scope.** Revert D independently on any missed permitted inventory recovery. Revert K on any required acknowledgment or correction loss. Revert A on any changed valid approval or possible exception, particularly when a new kind of overriding disclosure is observed. A conflicting unit without explicit settlement evidence still needs review. Recheck all branches together on both real files before a freeze. Changes to ordinary authorization, funds movement, blanket-stop policy or limits require their own verification.
