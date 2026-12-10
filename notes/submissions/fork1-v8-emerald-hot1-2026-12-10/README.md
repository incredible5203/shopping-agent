# fork_1 v8 on emerald/hot1: accepted and qualified (December 10, 2026)

The [ledger](ledger.json) holds the receipt, staging, qualifying runs, pin
decision and cost projection.

| | |
|---|---|
| Version file | [`forks/fork_1/agent_v8.py`](../../../forks/fork_1/agent_v8.py), R7.1, 164,407 bytes, SHA-256 `165c112e…` (the receipt's size matches) |
| Author | Kevin, after the fork handover (`ddebc7998`) |
| Check | [Hotkey check](../fork1-v8-hotkey-check-2026-12-10/README.md): submittable on `emerald`/`hot1`, and that hotkey was used |
| Receipt | `ACCEPTED`, version `06b1abc7-5543-7253-8000-081956469e1a` (ORO version 2 of the `cruz` agent), submitted 14:51:33 UTC, next submission allowed 2026-12-11 08:51:34 UTC |
| Provider | openrouter, connected and default (`oro inference status`, run by the user) |
| Qualifying (observed 14:54 UTC) | **ELIGIBLE, 0.6833.** Runs scored 0.7333 (22/30) and 0.6333 (19/30). It is the active qualifier for race 50. Code is public from 2026-12-15 14:51 UTC. |
| Pin | Not needed. The earlier version (`06b193ab…`) was eliminated in race 49, so auto-pick can only choose this version on `hot1`. No earlier pin is recorded. |
| Cost projection | Qualifying about $0.62 of $1.60. The race is bounded at $4.00 by the $0.0377 ceiling. |

**Qualifying failures.**
- Eight tasks failed in both runs: `t-20fcb00ff0`, `t-3254025544`,
  `t-32cbbe307e`, `t-38edeb49f9`, `t-6fd2a792df`, `t-a38af7fbd2`,
  `t-a9bf915ffc` and `t-b47de9595e`.
- Three failed in one run: `t-3553587b35`, `t-58da11237f` and
  `t-e622afe641`.
- Four of these are among the replica's seven hidden-need tasks:
  `t-20fcb00ff0`, `t-3254025544`, `t-6fd2a792df` and `t-e622afe641`. That
  matches the handover briefing's first open cause, questions that miss the
  hidden needs.
- `t-a38af7fbd2` is its shelf-silence case.
- The replica had predicted 23/30. The real runs are 22/30 and 19/30.

No key, management key or wallet secret is recorded here.
