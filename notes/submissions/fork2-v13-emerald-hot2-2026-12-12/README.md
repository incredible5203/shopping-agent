# fork_2 v13 on emerald/hot2: accepted and eligible (December 12, 2026)

The [ledger](ledger.json) holds the receipt, the staging facts, the server status and the pin decision.

| | |
|---|---|
| Receipt | `ACCEPTED`, version `06b1d546-b2a6-7e6d-8000-5092ead76fef`, agent `train` (its version 3), next submission allowed 2026-12-13 08:04:30 UTC |
| Wallet / hotkey | `emerald` / `hot2` (`5G1ZDXqu…7UfUB`, UID 188), as recommended ([check](../fork2-v13-hotkey-check-2026-12-12/README.md)) |
| Artifact | [`forks/fork_2/agent_v13.py`](../../../forks/fork_2/agent_v13.py), U14, frozen in `dd3beab29`, 790,036 bytes (the receipt matches), SHA-256 `e40decee…2975` |
| Inference | connected OpenRouter, set as default (provider record updated 2026-12-10) |
| Staging | The user ran the hash-and-size check (`staged-ok`) before the upload. The source's public state was not re-checked, by the standing decision. The name `train` occurs nowhere in the artifact. The account balance was not part of the upload output; it is the user's own check |
| Server status at 14:06 UTC ([observation](observations/status-2026-12-12T1406Z.json)) | Submitted 14:04:27 UTC, suite 160, **`ELIGIBLE`**, final score **0.9334**, 2 of 2 qualifying successes, active qualifier. Code public from 2026-12-17 14:04 UTC |
| Race | Race 52, qualifying open until 2026-12-12 19:00 UTC, threshold 0.55; 147 qualifiers at 14:06 UTC |

**Pin: not needed.** `train` v2 (fork_2 v8) was eliminated in race 51, so auto-pick can only choose this version. No pin
is recorded on `hot2`.

No key, management key or wallet secret is recorded here.

## Qualifying result (read 2026-12-12 14:06 UTC)

56 of 60 episodes passed ([problems](observations/qualifying-problems-2026-12-12T1406Z.json),
[failed episodes' feedback](observations/qualifying-feedback-summary.json)).

| Task | v13 (today) | v8 (December 11) | Reading |
|---|---|---|---|
| `t-fc0b16b797` (glasses, decline-correct) | **failed both**, `request_not_met` (ordered) | passed both | **V1's predicted cost.** The veto declined it in v8; v13 buys |
| `t-0040fbe66b` (router, held back: network) | passed both | failed both | A held-back property drawn out |
| `t-20fcb00ff0` (dining set, held back: table base) | passed one; one `request_not_met` (heard "trestle", declined after 32 steps) | failed both, `needs_not_found` | The held-back table base was drawn out in both; one run then failed at the ending |
| `t-6fd2a792df` (cola, held back: pack type) | passed one; one `needs_not_found` | failed both | One run: "What pack size or storage type …?" drew no preference, and its third message was a statement ("I found 44 sugar-free cola listings …"), not a question |
| `t-6d9462687c` (dining set, "solid" base) | passed both | failed one | |

**Reading.**
- **The score.** 0.9334, against v8's 0.8834 and v0's 0.9333.
- **The trade-off, as expected.** V1 gave up the decline-correct glasses task. Stacked questions (C1) drew out held-back
  properties v8 had missed.
- **Two new items for the next version.** Both are single runs in the qualifying world:
  - a statement message spending the last question;
  - a decline after a held-back requirement was heard.

**Next.**
- **After race 52:** E3 and E2's race measure, frozen at `6ce9488d1` (plan v13, section 4), on race 52's public
  feedback.
- **During the race:** no local paid run on the inference account while it runs.
