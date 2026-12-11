# fork_2 v8 on emerald/hot2: accepted and eligible (December 11, 2026)

The [ledger](ledger.json) holds the receipt, the staging facts, the server status and the pin decision.

| | |
|---|---|
| Receipt | `ACCEPTED`, version `06b1c18e-4993-77b8-8000-9f3b3fb20d6a`, agent `train` (its version 2), next submission allowed 2026-12-12 09:38:14 UTC |
| Wallet / hotkey | `emerald` / `hot2` (`5G1ZDXqu…7UfUB`, UID 188), as recommended ([check](../fork2-v8-hotkey-check-2026-12-11/README.md)) |
| Artifact | [`forks/fork_2/agent_v8.py`](../../../forks/fork_2/agent_v8.py), U9, frozen in `c1a74c231`, 799,695 bytes (the receipt matches), SHA-256 `1dab23ef…f5cd` |
| Inference | connected OpenRouter, set as default (receipt) |
| Staging | The source's public state was not re-checked, by the user's decision (`sasu_v8` public since 2026-12-10 01:31:23 UTC). The name `train` occurs nowhere in the artifact. |
| Server status at 15:45 UTC ([observation](observations/status-2026-12-11T1545Z.json)) | Submitted 15:38:12 UTC, suite 160, **`ELIGIBLE`**, final score **0.8834**, 2 of 2 qualifying successes, active qualifier. Code public from 2026-12-16 15:38 UTC. |

**Pin: not needed.**
- This version is the active qualifier on `hot2`.
- The earlier version, `train` version 1 (`agent_v0.py`), was eliminated in race 50, so auto-pick can only choose
  this version.
- No earlier pin on `hot2` is recorded. An existing pin would survive new uploads.
- Pin and unpin are locked during `QUALIFYING_CLOSED` and `RACE_RUNNING`.
- The same reasoning was recorded for fork_1's v8 on `hot1`
  ([ledger](../fork1-v8-emerald-hot1-2026-12-10/README.md)).

**The qualifying score.**
- 0.8834 is above race 50's threshold (0.55).
- It is below v0's 0.9333 on December 10.
- The per-episode qualifying feedback has not been read yet.

No key, management key or wallet secret is recorded here.
