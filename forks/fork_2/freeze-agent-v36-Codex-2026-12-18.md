# Fork 2 v36 evaluation freeze

December 18, 2026 in Berlin · [Immutable source](agent_v36.py) · [Version metadata](agent_v36.json) · [Gate](dist/gate-v36.json) · [Build record](build-log-agent-v36-Codex.md) · [Independent verification](analysis/v36-build/README.md)

**U37 is an evaluation snapshot. Unapproved purchases and cart edits still block submission.** The version number is explicitly 36. The previous working version was v35 at `d16f1d28c`. It remains available through its Git objects. [Frozen v34](freeze-agent-v34-Codex-2026-12-18.md) and its gate and metadata are unchanged.

The official builder recorded commit `82ca497d24f924d12b184bc0794de9917a345540`. The source commit is `96316515ecad4c7ae683e83b0a5b280bd86ca5fc`. A concurrent fork_4 commit advanced HEAD while the builder ran. The full fork_2 tree is identical in both commits. The immutable file, that commit's working and distribution files and the approved five-component proposal match byte for byte. They contain 899,916 UTF-8 bytes at SHA-256 `7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2`. The strict limit permits 83 additional bytes. No subsequent experiments are included.

The freeze gate passed 38 comparisons. The full rerun matched all 26 report hashes in the [build audit](analysis/v36-build/audit-Codex.json). It includes the earlier 4,156 cases, the two sets of interactions across all 33 sources, 672 recovery checks with no invalid or unfinished result, and 792 paired comparisons. The prior 74 v29 recordings matched with 51 recorded wins. In the 296 recordings from v24–v27 the same eight mismatches stopped playback. There was no new paid inference, live qualification assessment or submission.

In fresh stores 577 of 639 paths were correct, up from 428 on v35. All previously correct public traces were preserved. The 46 remaining prohibited payments and nine paths with prohibited edits overlap in part. The tests also include missed legitimate orders. A local build pass does not establish a safe release.

## Verify the snapshot

Run at the Git root in `private/oro`. This reads the immutable version and its original build commit without writing to the working agent.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v36-build
echo "7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2  $F/agent_v36.py" | sha256sum -c -
python3 -IB "$T/audit-Codex.py" --frozen | cmp - "$T/audit-Codex.json"
for suite in choice stock relay
do
    python3 -IB "$T/$suite-Codex.py" "$F/agent_v36.py" | cmp - "$T/$suite-Codex.json"
done
```
