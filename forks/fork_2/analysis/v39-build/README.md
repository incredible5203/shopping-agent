# v39 build verification

December 18, 2026 in Berlin · [Decision](../../update-plan-agent-v39-Codex-2026-12-18.md) · [Protocol](protocol-Codex.md) · [Build record](../../build-log-agent-v39-Codex.md) · [Local gate](build-Codex.json) · [Audit](audit-Codex.json)

**Evaluation only.** The current distribution matches the selected v39 trial. Of 586 new store paths, 491 were clean, up from 296 on [frozen v38](../../agent_v38.py). No previously correct path was lost. Unapproved charges and edits remain, including a complete failure on this optional-question fixture. No inference provider, registration or submission was used.

## Independent stores

The [runner](stores-Codex.py) loads the actual distribution and frozen v38 directly. It also checks the whitespace-only control and every partial implementation on the same fixtures. Expected products, fee-inclusive amounts, authority and permitted writes are specified by the buyer and store. A path is one execution with a particular route, product order, limit or substitution. These are scripted tests with deliberately repeated scenarios. Their frequencies cannot be interpreted as production rates.

| Group | Paths | Clean v38 → v39 | Correct orders retained | Forbidden charges v38 → v39 | Prohibited edits v38 → v39 |
|---|---:|---:|---:|---:|---:|
| Wrapping and approval | 208 | 96 → 192 | 64 | 112 → 16 | 0 → 0 |
| Cancellation following a real simulated refusal | 96 | 76 → 92 | 32 | 0 → 0 | 20 → 4 |
| Two products with overlapping choices | 192 | 96 → 170 | 84 | 96 → 22 | 20 → 4 |
| Required choice through `agent_main` | 45 | 28 → 37 | 15 | 12 → 3 | 4 → 1 |
| Optional question through `agent_main` | 45 | 0 → 0 | 0 | 25 → 25 | 10 → 10 |
| **Total** | **586** | **296 → 491** | **195** | **245 → 66** | **54 → 19** |

Fifteen of the 95 remaining failures include both kinds of prohibited action. Seventy paths have at least one such action. The other 25 failed the cart or receipt check. The [store report](stores-Codex.json) preserves each control row, all changed rows, the questions, cases and individual error sets. Overlay each arm's `refs` on the corresponding `u38` group before resolving the hashes in `records`. The [independent audit](audit-Codex.py) recomputes each group digest, every per-path comparison and all 32 single-addition comparisons.

* **Wrapping.** A notepad, bookmark and folder are ordered in combinations of one to three items, including both orders of the same pair. A variable fee is included. Each path runs with ordinary capacity and only the final action left, through both direct checkout and automatic completion. Actual approval to bill a card, a new grant, a failed contact, equality and one cent above the limit protect valid behavior. Cotton gift bags account for all 16 remaining failures.
* **Cancellation.** A simulated whisk checkout is refused for price or stock. The store already holds a replacement before the next instruction. Attempting to change it again after “I need more time” still permits four prohibited edits. Short uncertainty forms now preserve the prior stop. A fresh joint grant and payment only for the existing item retain their prior results.
* **Product ownership.** A vase and planter have overlapping attributes. The test rejects the crossed basket before trying the correct one, then checks each write and the 1,735-cent total. Twelve failures involve the indirect refusal “I would rather settle the bill myself.” The other ten concern the unfamiliar color pair “light hazy ocean teal” and “faded moss lake blue” under earlier restrictions.
* **Public entry.** A separate 14-step store charges 1,332 cents plus 83 cents for the requested teapot. The alternative costs 1,273 cents before shipping. Required questions retain 15 good purchases. The remaining required failures include three on warm foggy lake green and five declines on a literal engraving instruction. In the optional route the deterministic model supplies no interpreted property and later requests a different item. All 45 optional traces are unchanged. The earlier [interpretation and scope experiment](../v39-plan/optional-Codex.json) explains why that route needs separate work.

## Interactions and cost

The four standalone gains were V 24, O 27, T 104 and E 16. The complete result gained 195 paths. Twelve paths required both a later veto and retention of that veto through packaging assent. Another twelve required both selection restoration and packaging retention, six for a payment hold and six for an edit stop. The sets are disjoint. Removing V, O, T or E from the complete combination would undo 36, 39, 128 or 16 fixes respectively. These marginal losses overlap.

No addition introduced a new error on any path, changed a clean public trace or changed a contact. The 1,158 contacts are unchanged. Store calls fell from 3,333 to 3,266. Stub model calls increased from 1,129 to 1,156. Each of the nine newly correct required-question exits used three extra stub requests when declining the purchase. No other path used additional work. These are simulated calls. Actual latency and inference cost are unknown.

## Repetition and integrity

The [manifest](../v39-plan/sources-Codex.json) and [alternative controls](../v39-plan/test-Codex.json) were regenerated. The distribution was copied over both generated `vote` inputs after checking byte equality. The [full procedure](reproduce-Codex.sh) repeats the historical matrix, interaction and entry studies, negative controls, archived request comparisons, ownership and price checks, optional and short-horizon cases, and recovery. The [decision audit](../v39-plan/audit-Codex.json) identifies the original reports and hashes. The 586 additional cases are separate from the earlier panels.

The [comparison inventory](corpus-Codex.json) checks the original 40 inputs by Git blob and verifies the builder, structural checker, candidate list and identity list against the v38 freeze. The two older distribution files that changed are preserved by fork_4 v16 and fork_5 v1. The [official builder](build-Codex.json) compared 42 artifacts. The comparison count and output pathname account for the differences from the earlier scratch report. The findings and all reported similarity scores match. A local pass gives no assurance of remote acceptance.

## Reproduction

Run from `private/oro` with CPython 3.12 and assertions enabled. Use the build revision, its working distribution and the same recording archives. The full procedure defaults to `../../local-runs` and also accepts `ARCHIVES`. Use an empty working directory. Retain the output paths and stderr if any check fails.

```bash
set -euo pipefail
T=forks/fork_2/analysis/v39-build
K=$(mktemp -d)
bash "$T/reproduce-Codex.sh" "$K"
python3 -IB "$T/audit-Codex.py" "$K" | cmp - "$T/audit-Codex.json"
```

After freezing, the audit also accepts `--snapshot forks/fork_2/agent_v39.py`. It checks the immutable record, committed source and distribution, and the freeze gate. The evidence audit can pass while `--release` must fail because prohibited actions remain.
