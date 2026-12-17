# Fork 2 v29 evaluation freeze

December 17, 2026 · [Immutable source](agent_v29.py) · [Version record](agent_v29.json) · [Freeze gate](dist/gate-v29.json) · [Build](build-log-agent-v29-Codex.md) · [Offline audit](analysis/v29-build/audit-Codex.json)

U30 preserves the v29 development build for the requested paid evaluation. It contains exactly 895,921 bytes with SHA-256 `d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014`. The original source commit is `da4a2e5dd2c58f61414d58ade9993ae8a7fd575c`. The official freezer recorded repository head `3714ddfa0fc57a7a2297aa987a26ecfe7cfe1426` after a concurrent fork 4 commit. The entire fork 2 tree is identical across those two commits. Both source files and both distributions match the frozen copy. The paid launcher uses the original source commit and verifies the freezer head independently.

The local packaging gate passed against 29 artifacts. Only the two Jaccard scores against the updated `other_fork.fork_4.dist` entry changed from the [development report](analysis/v29-build/build-Codex.json). The worst unpublished scores remain 0.323732 for structure and 0.715408 for prompt text. The independent build checks were verified again before freezing. No earlier version file or record changed.

**Evaluation only.** The safety cases in the [build record](build-log-agent-v29-Codex.md) remain open. No submission or service acceptance is implied. The immutable version record reflects the freeze instant. Later evaluation results belong in the [fork index](README.md) and their own report.

To check the frozen copy from `private/oro` without rerunning the freezer, use the following commands.

```bash
set -eu
F=forks/fork_2
echo "d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014  $F/agent_v29.py" | sha256sum -c -
test "$(wc -c < "$F/agent_v29.py")" -eq 895921
git diff --exit-code da4a2e5dd 3714ddfa0 -- "$F"
for rev in da4a2e5dd 3714ddfa0
do
    git show "$rev:$F/agent.py" | cmp - "$F/agent_v29.py"
    git show "$rev:$F/dist/agent.py" | cmp - "$F/agent_v29.py"
done
```
