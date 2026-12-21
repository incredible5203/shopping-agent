# fork_2 U100 · v99 implementation

21 December 2026 in Berlin · [Original scope](update-plan-agent-v99-Codex-2026-12-21.md) · [Test record and replay](analysis/v99-build/README.md)

## Delivered behavior

Start with frozen v98 at 899,765 bytes. Shorten four private regular expression imports and references at 213 name tokens. They save 600 bytes. Restoring those names and replacing just Interview.note_reply with its original body recovers the complete v98 syntax tree. The new logic consumes 759 bytes. The file is 899,924 bytes, with 75 available under the strict limit. SHA-256 is `8310c5e64abaf87980747c6cc0c79693f96769e4148ec0b0a542e3e5d8d5345a`.

1. At line 8227, bind an adjacent buyer price condition to a protected basket. Carry the lesser of the active and newly stated amounts. For equal amounts the exclusive comparison takes precedence. Remember the turn so that an explicit edit can arrive later. The operation guard can still reopen before the buyer releases the basket. That remains an independent limitation.
2. At line 8224, accept two complete restrictions equivalent to using only existing items. Renew protection on a direct, in-scope, adjacent reply with an active amount. A later real edit follows the existing release path. The predicate does not change item selection, compatibility or the definition of a complete order.
3. At line 8006, distinguish an inscription containing cancellation language from an independent approval followed by an explicit payment instruction. Require a direct answer, an approval question, the previous wait, no process or transaction events, the last available buyer message, an explicit article in the print instruction and no opening cart or basket reference. Suppress only the cancellation scan for this entire form. Other payment and cancellation checks continue.

## Amendment required by the independent runs

The [reconstruction](analysis/v99-build/implement-Codex.py) first reproduces the planned experiment at 899,824 bytes. Three additional tests changed the selection before freeze.

| Original or disposable form | Correct / 448 | Correct purchases | Newly wrong / 448 | Additional 80 histories |
|---|---:|---:|---:|---|
| v98 | 224 | 16 | 0 | 48 correct |
| Original plan | 368 | 168 | 8 | Removed at the first failing gate |
| Preserve the approved amount as a duty | 376 | 168 | 0 | 64 correct, 8 lost |
| Last message alone or with aligned wording | 368 | 160 | 0 | 48 correct, 0 lost |

In [the first failure](analysis/v99-build/caption-Codex.json), a customer limits a purchase to 609 cents. A delivery question, printed cancellation plus express approval, and another delivery question take pay_term from 609 through the waiting state, back to 609 and then to empty. The seller raises the total to 613. The proposed exception removes an accidental veto and exposes the missing price. Both a single item and a linked pair can be charged. Keeping duty_limit blocks those eight payments. In [the next experiment](analysis/v99-build/continuation-Codex.json), that amount still permits checkout after a later explicit request to wait. Eight new charges disqualify that alternative. The narrower exception retains all original successes and avoids granting new authority when replies can follow. It misses legitimate approvals while contacts remain unused. It also leaves 24 missed purchases and eight earlier cart failures in the 80 new histories. The 528-case archive includes the initial 448.

The [196-case wording test](analysis/v99-build/stress-Codex.json) distinguishes the two last-message versions. A bare “on label” or “on box” satisfied imprint, but inscription at line 8260 could not restore the price. Eight increased totals were charged. Four cart-locked orders also acquired an unwanted charge. Restricting the exception to an article both readers recognize and excluding opening basket instructions removes all twelve new payments. This final implementation improves 132 to 140 correct on that panel with no losses. Four prior unauthorized payments remain. No observations change on the 448 original and 80 additional histories compared with the last-message alternative. In the archived tables, final names that intermediate alternative and aligned identifies the shipped result.

## Results and release boundary

The [primary ledger](analysis/v99-build/physical-Codex.json) improves from 33,624 to 33,832 correct of 34,640. Gains are 64 each in field, studio and boundary and 16 in holdout, with zero losses. Correct purchases increase from 10,528 to 10,656. Prohibited payments decrease from 832 to 656, prohibited edit visits from 192 to 144 and missed purchases from 144 to 16. External actions fall by 84. Internal attempts increase by 216. No primary visit remains unfinished.

The separate [chronological ledger](analysis/v99-build/authority-Codex.json) improves from 6,432 to 6,672 of 10,704 with no losses. Prohibited payments decrease from 2,256 to 2,064 and prohibited write operations from 5,184 to 4,864. Correct purchases remain 2,752, misses 336 and unfinished visits 24. Dispatches decrease by 424. Internal attempts increase by four. A final-state-only check would still credit 960 failing visits.

The 49 current local checks pass. Five inherited partial suites stay partial. The build remains for evaluation. The user's accepted v97 remains the latest reported submission. No new submission, paid inference, wallet operation or official score.
