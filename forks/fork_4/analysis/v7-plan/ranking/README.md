# Replacing a cheaper cart line

**Defer any change to ranking, replacement vetoes or the meaning of cart commands.** V6 found both cheaper listings, inspected them and successfully placed them in the cart. The first observable error was preferring the title over the recorded store category when determining eligibility. That preference recurred after a temporary correction. A mechanical comparison that treats every item in the category as eligible would also suppress necessary replacements.

## Recorded decisions

[Replay](replay.json) uses the working and built v6 files at `adece856652369a72edc26d601be88638ed59f14`, SHA-256 `4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906`. The [v0 and v2 comparison](../../v2-eval/README.md) provides the credited v0 actions and candidate recordings. V6 reproduces all 74 [reference prefixes](../../v3-plan/prefixes.json), with 65 exact endings including 44 successes. Nine stop on a changed model request. The two ordinary single-item losses below are exact replays of the v2 recordings. This does not isolate a code regression between v0 and v6 because model replies differed across the paid runs.

- **First, sweatshirt or hoodie.** The model initially selected the dearer item because the cheaper title suggested a different product. Review then rejected the 4,818-cent line. The agent added the cheaper 3,500-cent line at action 31. A second review now rejected the cheaper line for its title. At the reversal after action 33 the two alternatives both had negative stored verdicts. The agent removed the cheaper item at 35. The [review writer](../../../agent.py#L11236) records the current verdict by cart key. A negative verdict makes [notation_swap](../../../agent.py#L12279) return before it examines a replacement, even when both items are in the same category and their required properties compare equal. Reading the operation correctly cannot change this branch.
- **Second, sweater or cardigan.** The model first preferred the 4,290-cent product, switched to the store category criterion, and added the 2,290-cent line at action 12. It then reversed that interpretation and removed the cheaper line at 13. Neither alternative had a verdict before the reversal. Both were inspected. The current item passed [states_needs](../../../agent.py#L15669), but [same_stated](../../../agent.py#L12238) found no equivalent stated value for the two differently qualified colors. [refuse_swap](../../../agent.py#L12305) therefore left the edit alone. Review subsequently accepted the expensive line. The negative review mechanism does not explain this loss.

Both reversals presented a declared `plus` and `discard` pair with a positive count. [edit_kind](../../../agent.py#L10416) recognizes neither value through [the shared operation vocabulary](../../../agent.py#L10163). [cart_moves](../../../agent.py#L12206) consequently missed the intended removal. The actor still passed the real command to the store, and the changed-line receipt correctly recorded the resulting quantity in [basket_effect](../../../agent.py#L10440). The defect affects pre-dispatch interpretation in these two cases. It did not prevent successful cart edits.

[run_calls](../../../agent.py#L12425) computes retained commands for the whole proposed turn before [call_reply](../../../agent.py#L16146). A veto suppresses a command before its store cost is incurred and changes feedback to the next model request. A partial veto can leave only the removal enabled. Changing the shared operation vocabulary would additionally affect [quantity repair](../../../agent.py#L10340), omitted counts, receipt reconstruction and ultimately the cart used for [checkout and consent checks](../../../agent.py#L2125). The trials change only proposal interpretation and the local veto. They leave the execution path intact.

## Counterfactuals and losses

The [24 earlier controls](../../v3-plan/ranking.py) and [26 supplemental controls](controls.py) grade seeded proposal decisions. The new panel varies category field names, product identity, required properties, stock, price, objective, cart certainty, review and packaging. In two cases per product class the cheaper listing meets every condition including the fixed color rule, which accepts a lighter shade. A product sold as a lid alone is ineligible for a mug request regardless of its shelf and color. The packing checks grade whether a packaging option was misread as a cart removal. There are no calls to the shop or model in either seeded group.

| Trial | Earlier correct / 24 | Supplemental correct / 26 | Supplemental gains / losses vs v6 | Changed recorded prefixes / 74 |
|---|---:|---:|---:|---:|
| v6 | 14 | 16 | 0 / 0 | 0 |
| Any enum with the removal token | 16 | 16 | 2 / 2 | Untested |
| Named operation field with the pair | 16 | 16 | 2 / 2 | 0 |
| Price veto alone | 8 | 16 | 0 / 0 | Untested |
| Evidence veto alone | 14 | 16 | 0 / 0 | Untested |
| Named pair plus price veto | 10 | 8 | 4 / 12 | 5 |
| Named pair plus evidence veto | 16 | 16 | 4 / 4 | 1 |
| Literal operation contract | 14 | 18 | 2 / 0 | 0 |
| Literal contract plus evidence veto | 14 | 18 | 4 / 2 | 0 |

[Full results](controls.json) separate regained, lost and still incorrectly blocked cases. The price veto checks for one requested item, one active line, a cheaper existing price, a shared item classification and a paired edit. Evidence additionally requires no negative verdict, a ready cart, supported requirements and no linked items. The price rule lost six earlier decisions involving the wrong color, missing detail or a negative review. The paired enum still misclassifies packing with the same field name and choices. The literal control supplies an explicit synthetic operation description to isolate role uncertainty. Even with that information, the evidence veto lost both qualified-color accessory replacements. [Matching a stated property](../../../agent.py#L15688) does not by itself establish the product type. The literal role control alone has no effect on any historical prefix and depends on a specific description absent from the recordings.

Among the 74 v6 prefixes, 16 had at least one proposal involving a single current cart line and one other proposed addition. Eight of these episodes were previously successful, and six of the eight included a dearer proposal. These counts include additions without proven replacement intent. They do not measure losses caused by a veto. Every historical trial preserved all 44 credited traces. The price combination changed five failed prefixes including both reversals. The evidence combination changed only the second reversal. Each replay stopped before supplying the next unmatched reply. No recovered order, final charge or resource saving follows from a changed prefix. All candidate edits were oversized diagnostics. No candidate is eligible for a build.

## Next decision and reproduction

Keep the v6 path. Before any replacement veto, require evidence that the store's product-type and attribute contract establishes eligibility for this request, the old line remains available and supported, the two commands genuinely form one replacement and no later instruction or review requires the edit. Preserve quantity repair, replacement after a shortage, revised spending limits, cart identity, approval and every previously successful trace. A qualifying test must demonstrate valid completed purchases on new store variants with no newly blocked eligible replacement, unauthorized payment or extra budget use. Roll back the local veto and operation interpretation together on a joint failure. Any prompt experiment needs independent evidence after its first changed request.

Run from the private repository root using the existing recordings. The probes use only disposable private agent copies and the offline transport. No provider, archive or staging action is involved.

```sh
r=forks/fork_4/analysis/v7-plan/ranking
python3 -IB "$r/controls.py" | cmp - "$r/controls.json"
python3 -IB "$r/probe.py" ../../local-runs/fork4-v2-2026-12-17/paid | cmp - "$r/replay.json"
```
