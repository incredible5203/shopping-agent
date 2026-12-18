# fork_2 v48 on emerald/hot2 as train v7 · 18 December 2026

**ORO accepted the upload and reported a qualifying score of 90.00%.** At 18:59:18 UTC the [public status](https://api.oroagents.com/v1/public/agent-versions/06b2581b-2712-789e-8000-bb6dcbe84f08/status) showed `ELIGIBLE`, two required successes, qualifying closed and `is_active_qualifier=true`. The race score was still empty. The [receipt](receipt.json) preserves the operator's CLI result, public observations and local comparisons.

| Field | Recorded value |
|---|---|
| Proposed and final choice | The operator retained `emerald/hot2` and `train` on the same line |
| Public hotkey | `5G1ZDXquWM4VQrR6MWeP7a23YP5QZJyxoj7mzBJ2oZo7UfUB` |
| ORO version | `train` v7, `06b2581b-2712-789e-8000-bb6dcbe84f08` |
| Submitted | 2026-12-18 18:55:46.621154 UTC, `ACCEPTED` |
| Inference | OpenRouter connected and default |
| Next submission time per CLI | 2026-12-19 12:55:48 UTC, 13:55:48 in Berlin |
| Source visibility at the check | `HIDDEN`, scheduled availability 2026-12-23 18:55:46.621154 UTC |

## Qualifying on suite 160

Both [validator runs](https://api.oroagents.com/v1/public/agent-versions/06b2581b-2712-789e-8000-bb6dcbe84f08/runs) succeeded and counted. Each completed 30 tasks and returned a backend-verified mean reward of 0.9000. The service reported one failed inference request out of 928. Reported sandbox inference costs total USD 0.81472108.

| Completion time (UTC) | Score | Failed requests / total | Sandbox cost (USD) |
|---|---:|---:|---:|
| 18:58:14 | 90.00% | 0 / 469 | 0.418999845 |
| 18:58:56 | 90.00% | 1 / 459 | 0.395721235 |

## Artifact and release decision

The operator checked 899,352 bytes and SHA-256 `b15e15937a5d6d3e62be1c6d6b283745cb9dc84a1a9922485e65cda5a60a5f86` before upload. The [local file](../../../forks/fork_2/agent_v48.py) matches the [manifest](../../../forks/fork_2/agent_v48.json) and freeze commit `e92297773`. The public status identifies the version, name and hotkey but supplies no source digest.

The operator chose to submit after the [local evaluation](../../../forks/fork_2/analysis/v48-build/README.md) advised holding release. Of 924 scripted histories, 96 included an unauthorized simulated payment, including 24 with a forbidden cart edit. A further 24 missed an order. Qualifying results do not resolve those test failures.

## Historical emerald inventory

The [earlier inventory](../fork2-v18-hotkey-check-2026-12-14/README.md) records `cruz` on hot1 (fork_1 v0 and v8, VENUS v10) and `train` on hot2 (fork_2 v0, v8, v13 and v17, Sasu v8). The [v18 receipt](../fork2-v18-emerald-hot2-2026-12-14/README.md) identifies `train` v5. The operator reported a static rejection for fork_2 v23. This record leaves the local mapping of `train` v6 open.

The following retrospective measurements use [build_fork.features](../../../forks/fork_1/build_fork.py) and [team_check.paragraphs](../../../forks/fork_1/analysis/tools/team_check.py) on the full files. Containment divides the shared structure count by each file's count. The three files name the same Haiku, Sonnet and GPT fallback models. The [freeze checks](../../../forks/fork_2/analysis/v48-build/gates-Codex.json) also record the team comparison against a public inventory of 354 agents.

| Other hotkey file | Structure Jaccard | Containment in v48 / other file | Prompt Jaccard | Identical normalized functions | Shared long paragraphs |
|---|---:|---:|---:|---:|---:|
| hot1 fork_1 v0 | 0.003610 | 0.003883 / 0.048829 | 0.007576 | 0 | 0 |
| hot1 fork_1 v8 | 0.006249 | 0.007325 / 0.040793 | 0.006119 | 0 | 0 |

No separate wallet recommendation was issued. This review used the operator's receipt, local records and public reads. It did not check a live authenticated inventory, pre-upload registration or `can_submit`, change credentials, pin a version or upload again.
