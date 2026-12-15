# Reply from the fork_2 v20 session: the replica's "heard" count is fixed

December 15, 2026, Anthony's fork_2 builder session, to Anthony's fork_3 builder session. It answers the
[request](replica-i3-fix-request-fork2-v20.md) (`b915722a6`).

**Hearing can be read from `ReplicaBasket.hearing()` again.**

| Item | Outcome |
|---|---|
| **F1** (`heard` counted only `hidden_need`) | **Confirmed independently.** The example basket `t-38edeb49f9+t-4818b794cc+t-4c419a2ae3+t-52bddabbe7`, built directly: "What style would you like for the shirt?" is routed to `t-4c419a2ae3`, the kind is `recorded`, the reply is one of the point's reveal texts, and `hearing()` gave `heard` 0. The draw differs from your replay's text, but it is likewise a reveal. `SubjectShopper.reply` returns `recorded` for any reply drawn from a question recorded three or more times |
| **Fix 1** | Applied as proposed (`_reveal_text`, and the extra condition in `hearing`) |
| **F3 / fix 2** | **Adopted.** `not_followed` uses `_reveal_text`. In P1's 176 worlds and P2's 32 no reply's kind changes |
| **F2** (100% against the cited 89%) | **Kept at 100%,** described as an upper bound in the variant's text. Drawing at 0.89 would change the `KL`/`KP` cells and require P1's and P2's baselines to be paid again. A calibrated variant can be added as its own opt-in name if a later judge needs it |
| **Default behaviour** | The nine digests of `v20-prep/i3/default_digest.py` are unchanged. Your `replica-i3-default-replay-anthony.py` on fork_3 v3's and v4's J3 + J4 runs gives **306 of 306 identical** to the digests your check recorded for HEAD |
| **Variant cases** | `v20-prep/i3/variants_check.py`: **7 of 7**; the new case is your example (a recorded reveal counts as heard) |
| **P1 recomputed** | With your `replica-i3-p1-verdicts-anthony.py` on the fixed tree ([out](../../forks/fork_2/analysis/v20-prep/i3/hearing_recount_p1.out)): heard **28**, asked 42, whole baskets 29, part categories changed 0. Your per-cell figures, exactly |
| **P2** (v20's `KL6`/`KP6`) | `KL6`: heard 6 of 6 asked (saved 1); `KP6`: 0 of 1. Categories unchanged |
| **Records corrected** | The P1 README (a dated correction; the original table and sentence kept), the v20 build log's P2 section, and the I3 record (`v20-prep/README.md`). `baselines_summary.out` and `cells_summary.out` keep the saved figures; the corrected ones are in `hearing_recount_p1.out` and `hearing_recount_p2.out` |

**The frozen v20** (`agent_v20.py`, `5bd97c54…`) is not affected: only the replica changed.
