# R12 SINGLE execution and provenance record

Working directory: `/work/_tensor/oro/private/oro`.
All executed inference and tool calls are offline scripted mocks. No practice,
paid model, winner execution or network call was made.

The exact command templates, probe names and exit codes are in `results.json`.
The commands use `PYTHONDONTWRITEBYTECODE=1`,
`PYTHONPATH=/tmp/oro-private-test-deps` and `ORO_PARITY_ARTIFACTS=0`.
This dependency location is an execution environment, not a stored source
control dependency; Git exports are stored in this assessment's own `controls`.

For each of Kevin's fourteen named probes:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python notes/six-candidate-r12-assessment/single/run_published.py NAME > notes/six-candidate-r12-assessment/single/NAME.stdout 2> notes/six-candidate-r12-assessment/single/NAME.stderr
```

For Wesley `r18_s1_heldout_replies`, `r18_s2_heldout_budget`, and
`r18_s6_money_recovery`:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python notes/review-evidence/wesley-probes/round18-4ff492d/single/NAME.py > notes/six-candidate-r12-assessment/single/NAME.stdout 2> notes/six-candidate-r12-assessment/single/NAME.stderr
```

Finite independent controls:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python notes/six-candidate-r12-assessment/single/contrary_controls.py > notes/six-candidate-r12-assessment/single/contrary_controls.stdout 2> notes/six-candidate-r12-assessment/single/contrary_controls.stderr
```

All eighteen launches exited zero. The controls contain four current/Git7a
rank observations, twenty monetary actual-entrypoint observations, and four
native mocked-receipt observations. They print full JSON rows, do not prescribe
tool actions, and do not convert the output into new passing test assertions.
The original probes print their own result summaries; their script exit code
alone is not evidence that every depicted shopper goal completed.

`static-metrics.json` comes from an inspected stdin Python calculation:
import the current S0/S1 and exported Git7a modules, compare `len()` of each
runtime `PROTOCOLS`/`BOUNDARY` task string; percentage is
`100*(current/old-1)`. It separately parses each module with `ast`, compares
the complete `InferenceModelPolicy` class `ast.dump(...,
include_attributes=False)`, intersects literal string constants of length at
least60, and counts `len(text.split())` and `len(re.findall(r'\w+', text))`.
No model/tool method executes during module import. The resulting exact
strings and counts are retained, so they do not depend on a reviewer's
unspecified word/shingle normalization.

`results.json` was computed from fresh stdout. The approval grouping uses the
explicit slot/group/mode/steps/questions/inference fields. Budget eligibility
uses the original `expect BUY` label, separately from the actual `-> BUY`
outcome; money results are conditioned on a question containing
`Budget meaning only`. These labels describe these fixtures, not a general
accuracy dataset.

`before.json` binds86 original files at the start; `after.json` confirms all86
unchanged and records supplementary fixture/helper/test hashes. Current core
source/artifact hashes match reviewed Git4ff. The tracked worktree diff is
empty; only newly authorized assessment records are written. Supplementary
tracked inputs also equal HEAD. Public TF5/TF6 fixture hashes are bound
separately. `outputs.json` hashes all new outputs except itself.

The first inspection command used two paths without the `probes/` component
and `sed` exited2. Corrected paths were read before execution. That command was
an excluded file-inspection mistake, not a probe failure or repaired witness.
No raw failure, old review result or original fixture was overwritten.
