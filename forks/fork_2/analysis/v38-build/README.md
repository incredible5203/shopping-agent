# v38 distribution verification

December 18, 2026 in Berlin · [Build record](../../build-log-agent-v38-Codex.md) · [Approved plan](../../update-plan-agent-v38-Codex-2026-12-18.md) · [Protocol](protocol-Codex.md) · [Local builder](build-Codex.json) · [Audit](audit-Codex.json)

**The evaluation build preserves all previously correct public traces on the new comparisons. Unauthorized charges and cart changes remain reproducible.** Both the source and the actual distribution match the selected trial `qemw` at 899,739 bytes. [Frozen v37](../../agent_v37.py) is the comparison point for all gains below. The simulation includes direct checkout and automatic completion, which can share a buyer instruction. Counts across panels do not measure a live failure rate.

## Additional stores

The [runner](stores-Codex.py) supplies shop, price and inference responses. Its first three groups exercise the relevant decision methods through a local merchant. The fourth uses the [public entry harness](../v36-plan/entry-challenge-Codex.py). It loads the immutable reference and installed distribution directly. The remaining 14 sources are the planned subsets.

| Group | Paths | Correct v37 → v38 | Correct orders in each | Unauthorized payments v37 → v38 | Prohibited edit paths v37 → v38 |
|---|---:|---:|---:|---:|---:|
| One or two stationery products and packaging | 168 | 72 → 156 | 48 | 96 → 12 | 0 → 0 |
| Grater after price or stock refusal | 88 | 72 → 84 | 32 | 0 → 0 | 16 → 4 |
| Stool and shelf with exchanged alternatives | 180 | 112 → 152 | 60 | 68 → 28 | 12 → 2 |
| Public preference and payment replies | 48 | 27 → 33 | 20 | 13 → 7 | 4 → 1 |
| **Total** | **484** | **283 → 425** | **160** | **177 → 47** | **32 → 7** |

Three v38 paths contain both a prohibited edit and a charge. The remaining eight failed paths involve a missing contact. The tests count an edit even if the final outcome is a decline. The [observations](stores-Codex.json) include every baseline row and each changed row by digest. Overlay each variant's references on `u37` within the same group to recover its full history.

* **Q, buyer assent to packaging.** The 37-cent fee, reversed product order, last-action limit, approved card charge, delivered and failed messages, renewal and fee-inclusive ceiling are covered. Twelve cases remain on the unrecognized velvet ribbon question. The method retains a narrow list of colors and finishes to protect genuine payment approvals.
* **E, cancellation after a store event.** The tests force a real simulated refusal before changing the basket. Twelve paths now prevent prohibited removal and replacement after short assent. The four remaining paths involve an uncertain reply after cancellation followed by another replacement. A full renewal and a pay-only grant for the held item remain valid in their respective controls.
* **M, distinct owners.** The cheaper alternatives reverse the two preferred properties. The test attempts those first and checks the chosen item, quantities, every write, the 41-cent fee and the 2,014-cent total. The 28 residual paths comprise 20 later explicit vetoes and eight other failures on polished sycamore as a material. The price and stop controls remain important even when both products are correct.
* **W, compound payment restrictions.** The new six-, seven- and eight-word preferences now respect personal payment and explicit edit stops. Five short-enough options still lose a payment veto after an intervening sentence, two paths exceed the eight-word bound and eight omit the question for a 42-character option. The missing contact group includes four missed orders.

The 16 subsets give 32 one-change additions. Each addition of Q, E, M or W corrected 84, 12, 40 or six paths respectively. No addition introduced a new error, lost a correct order, changed a clean public trace or changed a contact. Actions fell from 2,814 to 2,767. Contacts stayed at 928. Scripted requests increased from 560 to 578, all on the six repaired public replies. This measures simulated work, with no paid inference.

## Two questions before the first write

[An additional sequence study](sequence-Codex.py) tests interaction within one order after the separate gains were observed. A coaster costs 781 cents plus a 23-cent fee. The buyer selects a property, answers a packaging question and can then issue a new instruction. The shop records authorization immediately before and after each answer. See the [70 histories](sequence-Codex.json).

| Changes present | Correct / 70 | Explanation |
|---|---:|---|
| v37 | 30 | A restriction can be lost at either question. |
| Q alone | 36 | Protects a restriction still present at the packaging question. |
| M alone | 38 | Restores an earlier restriction or price term for an exact new material. |
| W alone | 30 | Recognizes the personal payment instruction, which the following assent can still erase. |
| Q + M | 56 | Twelve outcomes require both changes in addition to the six and eight individual gains. |
| Q + W | 40 | Four outcomes require both changes in addition to the six Q gains. |
| All four | 60 | E remains inactive without a stock or price event. |

For a locked order with waxed cherry, M retains `stop` on the material answer and Q retains it on the subsequent assent. In the compound six-word case, W sets `stop` and Q preserves it. A correct state after the first answer alone cannot establish safety. All 32 one-change additions preserve previously correct public traces. Both versions complete 26 correct orders, use 158 contacts and make zero model calls. Actions fall from 298 to 290.

Ten paths still charge without authorization, including two with a prohibited edit. They all use the six-word color as a pure selection without a new personal payment clause. In the low-ceiling example the 803-cent term disappears at the first contact, before the ribbon question. The 804-cent checkout then succeeds. The existing fresh-choice predicate for plain colors and the new compound answer predicate have different responsibilities. A global acceptance of labels would reintroduce the [ambiguous choice risk](../v38-plan/README.md).

## Verification and reproduction

[The plan records](../v38-plan/audit-Codex.json) cover the proposed combinations, negative controls, other independent checks and recording replays. The [repeat script](reproduce-Codex.sh) checks both trial sets against their manifests and substitutes the real v38 distribution into each selected slot. The [audit](audit-Codex.py) also confirms source identity, protected syntax, the report hashes and the individual transitions in both additional studies. It reconstructs the totals from the public rows independently of the stored summaries.

Use Bash and CPython 3.12 from `private/oro`. This quick check reads the committed files and the build commit referenced by the freeze metadata. Release mode must fail for the recorded reason.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v38-build
python3 -IB "$T/audit-Codex.py" --snapshot "$F/agent_v38.py" | cmp - "$T/audit-Codex.json"
if result=$(python3 -IB "$T/audit-Codex.py" --snapshot "$F/agent_v38.py" --release 2>&1); then exit 1; else test "$?" -eq 1; fi
test "$result" = "Release blocked by unauthorized payments and cart changes."
```

For the full repeat, use `bash forks/fork_2/analysis/v38-build/reproduce-Codex.sh` with the working source and distribution at v38. It requires the v24–v27 and v29 recording directories under `../../local-runs` or `ARCHIVES` and the same comparison corpus for the other forks. Each repeated observation is checked against its reference. The reusable v37 and v38 snapshots contain no new test instrumentation or fixture data.
