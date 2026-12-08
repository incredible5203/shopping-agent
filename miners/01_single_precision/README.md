# Single-attribute precision

Current implementation: **`single_precision.verification_fsm.v25`**, an independent verification state machine.
The standalone submission candidate is [agent.py](agent.py): **560,390
UTF-8 bytes**, strictly below 900,000. Status: `development_candidate`.

The designated development base remains **`single_precision.v1`**;
[baselines/v1/agent.py](baselines/v1/agent.py) retains its original bytes and
SHA-256 `59e6db5f52f9dcc6a40efa2a792777cf60104db50dc7d3d0ee70a18aba712a0a`. This update reimplements its behavioral
requirements; it does not promote or overwrite the frozen base.

Source provenance and exact hashes are in [registry.json](registry.json).
Edit this family's source under `implementations/`, then rebuild this family:

```bash
python3 prepare_miners.py --families single_precision
python3 verify_strategy_delivery.py
```

The original mixed adaptive artifact and metadata are preserved in an immutable
snapshot bound by [refactor-control.json](../refactor-control.json). The builder
verifies that snapshot before any active output changes. Single and multi keep
their independent engines; the separately versioned mixed source retains its
own broad orchestration design. There are exactly three active families.

OpenRouter only; approved Haiku 5.5, Sonnet 5 and GPT-6 Luna roles, thinking OFF.
`ORO_MINER_MODEL_PIN` is the explicit approved-model pin for this implementation.
The reference agent's `SANDBOX_MODEL` does not select this miner's models.
Unsupported explicit miner pins/providers stop before calls. The historical
mixed control retains its original configuration contract and known defects.

See the [round-three plan](../../notes/wesley-round3-decisions.md) and
[implementation and validation record](../../notes/round4-remediation.md)
for earlier behavioral coverage, measurements and limitations. The
[semantic and recovery update](../../notes/semantic-recovery-update.md)
records grouped requirements, scoped revisions, result contracts and earlier
validation. The [branch-count decision](../../notes/miner-branch-counts.md)
records three families with two current review options in each family.
Offline checks do not
establish race performance, multi-hotkey originality clearance or server
acceptance. No live submission or automatic baseline promotion is implied.

## Two current review candidates

[agent.py](agent.py) retains this repaired architecture.
[agent_v1.py](agent_v1.py) is the independent alternative, built from
`implementations/single_precision/alternate.py`. The filename was explicitly
selected by the user; it is not the earlier reviewed v1 snapshot. That original
is preserved under `controls/reviewed_agent_v1/` with Git witnesses.
The [six-candidate manifest](../six-candidates.json) identifies the six current
review targets across three families. See the [current repair and validation record](../../notes/six-candidate-r18-remediation.md).
Build/check both slots with `python3 prepare_six_miners.py` after the active
source/artifact inputs are committed. Neither slot is automatically registered.
