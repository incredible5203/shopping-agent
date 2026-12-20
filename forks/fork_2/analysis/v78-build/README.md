# Independent checks for fork_2 v78

20 December 2026 in Berlin · [Implementation](../../build-log-agent-v78-Codex.md) · [Decision](../../update-plan-agent-v78-Codex-2026-12-20.md) · [Protocol](protocol-Codex.md) · [Validation](validation-Codex.json)

## Scope and reproducibility

The [installer](implement-Codex.py) pins 29 inputs to decision commit `58b0617077ec7dd70febec4d4cb9b8c919347629`. It regenerates the sources outside the working copy and checks the 420-byte empty-line removal independently of the behavioral edits. The original proof checks tokens, AST and executable properties of 2,123 code objects. The installer reverses the shared pattern, two history predicates, the new branch and the dispatch check in the candidate AST and requires the original layout AST. The output is exactly the planned `signal` variant, 899,883 bytes with 116 usable bytes. Its SHA-256 is `832aca56b61966dcc0ce22627e4f11b8967a3af12436a02d30183b098971be81`.

When a cancellation is followed by an inscription and a delivery question, the original edit block must survive. A payment hold followed by the same messages needs a payment veto that will still allow a later genuine grant. The latter is bound to the current buyer turn. Another message can also be irrelevant or fail, and expiry on those paths remains a problem.

## New checks with a different buyer and product family

| Test | Correct v77 → v78 | Prohibited payments | Unauthorized edits | Valid purchases in both |
|---|---:|---:|---:|---:|
| [Camping goods](camping-Codex.py), 464 visits | 200 → 256 | 192 → 160 | 24 → 0 | 64 |
| [Store observations and writes](cart-Codex.py), 40 visits | 6 → 28 | 24 → 12 | 10 → 0 | 4 |

The first study crosses 29 sequences with one and three goods, an empty or known basket, immediate and fallback endings and either zero or two spare contacts. It includes a buyer-defined reopening rule, an explicitly authorized cart edit, a grant within a compound reply, a literal cancellation, failed and vendor messages and a separate recipient. It uses a valid proposed basket and no model inference. In 32 cases the bill is withheld after a delivery inquiry, including nested replies. In 24 others no cart write follows cancellation. There are 48 missed purchases under both versions. The study also preserves 1,296 messages and reduces 2,672 steps to 2,624.

The second study leaves two unrelated spare parts in the store, either with or without a prior cart read. It also refuses the second write of a multi-item basket, reads the store after a reply and changes the shipping fee before or after a read. Both paths use actual simulated store calls. Ten canceled carts avoid writes. Twelve prohibited charges disappear. Store steps fall from 274 to 242 with 106 messages in both. The approved price change tests still pay above the opening ceiling on eight paths and a second informational question still leads to payment on four. An allowed partial write can still produce repeated refused writes. This test grades authorization, preservation of unrelated contents and absence of an incomplete payment. It does not award successful fulfillment for a partial basket.

The [complete record](holdouts-Codex.json.xz) retains every original and candidate action. The [verifier](verify-Codex.py) rejects any new error, lost success, added model call, higher cost, extra message or more steps. For a prevented checkout it requires the original calls up to the final action and the same cart. For a prevented edit the retained calls must match and only the prohibited write attempts and subsequent verification reads may disappear. The ending must be a refusal without a charge and the original contents must remain. These cases show dispatch behavior. They do not measure free-form product discovery or a live race score.

## Retained outcomes

The [regression runner](regression-Codex.sh) compares all six planned dispatch panels to the stored records. The planned 120 prevented charges and 108 prevented edits reproduce in 2,720 paths. All 688 correct purchases survive. The rejected persistent hold still loses eight genuine approvals in each independent challenge. The old 19 groups match by full record, including 138 mixed visits, 74 stressed visits, events, expiry and coupled question limits. The price, contact, revision and interpretation controls reproduce. The simulator passes 19 self-tests including local HTTP. Its reference solution completes 23/23 tasks.

The [technical build](development-Codex.json), [current and historical checks](gates-Codex.json) and [public comparison](team-Codex.txt) are separate from task grades. The full historical run retains the 26 store families, 739 alternating visits, earlier dialogue and billing studies, 470 remapped trace locations, the 4,156-case matrix and original recorded request prefixes. The previous partial checks remain at 38/42, 1/4, 3/4, 15/25 and 5/7. No new provider evaluation or submission occurred.

From `private/oro` use `python3 -IB forks/fork_2/analysis/v78-build/verify-Codex.py --frozen` to validate the versioned artifact and independent evidence. Run `bash forks/fork_2/analysis/v78-build/reproduce-Codex.sh` with the original peers and archives for the complete offline check. The optional argument `panels` omits the large historical run.
