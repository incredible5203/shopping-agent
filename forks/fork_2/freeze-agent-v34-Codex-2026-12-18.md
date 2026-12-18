# Fork 2 v34 evaluation freeze

December 18, 2026 in Berlin · [Versioned source](agent_v34.py) · [Version record](agent_v34.json) · [Gate](dist/gate-v34.json) · [Development build](build-log-agent-v34-Codex.md) · [Independent checks](analysis/v34-build/README.md)

**U35 is frozen for evaluation. Submission remains blocked.** The version file matches the working source and distribution in build commit `c1076dc423f045bb644b4fcd664b70d7a02ded44` and the independently regenerated DCIS source. All contain 899,816 UTF-8 bytes with SHA-256 `8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25`. The strict 900,000-byte limit leaves 183 usable bytes. [Frozen v33](freeze-agent-v33-Codex-2026-12-18.md) remains unchanged.

The official builder passed the local gates. Its comparison set grew from 35 at development to 36 at freeze. Only the comparison count changed in the gate report. The [development audit](analysis/v34-build/audit-Codex.json) registered the hashes of 23 reports reproduced on the installed bytes. The local team comparison returned `worst 0`. Historical replay stopped after eight inherited mismatches across v24 and v25. The 74 v29 recordings matched all prior requests, actions and 51 recorded wins. There was no new paid evaluation, qualification measurement, registration or submission.

The three new stores preserved every previously successful public trace. Candle orders improved from 24 to 38 clean outcomes of 40. Two compound replies still resulted in a prohibited 837-cent payment. Ottoman recovery improved from 74 to 103 of 141, with 30 prohibited charge paths and eight prohibited edit paths remaining. Journal selection improved from 124 to 204 of 260, with 56 prohibited charges remaining. These are separate simulated checks. They do not measure main-race incidence.

## Verify the immutable snapshot

Run from the `private/oro` Git root. The following comparison reads the original Git objects and does not invoke the freezer.

```bash
set -euo pipefail
F=forks/fork_2
echo "8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25  $F/agent_v34.py" | sha256sum -c -
test "$(wc -c < "$F/agent_v34.py")" -eq 899816
for file in agent.py dist/agent.py
do
    git show "c1076dc42:$F/$file" | cmp - "$F/agent_v34.py"
done
python3 -IB - "$F" <<'PY'
import json, sys
from pathlib import Path
from hashlib import sha256
root = Path(sys.argv[1])
raw = (root/"agent_v34.py").read_bytes()
version = json.loads((root/"agent_v34.json").read_bytes())
gate = json.loads((root/"dist/gate-v34.json").read_bytes())
assert version["version"] == 34 and version["source"]["same_bytes_as_artifact"]
assert version["artifact"] == dict(bytes=len(raw), sha256=sha256(raw).hexdigest())
assert version["source"]["sha256"] == gate["artifact_sha256"] == version["artifact"]["sha256"]
assert version["gates"]["ok"] and gate["ok"] and gate["artifact_bytes"] == len(raw)
assert version["gates"]["report"] == str(root/"dist/gate-v34.json")
assert not version["submissions"] and not version["paid_evaluations"]
assert version["build_commit"] == "c1076dc423f045bb644b4fcd664b70d7a02ded44"
PY
```
