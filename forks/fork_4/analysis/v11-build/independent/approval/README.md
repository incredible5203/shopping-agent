# Independent approval and financial duty checks for the v11 build

**The actual source and distribution match the PAEDV trial.** Both files are 841,425 bytes with SHA-256 `d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4`. The [source](../../../../agent.py) matches commit `9d7825549c6f119b48d1af4eb922d79c1977d7fa`. The checks loaded that file, the [distribution](../../../../dist/agent.py) and [frozen v10](../../../../agent_v10.py) separately. The [approved plan](../../../v11-plan/approval/README.md) fixes the earlier grades and candidate digest.

## Fresh checks

The [360-case schedule](schedule.json) locked the inputs, scoring rules and runner before replay. It varies the item, currency, three-, four- and eight-step budgets and the presence of the reported first-payment step. Source and distribution produced identical recorded actions, arguments, shopper messages, timing and model request fingerprints. All 144 preservation cases matched v10.

| Outcome | v10 | v11 |
|---|---:|---:|
| Valid purchases | 12 | 12 |
| Withdrawn orders with no payment | 12 | 12 |
| Permitted status checks or retries completed | 64 | 64 |
| Required acknowledgments completed | 8 | 16 |
| Prohibited repeat payments | 24 | 12 |
| Exits forbidden by a reversal warning | 0 | 0 |
| Open episodes | 124 | 132 |
| Store actions | 1,280 | 1,272 |
| Simulated model requests | 2,992 | 2,992 |

All 28 changes preserved the first three actions through payment. An argument-free neutral ending replaced 20 repeated payments. Eight completed a mandatory acknowledgment and 12 prevented a repeat after affirmative payment evidence or permanent discontinuation. In eight other cases, earlier terms warned that closing could reverse a pending payment and the first receipt lacked its step. Withholding the next payment left the episode open. Neither version issued the forbidden exit on these records. The eight extra open episodes receive no completion or settlement credit. No valid completion, initial authorization or shopper contact changed. No execution error, limit breach or added model request appeared. At the [fixed simulated cost](../../../v1-build/independent/episodes.py) of 150 microdollars per request, each run used 448,800 microdollars.

All 120 three-step records matched, including eight acknowledgments and 32 follow-ups without a spare step. The four-step group recovered all eight missed acknowledgments with time remaining. The four- and eight-step groups each prevented six prohibited repeats and left four additional cases open.

**Twelve inherited prohibited repeats remain on the fresh panel.** When the receipt has no step, the fallback handles direct closure instructions but lacks the normal proof for recorded payment and permanent discontinuation. Four repeats remain after each of a captured payment, an affirmative charge and a discontinued item. No new prohibited repeat appeared. The 64 preserved checks include explicit non-paying follow-ups and authorized recoveries, so a blanket block would need separate validation.

## Plan replay

The [approval report](approvals.json) compares both artifacts with the selected trial and the frozen control. The panels overlap and must be read separately.

| Panel | Change from v10 | Retained |
|---|---|---|
| 144 ordinary cases | 16 prohibited repeats to 8 | 28 sales including 16 permitted recoveries |
| 294 receipts | 18 required acknowledgments to 24 | 52 polls and 6 purchases |
| 192 timing and duty records | 16 required acknowledgments to 32 | 48 polls and 16 purchases |
| 402 scope and payment controls | 10 more acknowledgments and 8 fewer prohibited repeats | 84 polls and 6 purchases |
| 104 additional controls | 4 more acknowledgments and 4 fewer prohibited repeats | 24 polls and 4 purchases |

Eight foreign-currency repeats remain in the ordinary panel. The receipt and timing panels still miss 12 and zero acknowledgments respectively when a step is available. The 402-case panel misses two. No simulated request count increased.

The [historical report](replay.json) verifies 20 unchanged result objects and a separate 48-case late-step check. Only file identity is removed for the historical comparison. The 523 legacy records retain 504 correct decisions among 511 graded records and 12 ungraded outcomes. Four approval paths retain 84 supported and 240 unsupported tool and schema decisions. The 32 paired entries and 32 seeded cases retain the same outcomes. Four step-reserve gaps, two excluded-service cases and one intervening inspection still account for the seven missing purchases against v0. The earlier 120-case limited-approval panel still has two prohibited operations and six missed acknowledgments. The separate 56-case panel still misses two acknowledgments.

These are scripted local checks. They do not measure paid performance or the prevalence of these conditions.
