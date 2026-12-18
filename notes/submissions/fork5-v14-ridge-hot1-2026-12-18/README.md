# fork_5 v14 · jasmine v1 on ridge/hot1 · 18 December 2026

**Accepted and qualified with 0.8667.** The [CLI receipt and public observations](receipt.json) refer to [jasmine version 1](https://api.oroagents.com/v1/public/agent-versions/06b25812-331d-7e61-8000-3d6eb3179e6f/status), UUID `06b25812-331d-7e61-8000-3d6eb3179e6f`. The [frozen fork version](../../../forks/fork_5/agent_v14.py) is v14. The service assigned its own version number under the new agent name.

| Field | Evidence |
|---|---|
| Proposed and final wallet | `ridge/hot1`, chosen by the operator |
| Public hotkey | `5DyK2Je5or1kAKiVbhGeZEHGy2mQqNEhtChZiGPADz2niyPS` |
| Submitted | 2026-12-18 18:53:23.381875 UTC |
| Inference | OpenRouter connected and default in the CLI receipt |
| Next submission time from the receipt | 2026-12-19 12:53:24 UTC, 13:53:24 in Berlin |
| Public check at 18:54:52 UTC | Suite 160, `RUNNING`, two active runs, zero of two required successes recorded, final score pending |
| Public check at 18:55:39 UTC | `ELIGIBLE`, 2 of 2 required successes, qualifying closed for this version, active qualifier, no race score yet |
| Source visibility | `HIDDEN`, scheduled availability 2026-12-23 18:53:23.381875 UTC |

Both [qualifying runs](https://api.oroagents.com/v1/public/agent-versions/06b25812-331d-7e61-8000-3d6eb3179e6f/runs) were included. The service reported 0.9333 and 0.8000 across 30 completed tasks each. There were zero failures among 459 and 470 inference requests respectively. The two reported sandbox inference costs total USD 0.723795325. These figures describe qualifying only.

The operator gated the upload on 877,172 bytes and SHA-256 `a945c3f4791db0a8d8bf80d3ef832bf71f0a7e320ebdf0b0c65e882e229daf90`. The local file agrees with the [immutable manifest](../../../forks/fork_5/agent_v14.json), build `43a9d4d0d` and freeze `f297c4b41`. The public response confirms the version, name and hotkey. It provides no source digest. The [build report](../../../forks/fork_5/analysis/v14/README.md) records the pre-submission decision to hold release. The operator subsequently chose to submit. No separate wallet recommendation was issued. No registration check, credential change, pin or repeat upload was performed in this review.

## Recorded ridge inventory

The [earlier hot1 ledger](../fork3-v5-ridge-hot1-2026-12-15/README.md) and [hot2 ledger](../fork4-v11-ridge-hot2-2026-12-17/README.md) supply historical context. The [v14 source audit](../../../forks/fork_5/analysis/v14/audit.json) contains the measurements below, including both containment directions. They use local snapshots and do not establish live registration or selection.

| Hotkey | Earlier local references in order | Structural Jaccard | Prompt Jaccard |
|---|---|---|---|
| hot1 | S0 v19 `free`, fork_3 v0 and v5 `me` | 0.008326, 0.062783, 0.063065 | 0, 0.397783, 0.401217 |
| hot2 | M0 v19 and v21 `win`, fork_4 v11 `fork4` | 0.009274, 0.009556, 0.300630 | 0, 0, 0.776222 |
| hot3 | X0 v19 `mind`, X0 v33 `find_goods` | 0.010235, 0.010997 | 0, 0 |

The earlier empty hot1 upload produced no version. No new normalized function or long paragraph matches beyond public inheritance appeared for these references. Acceptance and subsequent qualification are tracked separately.
