# Fork 2 v28 freeze

December 17, 2026 · [Immutable source](agent_v28.py) · [Version record](agent_v28.json) · [Local packaging gate](dist/gate-v28.json) · [Residual review](review-agent-v28-residual-Codex-2026-12-17.md)

The user requested preservation of the current revision before v29 planning. U29 is the integrated [v28 build](build-log-agent-v28-integration-Codex.md). Its frozen file contains exactly 893,601 bytes with SHA-256 `47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08`. The working and distribution files match at the source commit `aabed4ce0a3d29106e601a9bbd2f9fd4124661c8` and at `e61fb577e7511a98628d58ab822d47d75eb91d72`, the repository head recorded by the official freezer. No later diagnostic change is included.

The official builder passed the size, entry point, static, identity, explanatory text and similarity checks. It compared 29 artifacts. Only the comparison count and similarity list differ from the [integration report](analysis/v28-integration/build-Codex.json), which compared 28. The worst unpublished structural and prompt Jaccard values remain 0.324088 and 0.715408. The [offline gate results](analysis/v28-integration/combined-gates-Codex.json) and independent residual audit remain tied to these bytes.

**Use as an evaluation baseline only.** The simulated stores exposed unauthorized payments and cart changes. This freeze does not resolve them or authorize release. No submission, paid run or remote acceptance is recorded.

Run from `private/oro` to verify the immutable copy without writing a version.

```bash
set -eu
F=forks/fork_2
echo "47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08  $F/agent_v28.py" | sha256sum -c -
test "$(wc -c < "$F/agent_v28.py")" -eq 893601
for rev in aabed4ce0 e61fb577e; do
  for source in agent.py dist/agent.py; do
    git show "$rev:$F/$source" | cmp - "$F/agent_v28.py"
  done
done
python3 -IB "$F/analysis/v28-residual/audit-Codex.py"
```
