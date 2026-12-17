# fork_4 v11 on ridge/hot2 · December 17, 2026

**Accepted. The operator submitted the [frozen v11](../../../forks/fork_4/agent_v11.py) under the new agent name `fork4`.** ORO assigned it version 1. Its UUID is `06b242d0-aa05-7e9b-8000-d78840801a66`. The [receipt](receipt.json) records the authenticated read at 18:45:22 UTC and the public cross-check at 18:45:58 UTC. The [version status](https://api.oroagents.com/v1/public/agent-versions/06b242d0-aa05-7e9b-8000-d78840801a66/status) was `ELIGIBLE`. The [runs](https://api.oroagents.com/v1/public/agent-versions/06b242d0-aa05-7e9b-8000-d78840801a66/runs) and [race 57](https://api.oroagents.com/v1/public/races/76fe747a-0bfe-4a87-8728-af072d23d23b) confirmed the same version.

| Evidence | Observed value in UTC |
|---|---|
| Submitted | 2026-12-17 18:42:18.829037 |
| Included qualifying runs | 0.8667 and 0.7000. Both succeeded with 0 of 453 and 0 of 477 inference requests failed. |
| Qualifying score | 0.7834. Suite 160, threshold 0.55. |
| Selection | Active scored qualifier, discarded false, no elimination, no explicit pin. Racing UUID matched the submitted UUID. |
| Race | 57, qualifying open. No race score at this check. |
| Next submission | 2026-12-18 12:42:12. The earlier cooldown message blocked another upload. |
| Code release | Hidden until 2026-12-22 18:42:18.829037. The service returned no source digest. |

The operator reported the exact size and hash checked by [the upload helper](submit.py). They match the [immutable snapshot](../../../forks/fork_4/agent_v11.json) at commit `84e4b08b0f274b71e7f84118694fc8c52f64e9ee`, 841,425 bytes, SHA-256 `d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4`. The local file was checked separately from the service's acceptance. A byte-for-byte server comparison is pending public release. The later upload attempt stopped at the cooldown before changing a credential or submitting. The helper now prints the latest fork4 version and state before stopping.

## Check without submitting

Run the [read-only SDK query](status.py) from the private repository. It signs two GET requests with the installed SDK and checks the public address. No OpenRouter key is needed. It follows the latest fork4 submission. Use the fixed public version link above for this exact historical submission.

```bash
.venv-oro-cli/bin/python -IB notes/submissions/fork4-v11-ridge-hot2-2026-12-17/status.py
```

The [operator helper](submit.py) remains a manual command for the original workflow. Use `--check-file` for offline verification. Its interactive mode calls the ORO SDK only after the local digest check. It requires separate confirmation for changing the OpenRouter credential and uploading the version. The hidden terminal prompt accepts a [Management API key](https://openrouter.ai/settings/management-keys). The helper passes it directly to the SDK in memory. Confirm registration on Finney SN15 and the [provider settings](https://oroagents.com/docs/miners/inference-providers) first. Do not retry an uncertain upload until checking the latest version.

## Historical coldkey review

The requested and actual wallet were ridge/hot2. The operator decided the upload while comparison work was running. The authenticated read covered hot2. Other addresses and older versions are from [the previous inventory](../fork3-v5-ridge-hot1-2026-12-15/README.md) and [the v21 ledger](../r17-m0-hot2-2026-12-07/README.md). Live provider, registration and cooldown state on other hotkeys were not queried. No wallet files or keys are recorded here.

| Address | History and comparison |
|---|---|
| hot1 | S0 v19 `free`, an empty rejected upload, and fork_3 v0 `me` eliminated in race 54. Include fork_3 v5 as an additional local peer without claiming upload. |
| hot2 | M0 v19 and v21 `win` preceded this independent fork of the public Hero source. The operator used `fork4` for this new line. |
| hot3 | X0 v19 `mind` and v33 `find_goods`. No fork_4 entry in the historical ledger. |

**Recommended with cautions on the measured inventory.** This retrospective judgment concerns overlap only. [Measurements](measurements.json) found no matching function or long paragraph beyond public Hero. Among S/M/X snapshots reachable structural Jaccard was 0.008072 to 0.010733. Across both fork_3 references it reached 0.057679, with 60 shared functions and 85 long paragraphs present in the public source. The [comparison](measure.py) records both containment directions and prompt similarity. Function and paragraph matching covers the whole files. The [freeze check](../../../forks/fork_4/dist/gate-v11.json) covered 406 comparisons and the [build audit](../../../forks/fork_4/analysis/v11-build/out/originality-source.json) found no unexplained peer match. Local checks do not predict platform decisions. The engineering hold on uncorrected payment failures was in effect when the operator chose to submit.
