# fork_4 v74 · Check an offer and the buyer's revised choice on the public interface

December 21, 2026 · [Decision](../../update-plan-agent-v74-2026-12-21.md) · [Control](../../agent_v73.json) · [Replay](replay.md) · [Verified manifest](out/verified.json) · [Archive](../../agent_v74.json)

**Local freeze. Hold release.** A public opening can include an explicit false completion flag. The older selection check discarded that opening, so both a false product description and an objection could pass through the same gap. The new path checks the supported one-row case, including later buyer messages. It leaves the money and delivery conditions on their prior path.

| Input | Git revision | Bytes | SHA-256 or scope |
| --- | --- | ---: | --- |
| Frozen v73 | `5fd4420f1de4c82d520db76c185463fad4d1870d` | 899,977 | `c630a386f5f8aea2e03c7e647987e4e3f88933bb8a541a2b014a54d0f424b730` |
| [Decision](../v74-plan/out/verified.json) | `19e0d3bf633d4636f12b3200d4af9d8bb9b6da93` | 899,871 | AB selected from ten variants |
| Working source | `f2d1885c474b238e38412e8662b6c9cb1ffbef7f` | 899,871 | `7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9` |

## Implementation

- [CartGate.single_duty](../../agent_v74.py#L9338) extracts the ordered expression used by [simple_sale](../../agent_v74.py#L9470) and [grants](../../agent_v74.py#L9671). It checks one duty, its message count and reply requirement, the order instruction and the single unit in one line. The callers retain their own question, quote, time, prior action, options and message checks. The expression can return a match or false-like value on the way to the final conjunction. Preserve short circuiting. This saves 155 bytes.
- [HrCore.display_row](../../agent_v74.py#L16472) opts into the existing [simple_view](../../agent_v74.py#L9454) option only here. False must be the Boolean value. Binding, opening, identity, product, tool, process and request checks remain. [check_duties](../../agent_v74.py#L16513) can now inspect proposed descriptions. [Runtime.act](../../agent_v74.py#L2354) can bind a current reply to the matching item and quote. A follow-up still needs the preceding subject and the same SKU, title, color, price and currency.
- [HrCore.deferred_offer](../../agent_v74.py#L16429) handles the existing explicit delays, rejections and changed preferences, then stops the public path before the price and delivery writers. Selection evidence grants no new payment permission. Cancellation, actual order authorization, message limits and the product ranking code remain separate. Together the two edits cost 49 bytes. There are 128 usable bytes. The exact source reconstruction adds one class method, changes four and retains every module function.

## Evidence on working source and distribution

| Measurement | Result |
| --- | --- |
| [Public controller](../v74-plan/out/live74.json) | Scripted public entry, 60 finished per arm. Correct 21 → 48, supported purchases 18 → 18, unsupported purchases 39 → 12, false descriptions 9 → 0. Simulated model calls 576 → 567 and contacts 90 → 81. False descriptions and wrong purchases overlap. |
| [Real edit attempts inside the fixture](../v74-plan/out/renew74.json) and [choice panels](../v74-plan/out/display74.json) | 40 → 72 of 96, 65 → 69 of 128 and 87 → 111 of 172. No loss among previously correct rows. Permission remains 19/24. |
| [Historical results](out/integrated-source.json) | 540 individual histories from 18 worlds, with 331 correct orders, 88 correct declines, 115 missed orders and six unfinished. All 163 matched groups give the same verdict. These histories exercise fixed proposals and recovery. |
| [Inventory](out/origin-source.json), [distribution](out/origin-distribution.json), [builder](out/gate.json) and [archive gate](../../dist/gate-v74.json) | 208 inventory comparisons and 193 distinct peer hashes per file, zero unexplained unique matches. Independent shared builder passes use the committed source, then the committed distribution and lab. |
| [Source jobs](out/jobs-source.json) and [distribution jobs](out/jobs-distribution.json) | 191 per file. 146 jobs account for 18,328 counted observations. Among 180 retained results, 34 are rebuilt from pinned evidence. Also check 45 controls and 68 earlier panels on each file. |
| [Matched panels](out/verified.json), [execution trace](out/reachability.json) and [formulas](out/formula.json) | 1,692 matched and 1,185 supplemental records per file. In 13 traces, 182 locations on seven statements shift by the counted insertions. All 2,319 formula observations agree. |
| [Financial records](out/verified.json) | 16 overlapping groups with 2,232 records including 216 warnings, 112 funds, 104 ledger and four groups of 48 ordinal cases. The 6,912 grammar facts agree. The warning fixture still reports 180 repeat attempts. |
| [Decision replay](out/paired.json) and [prior controls](out/inherited.json) | Twenty checks on each physical file. The 72 paraphrase and merchant combinations retain 36 supported resolutions, nine unsupported attempts, zero wrong-step actions and 873 simulated calls. Choice and cancellation controls agree. |
| [Loaded timing](out/clock-busy.json) and [repeat](out/clock-repeat.json) | In two series of twelve pairs, maximum median increase across files was 8.78 ms wall and 0.49 ms CPU, below the 20 ms review threshold. |

## Newly measured limits

- [Product dialogue](voice.md) on 87 separate episodes retains all 27 supported orders. Modal pauses, condition handling, unfamiliar terms and mixed openings still lead to 57 unsupported purchases. Three direct pauses improve.
- [First authorization and delivery](pay.md) find 15 out-of-scope first purchases and six missed grants in 48 episodes. Nine of 15 separate payment continuations send an unsupported repeat. Both findings survive v73 to v74.
- [Basket recovery](rank.md) varies the loop allowance and tests conflicting aliases. Eight successes can depend on the response policy and on the end routine. A reminder can produce a purchase with incompatible evidence.

Every measurement here is local. The panels overlap, and most use controlled tool replies and model proposals. They cannot establish a qualifying threshold, a main-race score, real charges or broad safety. No paid evaluation, submission or release.
