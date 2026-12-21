# fork_5 v52 release verification · 2026-12-21

[Decision](../../update-plan-agent-v52-Codex-2026-12-21.md) · [Frozen source](../../agent_v52.py) · [Manifest](../../agent_v52.json) · [Verifier](verify.py)

The [working source](../../agent.py) and distribution are byte-identical to the selected JLKU trial. Size is **899,862 UTF-8 bytes**. SHA-256 is `1e926356804a231820c3ef875b2824b3327327cf9b05d30cf001bcf47e41db60`. The strict limit permits 137 more bytes, or 48 including the 89-byte instrumentation allowance. No paid evaluation or submission was made. These are offline checks with scripted model interpretations.

## What changes

Only [CatalogNotes.note_changes](../../agent_v52.py#L4395) changes. A shopper removes the 12 cm maximum, then says “I no longer need a maximum height.” The earlier exact target is absent from the live facts. Previously, [drop_need](../../agent_v52.py#L4426) could then remove the remaining 5 cm minimum by field name alone. Before invoking that fallback, v52 checks a single change and a full line against the earlier deletion, the exact integer item, bound direction, field, numeric target and current facts. The comparison accepts the tested maximum/minimum aliases and requires a matching item suffix in multi-item requests. A newly active bound on the same side prevents suppression.

Only the repeated deletion is skipped. Independent additions, price, budget, stock and summaries still reach the existing handlers. A nonempty summary can advance the revision counter. First withdrawals, unrecognized wording, malformed owner references and multi-drop messages keep the previous behavior, including its limitations. The change neither supplies consent nor modifies inference settings.

## Evidence per physical file

| Matched checks | Result and interpretation |
|---|---|
| [State replay](agent-states.json) · [Distribution](dist-states.json) · [Case data](../v52-plan/wording-overlap.csv) | Existing 96 cases move from 60 correct to 96. Additional 162 move from 66 to 138. Replacement stress moves from 60 to 72 of 96. [Wording](../v52-plan/wording.csv) improves from 60 to 132 of 240. [Approval expiry](../v52-plan/consent.csv) improves from 156 to 160 of 160. No previously correct case is lost. Negative, short, compound or misassigned messages remain incomplete. |
| [New delivery probes](delivery.json) · [Generator](deliver52.py) | 216 matched states for v51 and each v52 file. Three products, two delivery paths, one or two owners, two directions and nine changes. The test enters the real reply and catalog ingestion methods with a scripted note interpretation. It records active requirements, approval due, budget, revision and dropped history. Correct states rise from 96 to 216. Changed product evidence, a new restriction and budget delivered together, a new same-side value, restoration, opposite edits and nonempty summaries all require renewed consent. A repeated unchanged limit preserves an existing grant. No actual order is sent in this probe. |
| [Visits](agent-visits.json) · [Distribution](dist-visits.json) · [Paired histories](../v52-plan/final-visits.csv) | Each physical file exactly matches the planned 240 visits, including the 24 unamended controls. In 216 injected visits the correct state count rises from 48 to 216. All 240 store action histories, outcomes, charges, contacts and steps agree with v51. Both score 100. Simulated spend is $7.253070 versus $7.310700 in v51. Cost rises in 66 visits and one visit adds a call. Peak remains $0.041780. The 32 failed orders remain concentrated in the degraded approval cases. An unrelated note can still suppress the final product question. |
| [Transfer](agent-transfer.json) · [Distribution](dist-transfer.json) · [Original histories](../v51-plan/routes.csv) | 774 sessions remain identical, including 261 correct orders, 64 correct refusals, 362 failed refusals and 87 open sessions. Both programs match 80 role probes, 144 schemas, 72 missed duties, 12 isolated and 52 interleaved visits, 144 product sessions, 58 additional instructions, 298 adverse or fault cases, 72 emergency states and two fee probes. |
| [Shared](agent-shared.json) · [Distribution](dist-shared.json) · [Dialogue](agent-dialogue.json) · [Distribution](dist-dialogue.json) | Eight shared groups and the 304 correction, 112 pressure/adverse, 192 combined and 64 omitted-role cases retain their complete v51 records. All 64 unresolved shared tools remain blocked, with all 64 visits still open. [Earlier limitations](../v51/README.md) remain. |
| [Source panels](agent-panels.json) · [Distribution panels](dist-panels.json) | Both executions agree with v51 on all 91 groups and 35,730 rows each. The targeted state gains above do not establish an increase in live shopping success. The panels overlap. |
| [History](agent-tests.json) · [Distribution](dist-tests.json) · [Strict differences](legacy52checks.py) | Both executions match on all 243 records. Of 241 ordinary groups, 210 match exactly, 17 differ only by source location and 14 retain the earlier strict differences. No new strict difference. The five location groups have 4,920 stationary references and 3,910 ten-line shifts. The nested group preserves 32 records, 1,079 continuation decisions, 64 predicates and the earlier strict stops. The historical comparison uses the same fixed 548 programs as v51. |

## Build and reproduction

[Code checks](source.json) retain all 1,138 reachable definitions. Three configured models appear among 63 entries in the fresh [provider list](allowlist.json) from [ORO](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). Episode ceiling is $0.048855. The [builder](gates.json) and [input hashes](gate-inputs.json) cover 181 comparisons. Highest unpublished structural and prompt similarities are 0.379320 and 0.796130. The [separate audit](audit.json) covers 577 paths and 553 distinct programs with no new identical private function or paragraph, unparsed program or unreachable change. All 144 private offline tests passed.

From private/oro in an isolated checkout of this release with Python 3.12 and the private test dependencies, run the verifier first. Full historical and panel replay rewrites the local ledgers, so use a disposable checkout. A live peer comparison is used before freezing. Use the retained inventory when other lines have since advanced.

```sh
set -e
P=forks/fork_5/analysis/v52
python3 -IB "$P/verify.py"
T="$(mktemp -d)"
LAB="$T/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$LAB"
python3 -IB "$P/deliver52.py"
for FILE in agent.py dist/agent.py
do
    for PART in states visits transfer shared dialogue
    do
        python3 -IB "$P/replay52.py" "$FILE" "$LAB" "$PART"
    done
    python3 -IB "$P/exercise52.py" "$FILE" --checkpoint "$T/history" --workers 5
    python3 -IB "$P/panels52.py" "$FILE" "$LAB" "$T/panels" --workers 5
done
python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
python3 -IB "$P/verify.py"
```
