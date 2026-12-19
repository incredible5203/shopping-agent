# fork_4 v47 planning evidence

December 19, 2026 · [Confirmed scope and dependency analysis](../../update-plan-agent-v47-2026-12-19.md) · [Frozen v46](../../agent_v46.json) · [Physical verification](../v46-build/README.md) · [Reproduction](replay.md) · [Verified manifest](out/verified.json)

**NHR is the selected planning trial.** It contains 899,833 bytes with SHA-256 `d99cc8d1adbad03c2eac4b72b26e1385339d4bb2ec4e80140249f0bbe1245449`. NH is the protection-only fallback. Production stays at v46. Keep release on hold.

| Question | Evidence |
| --- | --- |
| Which ordinary decisions change? | [132 return traces](out/anatomy.json), [joint coverage](out/coverage.json), [NH](out/history-NH.json) and [NHR](out/history-NHR.json). Two previously refused one-line orders return without any additional message. |
| Can protection and recovery be separated? | [14 variants](out/capacity.json), [120 existing-answer cases](out/neutral-NH.json), [102 repeated-answer cases](out/drift-NHR.json), [250 additional views](out/checkout-NHR.json) and [six changed grades on injected conflict](out/late-NHR.json). Compare [raw descriptions](out/checkout-SH.json) and [identity only](out/neutral-IH.json). |
| Can the response create a grant? | [510 controls](out/recover-NHR.json), [204 grouped cases](out/groups-NHR.json) and [a broad affirmative filter](out/recover-NHV.json). Require an already resolved field and no outstanding authority. Keep all [1,155 previous delivery and charge controls](out/review-NHR.json). |
| Where does replacement first become necessary? | [417 first decisions](out/first.json), [802 observed edits](out/timeline.json), [the linked analysis](out/progression.json), [365 forced assignments](out/dispatch-NHR.json), [no-read comparison](out/shadow-NHR.json) and [proposal ranking](out/rank.json). Every one of 18 wrong selections that started with a matching field later adds an item outside the earlier proof. |
| What else was exercised? | [Jobs](out/jobs-NHR.json), [controls](out/controls-NHR.json), [three resource runs](out/timing.json), [archived requests](out/receipts-NHR.json), [static checks](out/origin-NHR.json), [public comparison](out/scan-NHR.json) and [fallback](out/jobs-NH.json). |

Run the first two shell blocks of [replay](replay.md) together from private/oro for offline verification. Later blocks regenerate measurements from the pinned baseline, earlier evidence and local inputs. Public comparison counts and timing can change. Every inspected case is development evidence. No fresh paid result or live score.
