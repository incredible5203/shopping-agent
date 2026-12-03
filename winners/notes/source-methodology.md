# Source methodology and limits

The requested research lives in `private/oro/winners`; miner development remains in `private/oro`. `public/oro` supplies read-only reference code and Git history. Collection uses public ORO endpoints and publicly released agent artifacts, without miner credentials or access to hidden race packs.

**Correction to the original archive's “raw winner” terminology:** the history API's `winner_agent_version_id` is the recorded/incumbent leader and can reflect pooled standings. It is not necessarily the maximum single-race score. Released details for all **227 completed races** show that the recorded leader is among the raw-score maxima in **113 races** and differs in **114**. The immutable original snapshots retain their original meaning; use the [functional classification and corrected identities](competition-strategy-taxonomy-ko.md), [per-race evidence index](competition-functional-index-ko.md), and [machine-readable taxonomy](../research/strategy-taxonomy.json) for the distinction.

The corrected set contains **277 distinct tied raw-top versions**: 122 already in the original archive, 152 additionally downloaded, and 3 unreleased. The original 181 files plus 152 additional files preserve **333 source versions** in total. The [raw-leader source manifest](../research/raw-leader-source-manifest.json) records every identity, source hash or release limitation; an unreleased file is not replaced with another version.

## Primary evidence

| Evidence | Source and local record | Purpose |
| --- | --- | --- |
| API contract | `https://api.oroagents.com/openapi.json`, [saved schema](../raw/openapi.json) | Verify route names, public shapes, and artifact request format. |
| Suite catalog | `GET /v1/public/suites`, [snapshot](../raw/suites.json) | Preserve explicit execution discriminators, benchmark labels, and safe environment versions. |
| Public task rosters | `GET /v1/public/suites/{id}/problems`, `raw/suite-{id}-problems.json` for all fourteen exposed suites | Observe qualifying categories and family counts, including TF8 composed and current world tasks. |
| Complete exposed race history | `GET /v1/public/races/history?limit=100&offset=N`, [first page](../raw/races-history.json), [100](../raw/races-history-100.json), [200](../raw/races-history-200.json) | Enumerate competitions, cancellations and original recorded-winner fields; these fields do not select raw-score maxima. |
| Released race standings | `GET /v1/public/races/{race_id}`, all 227 responses in `research/race-details/`; joined [taxonomy](../research/strategy-taxonomy.json) | Find the maximum exposed non-discarded `race_score`, retaining all ties separately from the history winner. |
| Released task-family results | `GET /v1/public/agent-versions/{id}/problems?race_id={race_id}`, `research/race-progress/` and `research/raw-leader-progress/` | Classify actual exposed race families and inspect selected candidates' measured family rewards without inferring hidden request text. |
| Current leader | `GET /v1/public/top`, [snapshot](../raw/top.json) | Identify the emissions leader and its Overall score independently of a race's raw winner. |
| Leader events | `GET /v1/public/top/history`, [snapshot](../raw/top-history.json) | Retain early leaders and promotions absent from race-winner history. |
| Current race | `GET /v1/public/races/current`, [snapshot](../raw/current-race.json) | Identify current phase without declaring an unfinished race won. |
| Agent identity | `GET /v1/public/agent-versions/{id}`, per-version `metadata.json` | Record agent name/version, miner identity, release timing, and competition associations. |
| Released source | `POST /v1/public/artifacts/download-url` with `artifact_type: AGENT_CODE` and `agent_version_id` | Obtain a public, temporary artifact URL; preserve original source bytes under `agents/{id}/agent.py`. |
| Evaluation semantics | [Architecture](https://oroagents.com/docs/architecture), [ORO Bench](https://oroagents.com/docs/oro-bench), [official changelog](https://oroagents.com/docs/resources/changelog), [local guide](../../../../public/oro/docs/miner-guide.md) | Explain eras, scoring, visibility, tools, and current failure categories. |
| Historical taxonomy | Immutable commits in [competition types](competition-types.md) | Reconstruct the legacy Product/Shop/Voucher examples and early TF1–TF7 names without replacing the current checkout. |

## Collection and provenance

[The original downloader](../fetch_winners.py) paginates history, verifies the returned count and unique race IDs, unions recorded-winner versions with top-history versions, and archives one source file per version. Repeated leader appearances refer to that version instead of producing misleading duplicate implementations. Per-agent metadata retains the original event associations, download outcome, byte length, SHA-256, and observation timestamp. The original manifest joins those captured history, suite, leader-event and agent records; it is not an exhaustive raw-top source manifest. Additional released raw-top sources are preserved separately under `research/raw-leaders/` and reconciled in the [raw-leader source manifest](../research/raw-leader-source-manifest.json).

Sources are downloaded as data. The collection procedure does not import or execute a competitor's agent. Signed artifact URLs are deliberately not persisted: they expire, can contain access tokens, and add no durable identity beyond the public request and source hash. Public endpoint failures and release restrictions are recorded rather than bypassed.

Collection is a snapshot, not an atomic server transaction. Existing snapshots are reused by default; `--refresh` fetches current state. Preserve a dated copy before refreshing if historical provenance matters. The upstream `top.computed_at` identifies a ranking calculation, while `recorded_at_utc` and collection timestamps identify local observations. They are not interchangeable. Some API timestamps omit an offset; retain their exact strings and make the UTC interpretation explicit when presenting converted times.

The three captured history pages total 232 distinct records, of which 227 are complete and five are cancelled. Cancelled rows occur after completed rows in the response even when their dates are later. Sort on the appropriate explicit timestamp. Race numbers restart across suites, so neither `race_number` nor a display label alone is a global key.

## Definitions used in the notes

- **Competition/race:** one public `race_id`. A completed race may name a recorded winning `agent_version_id`; an unfinished or cancelled race is not assigned a winner by this analysis.
- **Recorded/API winner:** the version named by the history row's `winner_agent_version_id`, preserved exactly as captured. This can be an incumbent or pooled leader and does not establish a raw-score victory or a new code update.
- **Raw-score leader/raw top:** every non-discarded version tied at the maximum exposed `race_score` in that race's released detail response. This is a separate, explicitly computed result; it is not inferred from `race_rank=1`, the history winner, a qualifying score or a pooled score. Later re-queries are separate evidence and do not overwrite the original snapshot.
- **Top/emissions leader:** the agent identified by `/top` or a historical top event. Since pooled scoring launched, this is a separate distinction from raw race victory.
- **Winner source version:** exact submitted source for one `agent_version_id`. Agent name and miner hotkey are useful metadata but are not source identities.
- **Benchmark/suite:** the exposed qualifying suite and its execution metadata. Benchmark numbers may span suite IDs; the API's `execution_kind` is authoritative for distinguishing current generated execution from legacy ShoppingBench.
- **Task family:** a capability or composition label such as retrieval recall, recovery, composed, or world; it is not a product domain and is not guaranteed to remain a current dispatch key. Older seven-family documentation is incomplete for the later TF8 composed rosters.
- **Store profile:** an evidence-based description of the current task's observed products and tools. Product-domain routes are development choices, not official race categories.
- **Weakness:** a concrete code path that can fail under a stated condition. Static inspection supports a failure mechanism, not a measured frequency or a claim that the winner failed that specific hidden task.

## Coverage limits and interpretation

The inventory is exhaustive for the returned public history pages, not for unexposed internal competitions, deleted records, or every historical submission. Suite IDs 1 and 2 expose leader events but no race rows in this snapshot. Several later suites are listed without returned race records; their existence is not evidence of additional completed competitions.

Race results, generated episode detail, and code can be withheld until release. A missing artifact remains an availability limitation; it cannot be replaced with a similarly named agent. Source hashes verify the bytes archived locally, not the authenticity of unavailable historical storage or a future re-download. No hidden task, private verifier state, or internal storage key is inferred from this collection.

Historical and current scores use different contracts. Legacy ShoppingBench category scoring, early family rewards, current binary task scores, qualifying scores, raw race scores, and pooled Overall scores must not be put on one undifferentiated scale. Current online documentation can also describe a newer system than an archived race; historical commits and event metadata resolve that mismatch.

Research findings should distinguish code facts, conditional failure mechanisms, and evaluation evidence. Use exact source paths and symbols or line references for actionable findings; use released trajectories when available to establish an observed failure. Do not claim a static review establishes hidden grader internals or benchmark success rates. Downloading and analyzing public winners provides research evidence; future miner implementations should be independently designed and evaluated.
