# Reproduction commands and adapters

Work directory: `/work/_tensor/oro/private/oro`.

Every execution uses `PYTHONPATH=/tmp/oro-private-test-deps`, `PYTHONDONTWRITEBYTECODE=1`, `ORO_PARITY_ARTIFACTS=0`, and Python `-B`. No dependency installation or network request is performed. Existing inspected harnesses substitute scripted proxies before the agent entrypoint.

```sh
python3 -B notes/six-candidate-r12-assessment/multi/run_published.py
python3 -B notes/six-candidate-r12-assessment/multi/focused.py
python3 -B notes/six-candidate-r12-assessment/multi/fence_order.py
python3 -B notes/six-candidate-r12-assessment/multi/run_published.py --child /work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/own/exp8c_trace.py
python3 -B notes/six-candidate-r12-assessment/multi/reserve_steps.py
python3 -B -m pytest -q tests/test_multi_specialization_policy.py --junitxml=notes/six-candidate-r12-assessment/multi/native-specialization.xml
```

Each command's stdout/stderr is captured separately: `published-runner.*`, `focused.*`, `fence-order.*`, `frontier-repeated-cart.*`, `reserve-steps.*`, `native-specialization.*`. `published-commands.json` records the five individual published-script commands, script hashes, return codes, elapsed time and explicit path-only adaptation. The child changes its working directory to the original script's directory for relative read-only imports. The parent launch directory is the private root.

`run_published.py` **does not execute `restore_old_agents.sh`**. Its child reads the original script and changes only historical control-path expressions in memory. Those paths point to this new directory's `controls/`: exact `git show 7a65782:miners/02_multi_optimizer/agent.py` and `agent_v1.py` bytes, with duplicate historical aliases where the scripts require them. No original probe file changes. Current target paths remain the actual reviewed generated entrypoints, whose hashes equal the native sources and `4ff492d` artifacts.

The first command launches only:

- Kevin `own/e2_message_desc_e2e.py` — 30 current/old/no-approval pairs.
- `fork_a/c4_lower_e2e.py` — 32 current/old lower-negation cases.
- `own/w1_withdrawal_length.py` — two current two-item prompt traces.
- `own/w3_maxlength.py` — 36 current/old/schema-length cases.
- `own/p14c_pinned.py` — eight pinned/unpinned local binding cases.

The separate `exp8c_trace.py` command supplies one actual M1 repeat-cart trace. `focused.py` supplies 98 native cases (48 source-argument/keep-value pairs, 30 fresh money/correction/contrary cases, 16 informative source-resolution cases and four metadata-contract pairs). `fence_order.py` supplies six actual pinned inference-order controls. `reserve_steps.py` supplies eight concrete message/step traces. This is 221 actual entrypoint episodes, including old controls, plus 25 distinct native specialization pytest cases. It is not a combined accuracy score and not the full earlier corpus.

`before.json` authenticates every original tracked input at the starting assessment HEAD. `identities-lineage.json` authenticates reviewed target equality, historical controls and native AST comparisons. The final preservation record checks the starting original files again; newly written records are authenticated in `manifest.json`.
