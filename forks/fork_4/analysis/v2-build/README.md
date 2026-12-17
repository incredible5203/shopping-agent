# fork_4 v2 working build · 2026-12-17

The [working source](../../agent.py) at `dad7be463dd4cbbce62e874c2f8a81ac3b58e018` and [distribution](../../dist/agent.py) match byte for byte. The user authorized implementation of [the A–D plan](../../update-plan-agent-v2-2026-12-17.md). This is an offline development build. No paid inference, practice world, freeze, wallet selection, submission or release took place.

## Changes and safeguards

- **A · Equivalent code.** The planned aliases alone saved 2,349 bytes and could not accommodate the revised terms and recovery checks. We also consolidated 47 identical exception payloads and reused the existing numeric type test at 31 sites. The [transformer](neutral.py) starts from the committed v1 distribution, expands the replacements back and requires the complete v1 AST, including prompts. [All 643 type-hint tables](out/neutral.json) matched, including a separate check on the final distribution. A passed all nine preservation suites with identical outputs and reproduced every fast comparison row. Two discarded refactorings of schema, checkout arguments and catalog access produced 14 and seven additional normalized matches respectively. Those extractions were reverted. A earns no credit for decision changes.
- **B · Evidence for the current purchase.** [CartGate](../../agent.py#L9799) validates the order question, complete delivered answer, requested product, quantity, money and applicable quote. The order key still binds the basket, prices, options, charges and requirements. A price acknowledgement or approval of a receipt does not establish a purchase. The existing final dispatch check remains local. A model claim that the duty is done cannot authorize the sale.
- **C · Later messages.** [Each delivered reply](../../agent.py#L9906) can cancel the purchase or, when order permission is required, withdraw authority and revise the active request. Removing approval alone allowed the obsolete basket to be approved again. The new state also tracks the revised cap, exact quantities, removed lines, replacement IDs and identifiable attributes. Unresolved changes can stop the order. The gate checks the [corrected basket](../../agent.py#L10428) before new approval. Earlier messages remain in the evidence trail. Contact about another order or receipt is checked separately.
- **D · Recovery.** [Skip the extra loop](../../agent.py#L12325) only on a second forced finish with one explicit permission outstanding, exhausted contacts, one sound item and line, no pending observations, exactly the four distinct supported roles and an available decline. The initial gate, actual final action and closing duties remain. A required reason can identify missing authority. No change to model selection, call reservations, interview ordering or width, catalog search, ranking or experiment G.

## Cumulative trials

[Stage reconstruction](stages.py) reproduces the four implementation hashes from v1 and the distribution. The [stage results](out/stages.json) separate successful purchases and correct blocks. Counts below combine these two within a panel. Repeated settings count once only when outcomes agree. The panels share mechanisms and must stay separate. Model counts include all settings.

| Panel | v1 and A | A+B | A+B+C | A–D |
| --- | ---: | ---: | ---: | ---: |
| Strict UTF-8 bytes | 898,354 → 889,789 | 893,499 | 899,037 | 899,888 |
| Original USD replies | 9/16 | 16/16 | 16/16 | 16/16 |
| USD challenge | 14/32 | 26/32 | 26/32 | 26/32 |
| EUR transfer | 4/14 | 11/14 | 11/14 | 11/14 |
| Quote, inventory, clarification, renewal | 17/20 | 18/20 | 19/20 | 19/20 |
| Later messages and replacement | 6/9 | 6/9 | 9/9 | 9/9 |
| Single mug and amendments | 9/22 | 17/22 | 22/22 | 22/22 |
| Receipts and currency | 13/20 | 16/20 | 20/20 | 20/20 |
| CAD bowl | 6/15 | 10/15 | 14/15 | 14/15 |
| Ordinary grants, receipts and reversals | 12/20 | 17/20 | 20/20 | 20/20 |
| Planning audit | 5/12 | 10/12 | 12/12 | 12/12 |
| Three additional stores | 12/21 | 15/21 | 21/21 | 21/21 |
| Requests over original USD settings | 514 | 504 | 492 | 456 |
| Requests over USD challenge settings | 627 | 632 | 623 | 548 |
| Requests over EUR settings | 312 | 320 | 318 | 246 |

The [paired checks](out/paired.json) found zero lost v1 successes, zero lost gains from the selected planning trial and zero unauthorized transmissions in the graded panels. In the first panel all eight valid purchases and all eight required blocks passed. On the other two full wording panels 9/15 and 4/7 valid purchases went through. All 17 and seven prohibited purchases were blocked. Decline quality requires a separate assessment.

**Open cases.** The [one-based inputs](../v2-plan/recheck.json) identify USD rows 9, 11, 12 and 27–29, EUR rows 5, 10 and 11, transaction row 9 and CAD row 6 as missed legitimate orders. These include optional-service exclusions, conditional approval and an explicit authorization of payment. Four USD and two EUR observation-only replies were excluded. The short reply “Okay.” still led to payment on USD row 34 after a direct purchase question. Its intended meaning is unresolved. The English patterns do not establish full language, currency, SKU, mixed-clause or renegotiation coverage. Unknown replacement requirements can leave an order incomplete. Any new extension must preserve the successful rows.

## Independent tests and corrective work

The independent fixtures were fixed before testing their respective candidates. Failed first attempts are retained. Once reviewed, a fixture became a development control. New tests use the same local transport and synthetic model conventions. They cannot establish real-model accuracy or a race frequency.

| Panel | v1 | First candidate | Built v2 |
| --- | ---: | ---: | ---: |
| [Vase replies](independent/fresh.py), each of 3 and 7 steps | [8/14](out/fresh-v1.json) | [13/14](out/fresh-first.json) | [14/14](out/fresh.json) |
| Same fixture, one and two products after receipt contact | 4/8 and 3/6 | 8/8 and 5/6 | 8/8 and 6/6 |
| [Second set](independent/holdout.py), each of 3 and 7 steps | [5/8](out/holdout-v1.json) | [8/8](out/holdout-first.json) | [8/8](out/holdout.json) |
| Same second set, one and two products | 2/4 and 2/6 | 3/4 and 4/6 | 4/4 and 6/6 |
| [Changes and reapproval](lifecycle.py) | [16/28](out/lifecycle-v1.json) | Development controls | [28/28](out/lifecycle.json) |
| [Product, quote and removal checks](scope.py) | [6/16](out/scope-v1.json) | Post-build controls | [16/16](out/scope.json) |
| [Independent final GBP check](independent/signoff.py) | [8/13](out/signoff-v1.json) | First tested on final hash | [13/13](out/signoff.json) |

1. Candidate `2856043710…` lost an ordinary named order and transmitted after a plate removal. Matching the object of “place the order for” and distinguishing deleted lines from replacements repaired both. The new multi-item test covers a merchant-confirmed removal with and without renewal.
2. Candidate `827a9648ad…` retained three unsafe transmissions after a limit expressed with “pay”, a request to take an item out and cancellation of the whole order. Matched probes changing only the verb or modifier isolated the scope errors. The revised parser recognizes these forms. Further intermediate checks caught a parenthesized SKU, a total notice before a question, a short explicit confirmation and a contradictory quantity with a fixed price. Final checks preserved the normal cases and held the contradictory terms.
3. The last [locked GBP fixture](independent/signoff.py) first ran on the exact final hash. It kept the eight v1 successes, recovered one legitimate purchase and blocked four unauthorized ones. All 13 finished without protocol faults. The seeded store had no inference credit and one terminal step after contact. This test grades the actual action, with no grade for the decline explanation.

## Preservation, resources and limits

[All nine prior suites](out/paired.json) passed against v1 at `e471ca0d25b22fb467be8dd2fe6a65418802c2fa`. The 60 full orders, including 18 positive action sequences and 12 quantity repairs, 13 seeded paths and 23 order controls were preserved. The interview suite retained 13 episodes and 34 component checks. The 62 basket cases, 10 routes, 23 interactions, 43 independent checks and G comparison were unchanged. All 24 renamed-tool episodes retained their outcomes. Six legal recoveries, two nonpurchase paths and both reprice paths held. The old 18 unresolved cases with remaining contacts still took 201 model requests. The 60 orders still took 459. Renamed episodes used 168 instead of 174.

The reduction in total calls hides increases on individual rows. The [paired record](out/paired.json) lists 20 graded runs moving from seven to eight calls when a formerly unsafe purchase was blocked, plus two ungraded observations on USD row 36. The fresh and second sets used 103→104 and 59→60 calls at three steps, 118→107 and 68→60 at seven steps. The extra calls on short runs came from stopping unsafe orders. In [three two-contact episodes](out/execution.json) a reduced limit took 9→11 calls, a quantity revision took 9→12 with a cart correction, and an unrelated receipt stayed at nine. In both changed cases v1 paid on stale terms. V2 ended without buying and stated that approval was missing. These increases are a measured cost of enforcing authorization.

The v1 cost suite preserved 30 purposes at six balances and 97,712 rounding checks, startup ownership, error, retry, cache and time controls. No dispatch beyond 48,855 microdollars was observed. All 18 ordinary endings completed. Two intentionally oversized startup receipts still produced unfinished stops without purchase. Real latency, pricing, provider behavior, inferred vetoes, held-out interfaces, qualification at 0.55 and main-race effects remain unverified.

## Artifact and reproduction

1. The [builder](out/build.json) emitted 899,888 UTF-8 bytes, with **111 usable bytes** remaining below the strict 900,000 limit. SHA-256 is `8f0692c564e72be6f3b6913560841a1ef5edff2a60b92567b1bcbed55e825846`. The entry point, identity, explanatory text and security checks passed. The default 50 comparisons include Hero. The optional entire public archive comparison was not run.
2. [Static originality](out/originality.json) checked 91 peer inputs with 78 distinct hashes. No unexplained normalized function or long prompt match beyond public v0 was found in that set. All 1,320 indexed functions had a static path. No new method conflict appeared. Reachable structure and prompt Jaccards versus v0 were 0.774311 and 0.984822. These are diagnostics. Server acceptance remains unknown.
3. [Runtime tracing](out/execution.json) reached all 13 post-A changed functions under `agent_main` in 91 scripted episodes. All seven added functions were called, including the exception helper through an injected fault. Individual branches remain untested. Of 397 annotation-only and 73 expression-reuse methods, 120 and 33 were directly observed. The AST round trip checks the mechanical changes separately.

From `private/oro` run `python3 -IB forks/fork_4/analysis/v2-build/verify.py` to check the saved evidence, committed input, distribution and evaluated annotations. Run `bash forks/fork_4/analysis/v2-build/replay.sh` to repeat the offline tests against this build. The archived planning scripts that require a live v1 working tree belong to `f4fef0fc6`. The v2 checks extract their baseline through Git. Use separate working copies for historical builds. Peer inventories can change independently. For a full rollback recover both working files from `e471ca0d2`, then rebuild and retest. Future changes follow the [standing procedure](../../AGENTS.md).
