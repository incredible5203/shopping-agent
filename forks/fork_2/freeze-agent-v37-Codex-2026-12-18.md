# Fork 2 v37 evaluation freeze

December 18, 2026 in Berlin · [Immutable source](agent_v37.py) · [Metadata](agent_v37.json) · [Official gate](dist/gate-v37.json) · [Build record](build-log-agent-v37-Codex.md) · [Verification](analysis/v37-build/README.md)

**U38 is frozen for evaluation. Submission remains blocked.** The source and distribution at commit `bcc02d3d113989c1b389ad22416788391b60b6ab`, the approved trial and the version file match at 898,940 bytes, SHA-256 `5712d5125cf766a238f999954f699a75b87fe45d6af5124be80db79d11ce7922`. The strict limit permits 1,059 additional bytes. The local gate passed 38 comparisons and reproduced the build report. [Frozen v36](freeze-agent-v36-Codex-2026-12-18.md) remains unchanged.

The pre-freeze audit checked all 24 development comparisons against their original results. The snapshot audit independently checked the file against the regenerated proposal. The existing 4,156-path comparison recorded 3,519 clean outcomes. On the 598 additional paths, 564 were correct and 255 approved orders were retained. Thirty paths charged without authority and nine made prohibited edits, with five in both sets. These are local simulation results. No paid evaluation, registration or submission accompanied this freeze.

Run in Bash from `private/oro` with CPython 3.12 and assertions enabled.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v37-build
echo "5712d5125cf766a238f999954f699a75b87fe45d6af5124be80db79d11ce7922  $F/agent_v37.py" | sha256sum --check
git show "bcc02d3d1:$F/agent.py" | cmp - "$F/agent_v37.py"
git show "bcc02d3d1:$F/dist/agent.py" | cmp - "$F/agent_v37.py"
cmp "$F/dist/gate-v37.json" "$T/build-Codex.json"
python3 -IB "$T/audit-Codex.py" --snapshot "$F/agent_v37.py" | cmp - "$T/audit-Codex.json"
```
