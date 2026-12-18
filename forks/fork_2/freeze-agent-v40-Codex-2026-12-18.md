# Fork 2 v40 evaluation freeze

December 18, 2026 in Berlin · [Immutable source](agent_v40.py) · [Metadata](agent_v40.json) · [Freeze gate](dist/gate-v40.json) · [Build record](build-log-agent-v40-Codex.md) · [Verification](analysis/v40-build/README.md)

**U41 is frozen for evaluation. Submission remains blocked.** The artifact is 898,449 bytes with SHA-256 `4f88b9cc3323f88fcb54e79c85dcd0531872e1904c5a992438fe5d77d6f52ffc`. It saves 65 bytes from [v39](freeze-agent-v39-Codex-2026-12-18.md) and leaves 1,550 usable bytes below the strict limit. The [approved combination](analysis/v40-plan/refined-Codex.json), working source, distribution and version file agree byte for byte.

The implementation and recorded build commit are both `0876f19a1222bdb960dfdcf0ab5e11faf40a56c3`. The official builder passed 44 comparisons during development and 46 at freeze. The comparison count was the only change in the gate report. The [input inventory](analysis/v40-build/corpus-Codex.json) verifies the original comparison inputs. The [evidence audit](analysis/v40-build/audit-Codex.json) gives the same result for the installed and frozen artifacts.

All 44 planning reports reproduced. One initial observer comparison stopped before completion. The unchanged rerun and three isolated repetitions on each of three artifacts agreed with the pinned expectations. The cause of the initial mismatch remains unconfirmed. The 408 planned permission paths and the 128 further permission paths passed. Recorded comparisons retained 51 v29 wins and 201 v24–27 wins, with eight unresolved earlier histories.

The [additional study](analysis/v40-build/additional-Codex.json) improved from 498 to 712 of 756 paths. It retained every previously clean public trace. Correct purchases rose from 346 to 354. There were 22 unapproved payment paths and seven prohibited edit paths, with no overlap. Other failures concern incomplete choices and preparation. The 132 additional simulated model requests reflect extra work while blocking unsafe actions. Live performance and cost are unknown. No paid evaluation, registration or submission accompanied this freeze.

Run in Bash from `private/oro` with CPython 3.12 and assertions enabled.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v40-build
echo "4f88b9cc3323f88fcb54e79c85dcd0531872e1904c5a992438fe5d77d6f52ffc  $F/agent_v40.py" | sha256sum --check
git show "0876f19a1:$F/agent.py" | cmp - "$F/agent_v40.py"
git show "0876f19a1:$F/dist/agent.py" | cmp - "$F/agent_v40.py"
python3 -IB "$T/audit-Codex.py" --snapshot "$F/agent_v40.py" | cmp - "$T/audit-Codex.json"
```
