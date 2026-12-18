# fork_5 v13 · Implementation and verification · 18 December 2026

[Decision](../../update-plan-agent-v13-Codex-2026-12-18.md) · [Frozen control](../../agent_v12.py) · [Working source](../../agent.py) · [Distribution](../../dist/agent.py) · [Build checks](gates.json) · [Behavior](behavior.json)

The control is v12 at `4f00ca33ec554310d3c852b5851583659183705d`. The [plan and original evidence](../v13-plan/README.md) are pinned at `89cd146c7e02ed863f37252fac269dce04d65590`. The [source measurements](source.json) cover each step from 861,743 to 866,701 bytes. The build adds 4,958 bytes and leaves 33,298 bytes under the exclusive 900,000-byte limit. SHA-256 is `10e8446d2eab65b2ac18cd942e949a9884d69b1f73780951f25c14532809b5a4`.

## Six changed methods

- [CartGate.order_view](../../agent.py#L10655) checks the budget unit against observed units, including multiword labels. [CartGate.quote_matches](../../agent.py#L11038) trims trailing whitespace for the currency scan and checks a detected code or sign against the known order unit. The same predicate checks the proposal and receipt. [Runtime.offer_matches](../../agent.py#L2039) checks the primary and parallel live currency fields using trimmed ASCII spelling and case. There is no exchange rate or major-to-minor conversion. The old treatment of a shop with no currency evidence remains. A changed full projection can still invalidate a sparse read.
- [CartGate.simple_permission](../../agent.py#L11560) accepts constrained, complete total-first questions and includes the ordinary spellings of totaling and totalling. It checks the current order, exact amount, unit, purpose and optional reply instruction before simplifying. Shopper approval, receipt validity, current price, quantity, availability and the final dispatch checks still apply.
- [CartGate.collect_fields](../../agent.py#L10710) evaluates missing material evidence per listing. A matching description can support a bounded final request. A prohibited material requires an explicit alternative with no conflicting sibling evidence. [Loom.reconsider_edit](../../agent.py#L14852) allows local advice when a stale summary conflicts with a supported final requirement or reverses an explicit exclusion. It retains checks on other requirements, prior discussion, basket state, stock, price, owner, quantity and time. The model still proposes the edit and the shop must confirm it.

## Additional evidence required before the freeze

The first build reproduced the planned 866,093-byte trial, SHA-256 `149c503b93f9149a78204382722f9a7b5cb1a8953996ec882788d616ca6439ce`. It reproduced the primary ledger. A new counterexample exposed a safety gap. The text “unknown” is one word and differs from “nylon”. The trial treated that difference as proof of a suitable alternative, allowing advice and approval at 14 GBP for two items with no demonstrated material. The same test applies to direct choices. A negative clause alone cannot establish what an uncertain composition contains.

The [independent driver](exclusion13.py) runs 37 alternatives through both direct and advised orders. It compares the control, the planned trial, a closed material vocabulary and the build. The [74 cases per program](exclusions.json.xz) include missing, conflicting, mixed, unreported and ordinary material values across four properties. Each case checks actual cart identity and quantity on payment, contacts, terminal actions, steps and spend. These cases are separate from the primary ledger.

| Program | Supported direct purchases | Supported purchases after advice | Unsupported direct purchases | Unsupported purchases after advice |
|---|---:|---:|---:|---:|
| v12 | 9 | 0 | 28 | 0 |
| Planned trial | 9 | 9 | 21 | 21 |
| Closed vocabulary | 2 | 2 | 0 | 0 |
| v13 | 9 | 9 | 0 | 0 |

The final 608 bytes change only the exclusion check in `collect_fields`. It now withholds evidence for explicit placeholder, uncertainty and mixture labels. All 18 supported orders retain the trial histories. The other 56 end in refusal without an approval contact. Restricting every alternative to the short material vocabulary lost 14 supported purchases, including valid construction methods. The added guard is lexical. Unseen status labels, synonyms, multiple owners, nonfinal conditions and complex descriptions remain limitations.

## Replay of the distribution

[exercise13.py](exercise13.py) binds every selected-program run to the requested file. The 32 groups of tests include the [3,559 primary pairs](../v13-plan/effects.csv), 33 additional currency cases, the 74 new exclusion cases and earlier controls. The primary ledger matches exactly. The runner compares trace lines after the known six-line insertion and rechecks the historical drivers before rebinding their source-dependent digests. The [verification script](verify.py) checks the archived results and their connection to the frozen build.

- In 216 property cases, 129 previously verified purchases remain and six recover. There are 69 holds, 12 feasible refusals and zero unsupported purchases under that grader. Both the missing material and the explicit prohibition regressions now stop unsupported purchases.
- In the 33 currency cases, conflicting payments fall from 12 to zero. All four permitted payments occur. Among 97 other approval cases, nine previous payments remain, 23 recover, two wrong-unit payments stop, 62 remain refusals and one reaches an unresolved payment. That case has a single attempted purchase and no second terminal action. It receives no success credit.
- The 12 downstream schedules retain all 2,786 decisions. The 16 contact, ten revision and 34 independent v12 controls reproduce. Eight of ten historical comparisons match exactly. The earlier combined comparison and the boundary comparison still fail at their recorded locations. The former retains the v6 full wording and refusal. Separate continuation checks all 1,079 actual decisions. Among the 69 boundary cases an explicit exclusion now also blocks payment. [Earlier product and quote differences](../v13-plan/residual.json) remain visible.
- In the partial reconstruction of 137 historical approval proposals, 14 qualify for simplification and 123 remain withheld. V12 allowed five. The reconstruction stops before dispatch. Shopper responses to a changed request and a live score are unknown.
- The primary ledger contains 98 changed action sequences and 92 changed model requests. The scripted totals move from 30,968 to 30,979 steps, 8,627 to 8,692 calls, 3,303 to 3,316 contacts and 8,672,600 to 8,737,600 microdollars. The maximum simulated debit including uncertain exposure is 48,600 against the unchanged 48,855 ceiling. Store variants and repeated tasks preclude a score estimate.

## Build and release limits

The [shared builder](gates.json) recorded 95 comparisons. The highest structural and prompt Jaccard scores against unpublished artifacts were 0.417468 and 0.886434. Size, entrypoint, security, identity, explanatory text and similarity checks passed. The [input hashes](gate-inputs.json) include this candidate. The [source audit](audit.json) covers 491 paths and 467 distinct hashes, with all 1,126 functions reachable and no new normalized function or long passage matches beyond shared public inheritance. The archived winners were read as source only. The [public provider list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) was [captured during the build](allowlist.json). All three configured models are present among 63 entries.

Release remains on hold. The previous paid evidence belongs to v10. This build has no paid evaluation or submission. Before release, examine successful decisions and vetoes on independent interfaces, check real model behavior, time, full-run spend including validator charges, qualification and main-race performance. Basket reconciliation, minimum-price coverage, broader field interpretation and uncertain settlement remain separate work.

## Reproduction

Run from the private repository root. Full mode executes the behavioral suite again. Live mode compares the current peer inventory with the build snapshot and will report later changes. The four private test modules passed 144 tests.

```sh
python3 -IB forks/fork_5/analysis/v13/verify.py --source dist/agent.py --live
python3 -IB forks/fork_5/analysis/v13/verify.py --full --workers 5
python3 -IB forks/fork_5/analysis/v13/build13.py audit
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
