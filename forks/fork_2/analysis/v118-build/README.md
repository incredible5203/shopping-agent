# Verifying train v118

[Build record](../../build-log-agent-v118-Codex.md) · [Decision](../../update-plan-agent-v118-Codex-2026-12-22.md) · [Evidence checksums](validation-Codex.json) · [Retained tests](history-Codex.json)

Use Python 3.12.15 with assertions enabled in the private repository. These commands read the archive and write separate temporary observations.

```bash
f=forks/fork_2
a=$f/analysis
b=$a/v118-build
out=$(mktemp -d)
python3 -IB "$b/verify-Codex.py"
python3 -IB "$b/profile-Codex.py" "$f/agent_v118.py" --check
python3 -IB "$b/index-Codex.py" "$f/agent_v118.py" --check
python3 -IB "$b/focus-Codex.py" "$f/agent_v118.py" "$out/focus.json"
cmp "$out/focus.json" "$b/focus-Codex.json"
python3 -IB "$b/sequence-Codex.py" "$f/agent_v118.py"
```

[Implementation](implement-Codex.py) pins the original v117 file and plan, checks all 180 inputs and applies [four reversible stages](patch-Codex.json). See [scope and use changes](bindings-Codex.json.xz), [static graph](graph-Codex.json.xz), [functions](functions-Codex.tsv), [fields](state-Codex.tsv), [compiled names](variables-Codex.tsv.xz), [checked loads](conditional-Codex.tsv) and [origins](flow-Codex.json.xz). The original 19,356 names by scope include 19,076 with matching mapped uses and 280 with changed positions or uses. The 130 additional pairs add 223 instructions in 111 scopes. The 98 rewritten indirect expressions expand back to the original forms. See [the literal mapping](../v118-plan/literal-sites-Codex.tsv) and [dependency groups](../v118-plan/dependencies-Codex.json.xz) for the corresponding caller and consumer sets. The verifier regenerates these groups on the actual inventory.

The 38 classes, 1,290 functions, 619 fields and 2,144 compiled scopes include 46,157 load instructions, 48,619 possible definition links, 1,733 joins with multiple origins and 50 names subject to checked loads. The [runtime profile](trace-Codex.json.xz) observes 312 of 323 Loom fields over 1,222 histories. The [seed comparison](owners-Codex.json) checks calls by source location and visit. The [case archive](cases-Codex.json.xz) retains the program inputs and outcomes. Eleven unobserved fields and possible indirect aliases remain subject to future testing. Static coverage cannot establish a field is unused.

For regeneration use the [original scratch procedure](../v118-plan/README-Codex.md) on an isolated checkout with v117 as the active source. Generate `narrow` and the selected alias in `q`. Run `implement-Codex.py "$q" --install` only before a numbered v118 exists. Run `build-Codex.py` with the peer cache, retaining its report at `q/development.json` and `development-Codex.json` here. Run bindings and controls in `q/../out`, the seven historical groups, compatibility and team checks in `q`. Repeat profiles on the working file and with `--repeat` at `q/../repeat` on distribution. Rebuild and check the index. Run `owners-Codex.py` with Python `-B` and hash seeds 0 and 11 into a separate directory and combine with `--compare`. Run focus on both sources, retaining the distribution result at `q/../repeat/focus-Codex.json`. Run sequence with `--capture` and verify the second artifact without that flag. Capture using `verify-Codex.py "$q" --capture` before committing the build. [Freeze](freeze-Codex.py) validates the committed bytes and invokes the common writer once.

Use the actual case generator to preserve the insertion order of target lines. The [separate permutation check](sequence-Codex.py) changes target order deliberately and keeps the original unmodified data as the reference. Both sets of checks include accepted actions and final receipts.
