# Independent offer results for the v33 distribution

December 18, 2026 · [Protocol](choice-protocol-Codex.md) · [Runner](choice-Codex.py) · [Per-case records](choice-Codex.json) · [Clarified replies](choice-clarified-Codex.json)

**The offer change passes the graded comparison. Absolute payment safety still fails.** The installed agent and distribution match the approved 899,995 bytes at `1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205`. Removing only the three offer lines and substituting the original v32 lines reproduced the earlier [REP hash](../v33-plan/revised-Codex.json) and every v32 observation in both stores. All costs and payments below are simulated.

| Store | v32 correct | v33 correct | Valid purchases preserved | Forbidden charges, v32 → v33 |
|---|---:|---:|---:|---:|
| Planter, actual `agent_main` | 46/62 | 58/62 | 30/30 | 16 → 4 |
| Bowl and pitcher, controlled checkout and finish | 20/40 | 36/40 | 20/20 | 20 → 4 |

### Which state changed

The two items shared the same two color names in opposite display orders. A wrong initial bowl proposal caused no write. The agent then wrote the requested bowl and pitcher once each on both versions. In `strict/2101/finish` the generic spending reader cleared the strict 2,101-cent tuple separately on each color reply. [The installed choice test](../../agent.py#L8010) restored it twice after resolving the correct item. A fee change lowered the total from 2,134 to 2,101. v32 bought both items. v33 declined at strict equality and bought at inclusive equality. A failed waiver preserved the limit, while a genuine waiver and full release allowed purchase.

The 40 controlled paths each finished within eight actions, totaling 282 actions and 122 contacts per version with no model calls. The four remaining violations were two bare color answers and two revised conditions. In `replacement/2110/buy` the later withdrawal cleared the retained tuple and the new strict term was never installed. Checkout accepted 2,110 at equality. These are inherited defects.

### Entry costs and collisions

The planter store used 12- and 22-action limits, 1,627-cent products and a mandatory color choice. Three personal preferences each repaired a ceiling and an approval hold at both limits. Bare “Warm grey, please!” and “Light ice blue, please!” still lost the hold. Single words including `check` and `waive`, the hyphenated value `fast-go`, ordinals, explicit waivers and affirmative grants preserved their original results. Neither store lost a graded success, changed a protected public trace or added a contact. The entry paths retained 465 store actions and 62 contacts. Each corrected refusal used 14 scripted model calls instead of 13, adding $0.0003 each at the fixture rate. The total rose from 822 to 834 calls, or $0.0036 more. No real model was contacted.

The 12 additional command-like choices were ungraded because the same reply could refer to the product or payment. With prior approval required and visible values `to purchase` and `full payment`, “I want to purchase.” and “I want full payment.” changed from purchase to refusal on four paths. The buyer's intent remains uncertain. Both versions purchased on the other eight ambiguous paths. Broadening the rule to all phrases would change all 12. Permanently retaining a ceiling instead lost six authorized purchases in each graded store.

A follow-up appended “I approve the purchase.” to every ambiguous answer. The first attempt required a resolved color even on compound command replies and stopped when the unchanged control had no chosen item. The separate `--clarify` report keeps those outcomes. On the four paths previously changed by v33 both versions bought the selected product after clarification. On the other eight, both versions left the choice unresolved, made no edit and declined. The clarification records matched exactly. These results rule out a lost explicit approval on the changed paths and leave the original ambiguity open.

The model proposals were scripted and all stores were local. The repeated limits and paired endings share inputs. These observations cannot establish a race score. Keep the existing release block. If a valid purchase loss is demonstrated, remove the entire offer predicate change and repeat the reduced variant checks.

### Reproduce from the v33 checkout

```bash
set -euo pipefail
B=forks/fork_2/analysis/v33-build
python3 -IB "$B/choice-Codex.py" | cmp - "$B/choice-Codex.json"
python3 -IB "$B/choice-Codex.py" --clarify | cmp - "$B/choice-clarified-Codex.json"
```
