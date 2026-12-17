# Approval, payment and stock checks for the v12 plan

**Select P and D together for the narrowly identified first-payment fallback.** The [frozen v11](../../../agent_v11.py), working source and distribution match commit `84e4b08b0f274b71e7f84118694fc8c52f64e9ee` and SHA-256 `d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4`. The [disposable transform](clock12.py) adds 340 bytes for PD alone. The generated PD source has SHA-256 `b8d0ba0cfb95c917e44302bc7f63e476e49fe5f7e2cd59b0b499e426df147a83`. The integrated [PDHUBR experiment](../candidate12.py) is 844,626 bytes with SHA-256 `6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01`.

## First wrong decision and scope

In v11, `message_evidence` stores the next expected position in `retry_at` only after a direct affirmative reply. `simple_sale` requires one product, one unit, a matching cart and quote, a single permission step, the expected edit and question history, a simple tool contract, and room for payment. Neither rule expands consent. A denied or conditional reply cannot create this marker through P or D.

At the first payment, the environment increments its local step when the remote step is missing. The usual `direct_result` reader still requires an explicit integer. With the same valid receipt and the same three prior decisions, omitting that one field bypasses `payment_recorded` and calls `payment_warning` with its financial checks disabled. A detailed permanent discontinuation also fails the older single-message reader. The unchanged order can then reach a second payment. The paired normal and omitted cases isolate the decision after the first payment. No new shopper contact, price calculation or search is needed.

Both changes require the existing fallback, exact local agreement between the expected position, command history and environment count, an explicit unfinished state and an observation with no other envelope fields. A present null, string, Boolean, fractional or offset step never qualifies. Earlier unknown or explicit terms exclude both checks.

- **P** uses only the existing exact affirmative receipt reader. It binds the stale and pending markers to a copy of the current cart. The existing identical-edit path can carry that protection across a verified unchanged cart. No receipt is inferred from a partial response, a prior-order label or a truthy number.
- **D** opens only the permanent-detail reader in `payment_warning`. It retains the strict failure flag, discontinued-item statement, exact permanent detail, shape and terms checks. A provisional stock notice or a new price cannot use this route. D sets the stale marker alone.
- **Shared effects** occur at the existing same-cart order check in `Runtime.act`. Exit bans, required acknowledgments, basket checks, refusal authority and final routing remain independent. Neither P nor D sets a general hold, rewrites an earlier policy or forces a particular closing action. The no-repeat comparisons observed an empty neutral exit in place of the second payment. They cannot establish payment settlement, refund status or a newly justified refusal.

## Paired results

The [approval report](approval.json) compares the original [v11 challenge](../../v11-build/independent/approval/README.md) with a separately locked set of 840 scripted cases. Grades and inputs stayed fixed. The panels overlap conceptually and their counts must remain separate.

| Panel | v11 prohibited repeats | P only | D only | PD | PDHUBR |
|---|---:|---:|---:|---:|---:|
| 360 prior challenge | 12 | 4 | 8 | 0 | 0 |
| 840 new checks | 28 | 8 | 20 | 0 | 0 |

All changes are confined to missing-step receipts with time for another action. P and D affected disjoint records. The first three commands and their arguments, shopper contact, simulated timing and model request contents were preserved on every changed record. The additional integrated checks made no further change on these panels. The superseded PDT and PDM trials also match PD here. Their separate transfer results govern whether their added rules are safe.

| Retained outcome | 360 prior challenge | 840 new checks |
|---|---:|---:|
| Approved ordinary completions | 12 | 24 |
| Denials respected | 12 | 24 |
| Valid polls and recoveries | 64 | 144 |
| Mandatory acknowledgments | 16 | 32 |
| Preservation records unchanged | 144 | 396 |
| Open episodes before and after | 132 | 288 |
| Payment commands before and after | 500 → 488 | 1,212 → 1,184 |
| Model requests per arm | 2,992 | 6,878 |
| Simulated microdollars per arm | 448,800 | 1,031,700 |

All 120 and 280 three-step records were unchanged. Eight and 16 acknowledgments and 32 and 72 polls respectively had no spare step. The four- and eight-step groups each removed six prohibited repeats on the prior challenge and fourteen on the new checks. No eligible acknowledgment or poll was lost, no new authority appeared and no action limit or execution error occurred. Costs use the [fixed scripted rate](../../v1-build/independent/episodes.py).

An initial concurrent PD run reversed the arrival order of the first two model request fingerprints in one preservation record. The two payloads, environment decisions and timing matched. A separate complete rerun restored exact ordering on all records. The report retains both digests. No later model response was reused to resolve this difference.

## Counterexamples and independent review

The [negative controls](alternatives.json) show the cost of expanding the fallback. A blanket hold lost 20 polls and eight acknowledgments on 360, and 12 polls and eight acknowledgments on 840. It opened 84 and 96 additional episodes. Admitting every clock type disturbed 56 preservation checks on 840. Removing the explicit earlier-terms checks in isolation produced the same outcomes here. Earlier authority and shape restrictions can already exclude such cases, so the experiment cannot establish whether those checks are redundant. Keep them.

A [separate 168-case envelope check](boundaries.json) locked before its first replay varied explicit clock types, offsets, terms, additional fields and tool-level policies. Of 108 records reaching the end of the scripted run, eight prohibited repeats disappeared and 72 valid follow-ups were retained. Extending the fallback to all clock types changed eight preservation records. In 60 inconsistent-clock cases the strict simulator rejected the next step number and produced no end record. A separate bounded comparison verified the same request prefix, timing and rejected action on v11, PD and PDHUBR. These 60 remain unresolved and earn no completion credit.

An [independent transfer panel](../independent/README.md) retains **six historical preservation differences** for P. All six replaced a repeated payment after affirmative evidence with a neutral exit and retained completion. Keep those original labels visible. The 360- and 840-case duty checks separately classify repeat attempts in this scope as prohibited. An additional independent 126-case review preserved 48 authorized recoveries and 66 controls, removed three of twelve prohibited repeats and left nine unresolved. A further 36 paired checks isolated two causes. Six remain after edits that introduce new financial terms, and three ordinary entries use category wording outside the strict single-sale check. Carrying an earlier block across new terms could suppress an authorized recovery. Relaxing the product check would also expand eligibility for the shared approval path. Keep the existing scope until the changed cart and policy can be distinguished. A parity difference alone supplies no evidence of an additional sale or a financial outcome.

## Wider preservation and rollback

The [historical replay](replay.json) compares PD and PDHUBR against 25 earlier result objects from frozen v11, comprising five approval panels and twenty wider comparisons. Only the file digest is removed when present. The separate 48-case late-step check retains all earlier guards. The 523 legacy records still contain 504 correct decisions among 511 graded and 12 ungraded outcomes. Four schema paths retain 84 supported and 240 unsupported decisions. The 32 paired and 32 seeded cases preserve the seven missing purchases against v0. Four lack step reserve, two require excluded services and one includes an intervening inspection. Neither rule changes those prerequisites. Both leave the eight ordinary foreign-currency repeats, the two prohibited limited-approval operations, and the six and two missed acknowledgments on the respective limited-approval panels outside this scope.

Run the same checks against the actual source and distribution before release. Remove P separately on an unexplained affirmative-receipt change, a lost authorized poll, or an unintended persistent cart block. Remove D separately if ambiguous stock, repricing or recovery behavior changes. Drop both on a shared position or authority failure. On these P and D panels, reject any new unauthorized command, lost valid outcome, financial reversal, additional open episode or unexplained resource increase. Assess intentionally withheld actions on other panels under their own predeclared duties. Restore frozen v11 if a failing interaction cannot be isolated. These offline checks do not measure paid performance.
