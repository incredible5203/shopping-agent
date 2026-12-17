# Independent v30 code and reachability check

December 17, 2026 · [Protocol](structure-protocol-Codex.md) · [Structural results](structure-Codex.json) · [Entry traces](structure-entry-Codex.json) · [Archived choices](structure-history-Codex.json)

**Result.** Both installed files match the planned SHA-256 `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647`. They decode as strict UTF-8. At 896,335 bytes the increase is 414 bytes, with 3,664 further bytes possible below the strict limit. Frozen v29 still matches `d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014`.

## Code isolation

The [independent comparison](structure-Codex.py) uses the existing code-object fingerprint routine and separately checks the syntax edits. It imports no candidate generator. Reversing the three local statements, four uses of the token variable and one no-op branch in memory reconstructed the v29 syntax tree exactly. The prior 7,215 string occurrences are all present. Only `hold`, `stop` and the new recognition pattern were added. All 443 formatted strings, 11 import statements, 1,281 class and function signatures, and five calls to the two modified methods are unchanged. The source-level call graph still has `Interview.send` as the caller of `note_reply`, and `Runtime.act`, `Interview.interview`, `Ending.finish` and `Ending.order_proven` as callers of `offer_choices`.

Of 2,089 original compiled objects, 2,085 matched including their instructions, exception tables, constant content and binding metadata. Only the two selected methods and the topic generator and rank function under `Interview.offer_choices` changed. Nested code is compared separately by qualified name and occurrence. Source path and line positions are ignored. No object was added or removed. The negative controls detected an empty-pool rule extended to singletons, a modified model prompt and an earlier checkout-refresh cutoff.

## Reachability and physical outcomes

The [scripted store test](structure-entry-Codex.py) calls the actual `agent_main` in each artifact. It supplies simulated tool responses, model outputs and one customer response. It leaves the agent's question generation and methods intact. Python line tracing records the active call chain back to the entry point, including both modified nested objects. The scripted shop supplies a search page and a shape answer identifying its price and stock fields. A preliminary empty shape answer left price evidence unavailable and produced declines even on the ordinary choice controls. That fixture could exercise the empty-pool return but could not establish reachability of the positive branch.

| Script | v29 charge in simulated cents | v30 charge | Physical outcome on v30 |
|---|---:|---:|---|
| Ordinary purchase | 1,100 | 1,100 | One brown cardigan |
| Prepare the cart only | 1,100 | 0 | Same item prepared, checkout replaced by refusal |
| Required color choice | 1,100 | 1,100 | Selected brown cardigan |
| Required color choice in a two-product order | 2,001 | 2,001 | Brown cardigan and hoodie |
| Unavailable silk variant | 0 | 0 | Empty cart and decline |

In the preparation scenario the agent itself asked for color or material. The shopper's complete response was “No changes.” The preserved hold prevented checkout with the same five shop actions and eleven simulated model calls. The four other scenarios retained their complete calls, questions, receipts and model action sequences. The two-product script deliberately proposes setting the same absolute cardigan quantity twice, as recorded on both versions. These are execution witnesses. They cannot establish general payment safety.

The [strict historical check](structure-history-Codex.py) separately uses the established `Loom.run` replay adapter on all nine v29 cases observed to enter the choice step. It matches 239 original model requests and 308 shop actions, including the same four credited outcomes. Of the 85 observed steps, 55 initialized tokens for multiple items, 19 initialized them after a nonempty single-item pool and 11 single-item steps needed no computation. The early refusal returned on 31 empty pools across both group sizes. The topic generator needed a dedicated scripted case to demonstrate execution. This history and the wider replay overlap. No provider requests were made.

## Reproduction

Run in `private/oro` with CPython 3.12 and assertions enabled on the v30 build checkout. The final command needs the local v29 archive.

```bash
set -euo pipefail
D=forks/fork_2/analysis/v30-build
N=../../local-runs/fork2-v29-2026-12-17/paid
python3 -IB "$D/structure-Codex.py" | cmp - "$D/structure-Codex.json"
python3 -IB "$D/structure-entry-Codex.py" | cmp - "$D/structure-entry-Codex.json"
python3 -IB "$D/structure-history-Codex.py" "$N" | cmp - "$D/structure-history-Codex.json"
```
