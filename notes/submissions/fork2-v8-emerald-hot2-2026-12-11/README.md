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

## Qualifying result (read 2026-12-11 15:50 UTC)

**The runs.** Both completed by 15:40 UTC on suite 160, the same 30 tasks as v0's qualifying:
- run 0 scored 0.8667 (26 of 30);
- run 1 scored 0.9000 (27 of 30);
- the final score is 0.8834.

The per-episode record, with the failed episodes' questions and answers, is in
[observations/qualifying-feedback-summary.json](observations/qualifying-feedback-summary.json).

| Task | v8 run 0 | v8 run 1 | v0 (December 10) |
|---|---|---|---|
| `t-fc0b16b797` (glasses, decline-correct) | passed | passed | failed both runs (ordered) |
| `t-108fbf1075` | passed | passed | failed run 1 |
| `t-6d9462687c` (dining set, "solid" table base) | failed, `request_not_met` (ordered `p-173fcf1ca02c`) | passed | failed run 0, the same way |
| `t-20fcb00ff0` (dining set, held back: table base trestle) | failed, `needs_not_found` | failed, `needs_not_found` | passed both |
| `t-0040fbe66b` (router, held back: download speed 100-499 mbps, network wireless n) | failed, `needs_not_found` | failed, `needs_not_found` | passed both |
| `t-6fd2a792df` (cola, held back: pack type single) | failed, `needs_not_found` | failed, `needs_not_found` | passed both |

**v8 lost three tasks v0 won, each in both runs.** Each loss is a held-back property never answered within the
three messages.
- **`t-20fcb00ff0`.** v8 asked "What material or table base would you like for the dining room set?" and got "Nothing
  in particular comes to mind, so surprise me." in both runs. v0 asked "What table base, table height or pack size
  …?" and got "I'm firm on table base coming in as trestle".
- **`t-0040fbe66b`.** v8 got the download speed, but not the network. In run 1 it asked "What max upload speed or
  network …?" and got "I've no real opinion there". v0 got "wireless n" from "What ports or network …?" and from
  "What ports, network or wifi standard …?".
- **`t-6fd2a792df`.** v8 asked "What pack size, capacity or flavor …?" (run 0) and "What pack size, flavor or capacity
  …?" (run 1), and got "Any of them will do for me". v0 asked "What pack size or capacity …?" and got "Please keep
  pack type locked to single".

**What the replies show.**
- **One subject per message.** The shopper answered one subject per message: the first listed property it
  recognises. A held-back property placed after a property the shopper has no preference on went unanswered.
- **v8 and v0 differ in the questions, not in the shopper.** The held-back property sat first, or after a property
  the shopper skipped, in v0's questions, and second, or in a three-property question, in v8's.
- **The replica did not show the losses.** The R20 replica scored these three tasks correct with the same questions
  (runs 37-50, except the cola task). Its shopper model answers a held-back property anywhere in a message, so it
  over-credits multi-property questions.
- **Recorded for the next plan,** not changed in v8:
  - the composition of the three messages (which property leads each message);
  - the replica's shopper model, which cannot measure it.
