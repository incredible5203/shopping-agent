# Single-attribute precision

Current implementation: **`single_precision.verification_fsm.v2`**, an independent verification state machine.
The standalone submission candidate is [agent.py](agent.py): **119,033
UTF-8 bytes**, strictly below 900,000. Status: `development_candidate`.

The designated development base remains **`single_precision.v1`**;
[baselines/v1/agent.py](baselines/v1/agent.py) retains its original bytes and
SHA-256 `59e6db5f52f9dcc6a40efa2a792777cf60104db50dc7d3d0ee70a18aba712a0a`. This update reimplements its behavioral
requirements; it does not promote or overwrite the frozen base.

Source provenance and exact hashes are in [registry.json](registry.json).
Edit the independent source under `implementations/`, then rebuild this family:

```bash
python3 prepare_miners.py --families single_precision
python3 verify_strategy_delivery.py
```

The mixed adaptive artifact and its metadata are preserved by
[refactor-control.json](../refactor-control.json). The selected-family builder
does not rewrite that control. Each replacement has its own state, scheduling,
inference protocol and terminal checks; it does not embed the old common engine.

OpenRouter only; approved Haiku 5.5, Sonnet 5 and GPT-6 Luna roles, thinking OFF.
`ORO_MINER_MODEL_PIN` is the explicit approved-model pin for this implementation.
The reference agent's `SANDBOX_MODEL` does not select this miner's models.
Unsupported explicit miner pins/providers stop before calls. The preserved
mixed control retains its earlier configuration contract and known defects.

See the [round-three plan](../../notes/wesley-round3-decisions.md) and
[implementation and validation record](../../notes/independent-family-remediation.md)
for behavioral coverage, measurements and limitations. Offline checks do not
establish race performance, multi-hotkey originality clearance or server
acceptance. No live submission or automatic baseline promotion is implied.
