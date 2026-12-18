# Fork 2 v39 evaluation freeze

December 18, 2026 in Berlin · [Immutable source](agent_v39.py) · [Metadata](agent_v39.json) · [Freeze gate](dist/gate-v39.json) · [Build record](build-log-agent-v39-Codex.md) · [Verification](analysis/v39-build/README.md)

**U40 is frozen for evaluation. Submission remains blocked.** The artifact is 898,514 bytes with SHA-256 `d6fa00131a51d34df2c2044939f27a73804fcb65837bc6ab9c72d9aa8f8a4b87`. It is 1,225 bytes smaller than [v38](freeze-agent-v38-Codex-2026-12-18.md) and leaves 1,485 usable bytes below the strict limit. The [approved candidate](analysis/v39-plan/sources-Codex.json), working source, distribution and version file agree byte for byte.

The implementation commit is `69384e06f5b8429f34661da73ffb999d88a45a3e`. The official builder recorded `5ce3c1e53a5b97e2c1e3e73225072c4c22371377` after concurrent work on other forks. The entire fork_2 tree is identical at both commits. The builder passed 42 comparisons during development and 43 at freeze. Only the comparison count changed between the official reports. The [original comparison inputs](analysis/v39-build/corpus-Codex.json) remain covered. The [audit](analysis/v39-build/audit-Codex.json) agreed across the installed and frozen artifacts.

Of 36 planning reports, 35 reproduced byte for byte. The scratch builder report matched apart from the comparison count, which increased from 40 to 42. The earlier store panels reached 1,652/1,710 and 444/496, preserving 619 and 184 correct orders respectively. The historical matrix remained at 3,519/4,156. The recorded v29 runs retained 51 wins. The v24–v27 replays retained 201 wins, with the same eight earlier stops at a different model request.

On the [586 new local paths](analysis/v39-build/stores-Codex.json), clean outcomes rose from 296 to 491 with all 195 correct purchases preserved. The 95 remaining failures include 66 paths with unauthorized payment and 19 with prohibited edits, including 15 with both. All 45 optional-question cases in that fixture still failed. Nine corrected declines required 27 additional stub requests. These simulations do not establish live performance. No paid evaluation, registration or submission accompanied this freeze.

Run in Bash from `private/oro` with CPython 3.12 and assertions enabled.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v39-build
echo "d6fa00131a51d34df2c2044939f27a73804fcb65837bc6ab9c72d9aa8f8a4b87  $F/agent_v39.py" | sha256sum --check
git show "69384e06f:$F/agent.py" | cmp - "$F/agent_v39.py"
git show "69384e06f:$F/dist/agent.py" | cmp - "$F/agent_v39.py"
git diff --exit-code 69384e06f 5ce3c1e53 -- "$F"
python3 -IB "$T/audit-Codex.py" --snapshot "$F/agent_v39.py" | cmp - "$T/audit-Codex.json"
```
