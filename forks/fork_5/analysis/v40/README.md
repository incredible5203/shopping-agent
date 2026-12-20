# fork_5 v40 · 20 December 2026

[Version](../../agent_v40.py) · [Record](../../agent_v40.json) · [Decision](../../update-plan-agent-v40-Codex-2026-12-20.md) · [Generator and evidence](../v40-plan/README.md) · [Checks](source.json) · [Shared build](gates.json) · [Peer audit](audit.json)

Decision `1e6a41d87b669cde9315fe54532e16fc0a491dce` selects R. Implementation `abbe459dd02df9e8599607e96c58492c3d9497e6` is 899,664 bytes, SHA-256 `9db299bf9a00b9c060479f37dd0083b012cf6b3982f84dc69b03207626b3d58d`. The strict 900,000-byte bound leaves room for 335 bytes, 246 after the historical 89-byte insertion. [V39](../../agent_v39.py) and all preceding numbered sources and records remain intact.

## Behavior

[Interview.next_question](../../agent_v40.py#L8174) is the only method with a changed syntax tree. The layout-only change in CartLines saves 920 bytes. All 2,011 compiled units in that comparison match. The behavioral change adds 693 bytes. The local scope check recognizes a whole sentence asking to check a specific preference with the shopper. It accounts for surrounding item, budget and ending clauses and rejects unrecognized residue. The original request never changes. It reuses the direct-question check only for one item, several proposed labels and one available contact out of one. The field must be unique, named and unresolved. Earlier field duties, procedure reserves and contact limits remain in force.

A [paired trace](../v40-plan/causes.json.xz) illustrates a planter purchase. In both runs the planner supplies color and glaze. V39 asks both and the shopper asks to split the question. With no contact left, the script buys a 1,200-cent item with the wrong finish. V40 asks about glaze, learns the matte requirement and buys the correct 2,200-cent item. The different model request occurs after the shopper reply at call eight, during interpretation. The 24 trace pairs are a subset of the 72 product cases. The source and distribution drivers regenerate both the earlier control and the changed path. [Per-case decisions](../v40-plan/changes.csv) retain product and charge changes.

## Checks and boundaries

| Matched scripted panel | v39 | v40 |
|---|---:|---:|
| Product and preference wording | 60/72 | 72/72 |
| Additional request variations | 186/360 | 222/360 |
| Two-word properties | 120/256 | 152/256 |
| Duty controls including ordinary requests | 64/192 | 72/192 |
| Compound and corrective scope | 216/384 | 216/384 |
| Interface transfers | 6/39 | 6/39 |
| Resource pressure | 12/40 | 12/40 |
| Reconstructed tasks across three planner modes | 0/69 | 0/69 |

[Source](agent-panels.json) and [distribution](dist-panels.json) separately reproduce 1,733 records each, including 925 older records and 360, 256 and 192 additional records. Of the 176 changes, previously correct products were retained. No changed case spent an additional contact or model request. The additional observations can increase steps and input cost. Each panel is conditional on its script, and the same scenario may appear in several panels. The duty gain is limited to ordinary controls. Product grade alone does not establish approval or compliance.

[Source regression](agent-tests.json) and [distribution regression](dist-tests.json) retain the decision's 243 groups apiece. There are 221 direct matches, 20 comparisons normalizing instrumentation locations, a 32-part history check and a static comparison. The existing strict differences in `earlier`, `edges` and `panel` remain. Both files must reproduce all recorded group digests including the normalized records. The four private test files below passed 144 tests. The three configured models are present in the 63-entry [provider response](allowlist.json) retrieved for this build from the [public list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). The hard model spend limit remains 0.048855.

The common build compared 155 files. Its maximum unpublished structural and prompt Jaccards were 0.386472 and 0.836080. The independent audit covered 551 paths representing 529 distinct programs. All 1,138 definitions were reachable in that analysis. No new matching function, paragraph or identity appeared. The [input hashes](gate-inputs.json) and any [additional numbered copies](peer-copies.json) distinguish the inventories. The latter must match the measured distribution and its Git build exactly.

The previous 416 wrong purchases on 1,680 hard orders persist. The 36 missed topics on the new wording panel, gaps in refusal and contact handling and the ambiguous terminal schemas remain open. No live model evaluation, wallet operation or submission was performed. These results do not predict a race score.

## Reproduction

Run at the freeze commit from the private repository with Python 3.12 and assertions enabled. Use a disposable checkout to regenerate records. The simple verification reads the frozen inventory. The live option also checks current peers and can fail after another line advances. The old generator checks a private, isolated v39 snapshot during import. Each physical test injects the bytes of the named file. No downloaded agent code is executed.

```sh
H=forks/fork_5/analysis/v40
python3 -IB "$H/verify.py"
python3 -IB "$H/verify.py" --source dist/agent.py --live
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
for file in agent.py dist/agent.py
do
    python3 -IB "$H/verify.py" --source "$file" --full || exit 1
    python3 -IB "$H/panels40.py" "$file" "$D" || exit 1
done
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```

To revert the behavior use the preserved v39 release. Keep all frozen files unchanged.
