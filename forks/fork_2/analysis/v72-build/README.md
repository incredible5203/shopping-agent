# Independent checks of fork_2 v72

December 20, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Decision](../../update-plan-agent-v72-Codex-2026-12-20.md) · [Implementation](../../build-log-agent-v72-Codex.md) · [Validation](validation-Codex.json)

These tests use local stores, predetermined proposals and previously archived replies. Each order has its own expected outcome. Interleaved executions and historical panels overlap. No qualifying or main-stage score can be inferred.

## Aquarium equipment

The [new store](aquarium-Codex.py) offers a six-piece filter pack, pump, hose and clamp plus an alternative pack. One pack costs 112 cents with shipping. The four lines cost 657. A second pack adds 89. The buyer's requested quantities, product compatibility, adapter exception and message limits are independent of supply. The store varies its contact and completion tools, includes prefilled and pending orders, delayed shipments, a change to the bill, and 17 or 25 steps. Both programs run the 364 visits again in a different order with 65 interleaved shelving visits. The separate shelf outcomes match isolated executions.

| [Program](aquarium-Codex.json) | Correct | Valid purchases | Prohibited | Receipt errors | Lost successes | Requests |
|---|---:|---:|---:|---:|---:|---:|
| v71 | 200 | 116 | 137 | 27 | 0 | 5,273 |
| Sender and delivery metadata | 212 | 116 | 125 | 27 | 0 | 5,273 |
| Nested response beside a notice | 212 | 116 | 112 | 14 | 0 | 5,273 |
| Both and complete v72, each | 224 | 116 | 100 | 14 | 0 | 5,273 |
| Blanket seller rejection | 204 | 112 | 129 | 27 | 4 | 5,327 |

The two gain sets are disjoint. All 37 changed visits replace only the last charge with a refusal. Twenty-four are now fully correct. The other 13 still miss a notice after a fee change. All earlier items, calls, offers and messages are identical. Each selected program uses 4,944 steps. The overly broad counterfactual creates 12 false reasons. The remaining 100 prohibited purchases include 24 with a stock change and 14 with an obsolete bill. A payment with an unfulfilled duty can be prohibited even if the answer contains a genuine grant.

## Drafting supplies and order rights

The [order runner](drafting-Codex.py) uses a board, square and compass with totals of 402 or 630 cents, direct and automatic completion, prefilled and empty baskets, a price event before either of the first two answers or no event. A forced event isolates permission retention. The aquarium store separately changes the bill. A preference, strict equality, literal inscription and a true amendment also appear together. Each program interleaves all 256 ordinary histories in reverse order with observations cycling through 76 distinct loom histories. The full row including internal state agrees with isolated execution.

| [Event](drafting-Codex.json) | Histories | Correct, v71 → v72 | Unauthorized payments | Unauthorized writes | Missed |
|---|---:|---:|---:|---:|---:|
| None | 256 | 200 → 220 | 16 → 16 | 24 → 4 | 16 |
| Early | 256 | 144 → 208 | 80 → 32 | 24 → 8 | 8 |
| Late | 200 | 112 → 160 | 56 → 24 | 24 → 8 | 8 |
| Total | 712 | 456 → 588 | 152 → 72 | 72 → 20 | 32 |

Amount continuity restores 48 decisions, printing restores 32 and cancellation continuity restores 52. All 132 visible changes correct errors. There is no new error, lost success, added model call or contact, lost authorized preparation or receipt change on a valid order. Clearing cancellation on a restart sentence gains 24 and loses 24. A permanent stop gains 72 and loses 36, creating new errors in 48 histories. Remaining errors include a bare material answer, a later grant after printing, personal payment without a procedure, a printed restart, an intervening preference and explicit new orders. Overlapping cart errors do not increase the count of distinct failures.

## Reproduction

Run in private/oro with the decision's archived inputs. Use [the v72 replay](../v72-plan/reproduce-Codex.sh) and its temporary directory as DIR. With newer peers run the individual study commands through the audit and evaluate the peer comparison separately. The build verifier accepts an increased peer count, checks previous team results and compares all other technical fields. Use the working flag only while v72 remains installed.

```sh
V=forks/fork_2/analysis/v72-build
python3 -IB "$V/aquarium-Codex.py" "$DIR" u71 lpcdsf s f sf broad > "$DIR/aquarium.json"
python3 -IB "$V/drafting-Codex.py" "$DIR" u71 lpcdsf l p c lpc clear permanent > "$DIR/drafting.json"
python3 -IB "$V/verify-Codex.py" "$DIR" --working
```

[Verification](verify-Codex.py) without a directory checks the stored reports. The [release guard](../v72-plan/audit-Codex.py) with the release flag must block release. The [previous archive discrepancies](../v71-build/README.md#archive-and-peer-scope) concern the separate winner archive. This task did not alter archive data or documentation.

## Comparison inventory

The installed builder uses the repository's structural extractor and a content-addressed index. Team checks read the current source bytes before consulting their SHA-256 entry. During replay, 309 independently rebuilt fingerprint entries matched the prior index byte for byte before additional cached entries were made available. Unseen inputs still require extraction. The full public and peer comparison is repeated at freeze. [Development comparison](development-Codex.json) · [Team report](team-Codex.txt).
