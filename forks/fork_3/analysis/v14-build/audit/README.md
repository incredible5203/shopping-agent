# Independent D20 observations at checkout and close

**No new hard exclusion meets D20.** The [aggregate comparison](summary.json) for `4e6e2dd5…` found zero new isolated reasons, zero new overlapping reasons and zero removed reasons for the receipt, numeric shortage, failed refresh, stock duty or closing rules. The combined checks also changed no reasons. This holds in both the paired and unpaired groups. Retain the existing charge and permission safeguards. The observed histories provide no evidence for promoting a new veto.

| Accepted action | Pass | Fail | Unknown | Paired | Unpaired |
|---|---:|---:|---:|---:|---:|
| Checkout purchase | 46 | 38 | 3 | 60 | 27 |
| Checkout decline | 4 | 13 | 0 | 10 | 7 |
| Basket purchase | 11 | 11 | 0 | 22 | 0 |

Across 104 checkout and 22 basket histories, all 109 accepted purchase snapshots matched both full audits. The 929 checkout and 113 basket purchase observations include proposals, calls, checks and transmissions. None of their recorded snapshots changed. No accepted order had approval due, an applicable stock duty or a qualifying detail refresh for a held line. The control already flagged 30 checkout orders, with 10 passes, 18 failures and two unknowns. Their grades cannot be credited to v14.

The 25 unscored candidate checkout histories and the 27 incomparable purchase boundaries overlap in 24 histories. The decline comparison has its own denominator. The ten paired declines include two passes and eight failures. Neither an unpaired order nor an unrelated decline can supply a missing isolated grade.

## Method

The [observer](veto.py) uses the [same offline archive reader](../../v10-build/audit.md) and its pinned repair controller. Only the repair chooses actions. A recorded reply may be used only on the matching typed request. Each observer receives the visible controller state, cart and post-refusal evidence, shopper revisions and store replies. Grades enter after the final response. A refused attempt, repeated transmission, proposal or preflight never receives its own grade. Each history contributes at most one accepted action.

The original reader wraps `Cairn.note_read` with a four-argument callback. In v14 the separate interview client delegates to this method with a fifth argument, `True`. The original run reached the plain-control comparison and failed with `KeyError: 'same'`. The [adapter](compat.py) forwards the interview call to the original interview branch without recording a primary read. It checks the client type and keeps all four-argument calls under the original observer. With this adjustment both observed controllers matched their plain controls on all 126 histories. The pinned reader, agent and parity assertions stay unchanged. The full report identifies the underlying reader. The aggregate record binds the additional adapter separately.

Two detached copies run alongside the repair. One uses the candidate's receipt reader. The other restores the three v13 methods `fresh_evidence`, `read_bill` and `read_quote`. At purchase, each copy also tests `short_stock` and `stock_ready` separately. Those dispatch checks run outside `buy_faults`. Checking both even when the inherited preflight already objects exposes overlapping reasons. A further check separates a numeric shortage from an unsuccessful detail refresh, then requires their union to equal the original `short_stock` result. The stock observer uses the original tool arguments and raw reply. The coverage observer uses the visible normalized search result and original arguments. Neither initiates any reads, writes or conversations.

For purchases, the control contains the earlier faults plus independent procedure, operation and deadline flags. The receipt arm changes the reader alone. The quantity, refresh and duty arms add one dispatch check each to the control. The combined arm uses all three checks on the new receipt state. For accepted declines, the control uses v13 permission and single-page coverage. Cross each receipt reader with the prior or new closing rule and its own coverage. The closing arm includes both the consent fallback and the exhaustion test. End duties and operation identity remain fixed. A decline verdict grades only the accepted decline.

The [cross-check](check.py) verifies the typed repair exchanges against both full audits and both purchase state hashes at each accepted boundary. A paired order requires agreement at a preflight in each full audit. A paired decline requires the identical accepted action, intent, typed prefix and reply in both native candidate histories. This checks the observed close at the wire. The full audit has no independent preflight snapshot for decline permission. Unpaired, ungraded and stopped histories are tracked separately and may intersect.

An added reason counts as isolated only when the control has no blocker and the other single checks add none. A combined change is compared with the control alone. Removed reasons are separate. A positive D20 decision requires a directly evidenced disqualifier and strictly more graded failures than passes among isolated paired exposures. Neither a tie nor an empty sample supports promotion.

These comparisons hold the action history fixed. They cannot establish how a different search, cart edit, approval exchange or recovery would proceed. A snapshot of the payable cannot exercise a change between preflight and dispatch. The older repair histories also cannot supply a missing proof of consent or demonstrate recovery from an omitted stock check.

## Reproduction

Run in `private/oro` with assertions enabled. Use the reviewed v13 directory as `P`, the independently gated v14 directory as `S` and its registered digest as `SHA`. Keep per-history files in temporary storage and choose unused output paths.

```bash
D=forks/fork_3/analysis/v14-build/audit
python3 -IB "$D/compat.py" --self-test
python3 -IB "$D/check.py" --self-test
python3 -IB "$D/compat.py" "$S/agent.py" "$SHA" "$S/audit-adapted.json"
python3 -IB "$D/veto.py" "$P/agent.py" "$P/audit.json" "$S/agent.py" "$SHA" "$S/veto.json"
python3 -IB "$D/check.py" "$P/audit.json" "$S/veto.json" "$S/audit-adapted.json" "$SHA" "$S/veto-summary.json"
cmp "$D/summary.json" "$S/veto-summary.json"
```
