# kite version 1 · fork_4 v63 on ridge/hot2

On December 20, 2026 the operator submitted [v63](../../../forks/fork_4/agent_v63.py) under the new agent name `kite`. The operator's terminal receipt shows the successful source checksum, the registered hotkey, OpenRouter connected and default, 899,974 bytes, `ACCEPTED`, version `06b280a4-e8c6-7f6b-8000-13890219d62f` and next allowed submission at 2026-12-21 11:03:13 UTC. This supersedes the earlier development-only decision for this upload. No subsequent submission is authorized by this receipt.

The [public status](https://api.oroagents.com/v1/public/agent-versions/06b280a4-e8c6-7f6b-8000-13890219d62f/status) confirmed the same address, version and agent at 17:07 UTC. [Snapshot](status.json) shows suite 160, both qualifying successes, final qualifying score 0.7334 and active qualifier status. No main-race score was available. Code was hidden. The API did not return a source hash. The [immutable local record](../../../forks/fork_4/agent_v63.json) and the successful operator checksum give SHA-256 `b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284`. The [previous fork4 version](../fork4-v11-ridge-hot2-2026-12-17/README.md) remains a separate agent on this hotkey. No key is included here.

## Checks and boundaries

The preceding authenticated listing returned `can_submit=true`, no cooldown, no pin or current race and a connected default provider for hot2. It also listed earlier versions of win and fork4. Hot1 listed free, me versions 1–3 and jasmine versions 1–2. Hot3 listed mind and find_goods. These two hotkeys reported available submission and OpenRouter. The hot4–hot7 listings returned 401, which leaves their status unverified. Historical [empty upload](../hot1-empty-upload-2026-12-07/README.md) and [v51 report](../fork4-v51-2026-12-19/README.md) supply no accepted version. See the [earlier inventory](../fork4-v11-ridge-hot2-2026-12-17/README.md) for prior observations.

The earlier local read-only comparison used the [same feature extraction](../fork4-v11-ridge-hot2-2026-12-17/measure.py) on v63. Input labels are local comparisons. The public listing alone does not establish exact source identity for me v3 or jasmine v2. Both candidate me revisions are included. Each row has zero shared normalized functions or long paragraphs beyond the public Hero baseline. Structural and prompt columns include common ancestry.

| Other hotkey and local file | Structure Jaccard | v63 contained | Peer contained | Prompt Jaccard |
| --- | ---: | ---: | ---: | ---: |
| hot1 free S0 v19 | .00846 | .01116 | .03381 | 0 |
| hot1 me fork_3 v0 | .05465 | .09447 | .11475 | .32523 |
| hot1 me fork_3 v5 | .05488 | .09462 | .11559 | .32752 |
| hot1 fork_3 v6 | .05451 | .09478 | .11369 | .32632 |
| hot1 fork_3 v7 | .05441 | .09483 | .11320 | .32440 |
| hot1 jasmine fork_5 v14 | .27929 | .40607 | .47217 | .71775 |
| hot1 jasmine fork_5 v33 | .26493 | .40397 | .43495 | .69805 |
| hot3 mind X0 v19 | .01054 | .01513 | .02907 | 0 |
| hot3 find_goods X0 v33 | .01145 | .01854 | .02907 | .00005 |

The recommendation was to continue on ridge/hot2. The operator retained that key and chose kite. Caveats include shared prompt material, incomplete remote visibility and unknown platform thresholds. The [v63 build evidence](../../../forks/fork_4/analysis/v63-build/README.md) remains a historical record of the checks before submission. No new upload, credential change or paid experiment was performed to verify this receipt.
