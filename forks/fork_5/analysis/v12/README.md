# fork_5 v12 · Implementation and verification · 18 December 2026

[Decision](../../update-plan-agent-v12-Codex-2026-12-18.md) · [Frozen control](../../agent_v11.py) · [Working source](../../agent.py) · [Distribution](../../dist/agent.py) · [Build checks](build12.py) · [Verifier](verify.py)

The reference is the v11 freeze at `0888bc6b374c8ea691e05ea678020658ab5d0edb`. The [decision evidence](../v12-plan/README.md) is pinned at `47017551b5a6ba06608b60fef222b50ecdf18d99`. The candidate has 861,743 UTF-8 bytes and SHA-256 `c6fb1f4a1736df9ee4b3a1426c406647f1aa4fbc087bdd6b945bf1de2fc57901`. It grew by 2,927 bytes from v11 and leaves 38,256 bytes under the exclusive 900,000-byte limit.

## Decisions on the execution path

- [CartGate.approval_barred](../../agent.py#L11192) recognizes a complete shopper clause prohibiting an approval request. [Runtime.act](../../agent.py#L2129) checks the outbound question at the ask tool, including interview and direct calls. Ordinary product and address questions can still pass. [Runtime.dispatch_issue](../../agent.py#L2108) stops a purchase when the prohibition conflicts with an approval duty, including the supported explicit instruction when the brief omits that duty. Refusal and pending-payment protection remain in place.
- [CartGate.approval_context](../../agent.py#L11443) checks the duty, shopper text, current basket, available messages and finishing reserve. The new generic label applies to the proposal check. The original prompt path retains its narrower scope. [CartGate.simple_permission](../../agent.py#L11520) requires a complete recognized proposal, checking an amount against the current total and currency and a named product against the sole one-unit line. [CartGate.gate_message](../../agent.py#L11554) withholds disputed proposals in the covered context before transmission. The earlier reply, receipt, stock and final dispatch checks still decide whether the order may proceed.
- [CartGate.collect_fields](../../agent.py#L10708) binds short final conditions to a single observed owner before cart edits or approval. A supported mandatory clause survives a missing key. Only an exact full material phrase in a compatible group can support the narrow fallback. A quoted exact key still needs direct evidence. A contradictory short requirement or ambiguous key supplies no permission to pay. This change keeps the existing invalidation and field checks.

## Independent cases and implementation refinements

[33 new cases](independent.json) compare v11, the selected disposable trial and the build. The [runner](independent.py) uses a separate shopper, material and message combinations, two catalogs and direct dispatch probes. The entrypoint trace for an amount-first question visits all seven changed methods. The direct-tool probes count transmitted actions. The higher-level caller normally updates the interview message counter.

| Difference from the selected trial | Cause and resolution |
|---|---|
| Three legitimate purchases restored | The material fallback saw the trailing message cap where the field parser saw the requirement. They now use the same clause list. A numeric quantity in a title-only or priced proposal could be parsed as a price. The build matches the full one-unit title and checks the quoted total independently. The wrong title, two units, extra transaction and foreign currency controls still stop. |
| Three purchases stopped | Two conflicting short requests, one followed by a mandatory clause, could lose the first value. Two differently capitalized keys could drop the condition. Both ambiguities now prevent verification. Repeating the same condition remains valid. |
| One further contact blocked | A short approval question had no basket noun. The dispatch check recognizes the standalone question under the explicit prohibition. Three ordinary questions still pass. |

Of 26 new entrypoint runs, nine pay and 17 leave. Eight valid v11 payments remain and one amount-first case recovers. Fourteen disputed payments stop. The seven direct checks block four approval attempts. A further mixed listing test exercises a regression discovered by the historical `two-keys` assertion. The first implementation marked the entire category unresolved when one listing supplied two spellings of a requested key. Reintroducing that rule blocks an eligible second listing. The build withholds evidence only for the ambiguous listing. It buys two units of the independently verified alternative after approval and a live read, as v11 did. The strict historical assertion passes again. All 34 cases are separate from the planned ledger.

## Original schedules and historical differences

[Run evidence](behavior.json) records the source, suite digests, counts, projections and exact comparison failures. [exercise12.py](exercise12.py) executes the chosen file on the original synthetic transports and compares full rows against the selected trial. It rebuilds the [3,350 paired rows](../v12-plan/effects.csv) with the actual results. The stored trial variants and frozen v11 controls remain unchanged. Scenarios recur across schedules.

| Coverage | Outcome on this build |
|---|---|
| 564 entrypoint histories | In 66 approval controls, ten purchases survive, four recover and 17 disputed purchases stop without sending their proposed questions. The remaining 35 stay refused. The 80 alternate stores retain eleven successes and recover one. One unresolved payment and one deliberate deadline expiry remain open. The 99 older store and dialogue controls retain their outcomes. Other groups cover 28 guidance contrasts, 25 v11 cross-checks, 24 v6 controls, 216 property histories and 26 extra field probes. |
| 216 property histories | All 126 previously verified purchases remain. Of 15 unsupported purchases, three recover with suitable products and twelve stop. Totals are 129 verified, 69 held, 18 missed and zero unsupported. In the separate 26 field probes, eight payments stop. One short polite request lacking a recognized key still permits an unsupported order. |
| 2,786 downstream histories | Twelve schedules reproduce. The 180 ignored-guidance cases share one amount-first pattern. All 180 change from an avoidable refusal to a correct order on supplied choices. The other 2,606 decisions retain the v11 histories. The 540-case literal schedule supplies favorable product choices. It cannot estimate a real score. |
| Additional controls | Twelve of 16 direct and interview probes block an approval contact. Four unrelated contacts remain. Ten receipt revisions reproduce. The five boundary groups in the run record contain 69 cases with two newly prevented purchases and seven changes confined to internal checks. |
| Resources across the paired ledger | No case adds a shopper message. Nine original property cases and eight extra field cases use one additional scripted request each. Ten histories add one current-offer read, five ending in a payment and five in a refusal. The peak simulated spend is 48,600 microdollars under the 48,855 ceiling. |

Eight of ten strict historical comparisons pass, including the 8,091 and 2,612 decision records, 105 reader and 57 stock checks. The product suite is compared separately above. The two exact mismatches are preserved with their original failure locations.

- The earlier combined test stops at v6 `unrelated-instead`. The original question goes out in full and the refusal, call and contact counts remain. Independent continuation verifies the remaining controls and all 1,079 actual decisions. Of 270 earlier fixed projections, 64 change eligibility to rewrite, with no change in basket verdict.
- In the boundary comparison, `blank` and `counter` now leave after inadequate or contradictory product evidence. Seven other traces differ only in checks. The verifier compares every row with the reviewed outcome and requires the original strict failures to stay visible.

## Build and release limits

The [shared builder](gates.json) compared 93 other artifacts. The highest structural and prompt Jaccard scores against unpublished artifacts were 0.419058 and 0.886434. Size, entrypoint, security, identity, explanatory text and similarity checks passed. The [input hashes](gate-inputs.json) include this candidate. The [reachable audit](audit.json) covers 489 paths and 465 distinct hashes. All 1,126 functions are reachable. There are no new normalized function or long passage matches beyond shared public inheritance. The local checks do not predict the platform's similarity decision. The [OpenRouter model list](allowlist.json) from the public ORO inference endpoint at build time contains all three retained models among 63 entries. No archived winner was executed.

The [fixed-state projection](../v12-plan/projection.json) checks 540 v10 histories. Under either reconstructed duty label, five of 137 prior questions simplify and 132 are withheld. The historical model state is unknown. A changed proposal ends reuse of the recorded exchange. This exercise cannot measure later replies or recoveries, real charges, latency or a v12 score. Release remains on hold. There was no v12 paid evaluation or submission. Basket reconciliation, minimum-price coverage, broader field interpretation, timing and uncertain settlement remain separate work.

## Reproduction

Run from the private repository root. Full verification executes the behavioral suite again. The live option also checks every comparison input against the build snapshot and will report changes to other work. The four private test modules passed 144 tests.

```sh
python3 -IB forks/fork_5/analysis/v12/verify.py --source dist/agent.py --live
python3 -IB forks/fork_5/analysis/v12/verify.py --full --workers 4
python3 -IB forks/fork_5/analysis/v12/build12.py audit
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
