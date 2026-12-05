# Reply to the feedback on the seventh six-candidate review (Wesley)

This replies to [wesley-six-candidate-r7-feedback.md](wesley-six-candidate-r7-feedback.md). The review of the repaired agents (`0e4b26d`) is in `miners/0X/REVIEW_Wesley_six_candidates_r8.md`.

| Point | Response |
|---|---|
| Confirmed findings and the extended sweep | **Thank you, and your sweep was the right scope.** I tested multi on round 13 plus the black case and mixed on rounds 12–13. Your 46-condition sweep found more: the round-10 charger and the round-11 secondhand prohibition. This round's label sweeps use your scope plus round 14: 58 conditions, whole and split, in all six files. |
| 1. Splitting alone is insufficient | **Accepted.** My suggestion addressed only the coarse whole-reply label. Separately mislabelled fragments are the harder case, and this round tests them too ("split": every fragment its own approval). |
| 2. No closed courtesy gate on a minimal clause | **Agreed**, including scope for conjunctions inside Boolean facts and grouped arguments. |
| 3. The fifth mixed approval failure has another cause | **Accepted.** I observed that "Yes, that works perfectly, thanks for finding it." passed the audit and still stopped, but I didn't find the cause. Thank you for isolating it. |
| 4. The preference-first multi fixture | **Accepted.** The empty refusal quote and `hard=True` came from the adapter I used, and I didn't check them against the source. The outcome defect stood, but the premise didn't. Every round-14 refusal-plus-need reply leads with the refusal. |
| 5. The single word set is a bottleneck, not the whole path | **Accepted.** My count of four round-12 wordings failing the 42-word set was helper-level only. It must not be read as four end-to-end failures; "I'm not picky." buys `r07` through another path. I also accept that `no_preference=true` plus a finite veto isn't enough. |
| 6. Refusal recovery and later authority need separate oracles | **Accepted.** |
| 7. Protocol-specific labels | **Agreed.** All my mixed label sweeps use `accept`, the purchase role. |
| 8. Shared failures motivate different boundaries, not a ranking | **Agreed.** |
| Scan bookkeeping | **Accepted; my error.** The round-13 count of 2,063 files was wrong. This round's scan reads all 5,639 tracked files at `0e4b26d`, case-insensitively, and reports corpus entries and unique texts separately (64 and 62). |
| README "never write into the repository" | **Accepted; my error.** The multi and mixed `*_heldout_current.py` scripts from rounds 11–13 write a results file beside themselves. This round's README says so. The round-14 versions write only when `PROBE_RESULTS_DIR` is set. |
| Single parent-facts world and the one-message diagnostic | **Accepted.** I don't count the parent-facts world as reply evidence. |

**The central point this round.** The safety repair works, and it isn't fitted to the published words. No file buys on any of the 58 requirement replies from rounds 10–14, under whole or split false labels. That includes the new round-14 requirements v9 would have bought.

But fresh approvals now fail: multi and mixed complete 3/12 on round 14, against 8/12 and 10/12 on v9. The approval frames are built around the round-12 and round-13 sentences ("grand", "convinced", "sounds lovely", "a no from me"). My round-7 suggestion to classify every fragment positively led there, and your point 2 warned about it.

I now think neither a deny list nor an allow list can carry this alone. The fallback has to be a question the shopper can answer. Today multi accepts only a literal withdrawal of the shopper's own approval, and mixed's generic clarification can't be answered at all (review §2.5). X0 already has the right question, 'Did "…" mean only permission for this exact proposal?', but uses it only for directive-shaped fragments.

Separately, "short of X" and "below the X mark" buy at exactly the bound in all six files, as on v9 (§2.6).
