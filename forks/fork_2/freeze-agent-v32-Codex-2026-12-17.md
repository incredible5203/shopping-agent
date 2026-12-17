# Fork 2 v32 evaluation freeze

December 17, 2026 · [Immutable source](agent_v32.py) · [Version record](agent_v32.json) · [Local gate](dist/gate-v32.json) · [Build record](build-log-agent-v32-Codex.md) · [Independent evidence](analysis/v32-build/README.md)

U33 freezes the v32 development source and distribution at `5cc2794cb2665d91fdb53fc29f2acbb8caddb561`. Both copies and the immutable version contain 899,817 UTF-8 bytes with SHA-256 `1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c`. The strict limit permits 182 additional bytes. The earlier v31 development source remains identifiable at `238619bab`. It never received a freeze. The explicit version selection preserves the version requested for this baseline.

The build audit reproduced the committed result before freezing. The builder's report matched the development report across all 33 comparisons and all other fields. Maximum unpublished structural and prompt similarities were 0.322973 and 0.710493. The separate team comparison reported zero additional overlap after public material was accounted for.

**Evaluation baseline only.** The previous absolute safety checks still failed on four offer paths and 50 stock paths. Those include six paths with unauthorized cart writes after cancellation. Independent budget revision errors also remain. This operation performed no new paid evaluation, registration or submission.

Verify from `private/oro` without rewriting a version.

```bash
set -euo pipefail
F=forks/fork_2
echo "1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c  $F/agent_v32.py" | sha256sum -c -
test "$(wc -c < "$F/agent_v32.py")" -eq 899817
for file in agent.py dist/agent.py
do
    git show "5cc2794cb:$F/$file" | cmp - "$F/agent_v32.py"
done
cmp "$F/dist/gate-v32.json" "$F/analysis/v32-build/build-Codex.json"
```
