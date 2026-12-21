# kite · fork_4 v83 accepted on ridge/hot2

December 21, 2026 · [Frozen candidate](../../../forks/fork_4/agent_v83.py) · [Local record](../../../forks/fork_4/agent_v83.json) · [Build](../../../forks/fork_4/analysis/v83-build/README.md) · [Previous accepted kite](../fork4-v63-ridge-hot2-2026-12-20/README.md)

## Operator receipt and qualification

The operator's terminal shows `agent_v83.py`, 899,994 bytes, the checksum below, `OK` and `ACCEPTED` for `06b296a7-bc62-7945-8000-11cf566ad291`. The accompanying message says v82. The archived v82 is 899,999 bytes and starts with digest `c51293bc`. The visible command and verified bytes identify v83. The authenticated version listing contains kite v1 and v2. The status endpoint confirms the account and version ID and supplies no independent source digest.

| UTC on December 21 | Verified state |
| --- | --- |
| 18:05:47 | Server submission time for kite v2. |
| [18:07:58](status-initial.json) | RUNNING, one success of two required and one active. |
| [18:14:03](status.json) | ELIGIBLE, two successes of two, qualification closed, final score 0.7834. Active qualifier true. The racing version ID equals this receipt. The selected ID was null. |

These are read-only snapshots. The qualification result gives no per-task attribution or main-race score. The operator submitted the file. The review made no change to the account, credentials or selection. The frozen build record describes its earlier local state.

## Before the operator upload

**Recommended with cautions.** Continue the existing kite line on ridge/hot2. This was the working assumption for the requested commands, based on the earlier operator receipt. The operator decides the upload. The preflight ended before the operator submitted the file.

| Check | Observation |
| --- | --- |
| Candidate | 899,994 bytes · SHA-256 `36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6` |
| Local CLI | oro-sdk 7.0.2. The submit command takes a wallet name, hotkey, agent name and Python file. Use the numbered archive and verify its exact bytes immediately before submission. |
| Account | ridge/hot2 · `5GCZtgPaFQCm5LEcztA9kpDzprqv5n1Bpe2dPhadkMEHqRB7` |
| Read-only check | At 17:38 UTC and again at 18:04 UTC after the freeze the authenticated listing returned `can_submit=true`, no cooldown, no selected pin or racing version. OpenRouter was connected and default. This is a snapshot. Recheck availability if delayed. |
| Existing versions | kite v1 `06b280a4-e8c6-7f6b-8000-13890219d62f` is the recorded fork_4 v63. fork4 v1 is the earlier [v11](../fork4-v11-ridge-hot2-2026-12-17/README.md). win has two earlier revisions. A new accepted kite version number will be assigned by the service. |

## Other hotkeys and limitations

The [authenticated inventory](inventory.json) contains the public addresses, version identifiers, provider status and cooldown fields returned by the installed SDK. It was read with list_miner_agents, list_agent_versions and list_inference_auth. No keys are included. These listings do not establish current chain registration, code availability dates, full source identity or a new main-race score. The public-address files agreed with the SDK. Neither hot1 nor hot3 listed kite or fork4. Hot4 through hot7 returned HTTP 401 on the listing, leaving their histories and provider states unknown. That response cannot establish whether a hotkey is registered. See the [earlier empty attempt](../hot1-empty-upload-2026-12-07/README.md) and [v51 report](../fork4-v51-2026-12-19/README.md) for attempts without an accepted version.

| Local comparison | Structure Jaccard | Candidate contained | Peer contained | Prompt Jaccard |
| --- | ---: | ---: | ---: | ---: |
| hot1-S0v19 (free) | 0.008522 | 0.011232 | 0.034122 | 0.000000 |
| hot2-M0v19 | 0.009676 | 0.013054 | 0.036046 | 0.000067 |
| hot3-X0v19 (mind) | 0.010513 | 0.015079 | 0.033558 | 0.000000 |
| hot2-M0v21 | 0.010109 | 0.014074 | 0.034642 | 0.000063 |
| hot3-X0v33 (find_goods) | 0.011409 | 0.018459 | 0.029004 | 0.000054 |
| hot1 fork_3 v0 | 0.054535 | 0.094199 | 0.114666 | 0.323541 |
| hot1 fork_3 v5 | 0.054779 | 0.094353 | 0.115517 | 0.325815 |
| hot1 fork_3 v6 | 0.054422 | 0.094550 | 0.113657 | 0.324620 |
| hot1 fork_3 v7 | 0.054318 | 0.094588 | 0.113149 | 0.322726 |
| hot1 fork_5 v14 | 0.278632 | 0.404914 | 0.471853 | 0.713098 |
| hot1 fork_5 v33 | 0.264344 | 0.402837 | 0.434677 | 0.693646 |
| hot1 fork_5 v45 | 0.261441 | 0.402414 | 0.427360 | 0.671841 |

[Raw local measurements](comparison.json) use the [earlier reachability and fingerprint routines](../fork4-v11-ridge-hot2-2026-12-17/measure.py), with the source set to the hash above. The five historical team snapshots are supplemented by fork_3 v0, v5, v6 and v7 and fork_5 v14, v33 and [v45](../fork5-v45-ridge-hot1-2026-12-20/README.md). The mapping of some me and jasmine versions to held files is uncertain. Use these candidate files as references where the remote digest is unknown.

Every row has zero additional identical normalized functions and zero additional shared long prompt paragraphs beyond the original [public Hero](../../../forks/fork_4/agent_v0.py) baseline. Structure, containment and prompt measurements include inherited material. In particular, similar inherited prompt language remains visible on the jasmine comparisons. The [wider team inventory](../../../forks/fork_4/analysis/v83-build/out/origin-source.json) and [independent build check](../../../forks/fork_4/dist/gate-v83.json) cover other local peers. No local threshold guarantees service acceptance. The v83 work did not alter model choice or prompts. No proof of a new qualifying or main-race result exists.
