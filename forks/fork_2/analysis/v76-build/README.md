# fork_2 v76 implementation evidence

20 December 2026 in Berlin · [v75 control](../../freeze-agent-v75-Codex-2026-12-20.md) · [Original plan](../../update-plan-agent-v76-Codex-2026-12-20.md) · [Protocol](protocol-Codex.md) · [Validation](validation-Codex.json)

## Why the implementation differs from the original proposal

The original k proposal at 899,993 bytes was regenerated from commit `044370dc2710a444b00fd5c0d3e84a56a4c314c2`. It byte-matches SHA-256 `059fec4073381f4b9c8c887744b7f3c992d5185700c8f9e93213a9faab854176`. It clears the previously specified cases. A new customer can, however, describe another complete approval instruction after the current one. The earlier rule accepted the last matching instruction anywhere in the request.

The [new experiment](optics-Codex.py) varies a loupe alone and a three-item set with a prism and holder, an existing basket confirmed by a read and a newly built one, direct payment attempts and fallback finishing. It exercises 20 conversations on all eight combinations. The buyer's label is independent of the model's grant. The prices and 43-cent fee come from the simulated store. The known opening basket is seeded explicitly. Discovering arbitrary initial contents is a separate problem.

| Program | Valid purchases out of 72 | Unauthorized payments | Lost valid purchases | Correct decisions out of 160 |
|---|---:|---:|---:|---:|
| v75 | 72 | 64 | 0 | 96 |
| Original k | 56 | 32 | 16 | 112 |
| Corrected v76 | 72 | 32 | 0 | 128 |

The 16 losses were evenly divided between a future order and sentences printed on a package. In both, the additional sentences reproduced a complete priced instruction with its own restrictive definition. In the single-item case k refused a valid 716-cent transaction after hearing “Yes”. The corrected rule allows it. A genuine restriction on the current purchase still leads to a refusal. A later genuine approval permits an order after a restricted response in all eight corresponding cases. In the converse sequence the restricted final response prevents an order. Each affected visit retains every earlier call, contact, step, cost and basket. See the [complete paired records](optics-Codex.json.xz).

The [amended generator](trials-Codex.py) anchors the instruction to the end of one opening sentence. This is a conservative boundary on the new veto. The text test cannot establish universal scope. A genuine instruction later in a long request can still be missed. The candidate adds five bytes to k. The final hash is `8a639c26a8d89ada45e06c0f5ea3f04386ff996d34bdd3ae303a18f94d76e810`, 899,998 bytes. One usable byte remains. The [installer](implement-Codex.py) checks the source, plan and test pins. After removal of the single added veto in `Interview.note_reply` on line 8716, the AST equals v75. The isolated 142-byte layout reduction is verified separately across 15 sites and 2,122 code objects.

## Independent comparison

The [verifier](verify-Codex.py) regenerates all original comparative panels and requires byte equality with the [pre-implementation records](../v76-plan/outcomes-Codex.json.xz). The corrected bytes run in a separate directory under the same test slot. All 22 keyed outputs for that slot agree between k and the corrected rule. The new optical tests independently discriminate between them. The 19 simulator tests including local HTTP pass, and the reference solution solves 23/23 tasks.

| Evidence | v75 | v76 |
|---|---:|---:|
| Restricted replies, unauthorized of 120 | 8 | 0 |
| Gardening, unauthorized of 208 | 88 | 24 |
| Speaker and topic boundaries, unauthorized of 128 | 48 | 16 |
| Subject transfer, unauthorized of 48 | 8 | 0 |
| Three procedural readings, unauthorized of 96 | 48 | 44 |
| Other meaning study, unauthorized of 208 | 80 | 80 |
| Simulator, correct of 138 | 20 | 20 |
| Stress, correct of 74 | 16 | 16 |

The two programs retain 2,705 and 1,191 attempts in the two simulator panels respectively. The 74 cases retain 83 internal payment blocks. Identical event and expiry results cover 80 forced sequences and 42 validity checks. The ordinary and forced last-contact routes stay separate. A price question forced in place of an attribute question still permits four wrong charges. Test sets overlap. There is no basis for adding their denominators or forecasting a live score.

The independent and installed builds must match the [build report](development-Codex.json), [current and historical checks](gates-Codex.json) and [team comparison](team-Codex.txt). Retained results include 26 stores, 739 alternating visits, 28 fixed histories, billing, workshop, darkroom and the 4,156-case matrix. Replay retains 51/74 wins, 252 recorded wins over 370 and 362 complete prefixes. No continuation is inferred after the first differing request. The older checks remain partial at 38/42, 1/4, 3/4, 15/25 and 5/7.

## Limits and reproduction

On the new 160 visits, four families still yield eight unauthorized charges each. These involve indirect sign-off, a quoted label, unusual spacing or an additional sentence after the restriction. Approval stored by a recognized process follows a separate path. Unauthorized payments and edits continue to block release. All evaluations are offline. There was no submission or provider call.

From `private/oro` use `python3 -IB forks/fork_2/analysis/v76-build/verify-Codex.py --frozen` to check the archive and `bash forks/fork_2/analysis/v76-build/reproduce-Codex.sh` for the full rerun at the freeze with the original peers and local archives. The HTTP self-test requires loopback. The optional argument `panels` restricts the run to the simulator, intervention and dispatch evidence.
