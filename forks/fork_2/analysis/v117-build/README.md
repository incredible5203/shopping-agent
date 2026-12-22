# Verifying train v117

[Build review](../../build-log-agent-v117-Codex.md) · [Approved scope](../../update-plan-agent-v117-Codex-2026-12-22.md) · [Sources](patch-Codex.json) · [Verification](validation-Codex.json) · [Replays](history-Codex.json)

Use Python 3.12.15 with assertions enabled in the private repository. These commands read the numbered files and write a separate temporary result.

```bash
f=forks/fork_2
a=$f/analysis
b=$a/v117-build
python3 -IB "$b/verify-Codex.py"
python3 -IB "$b/profile-Codex.py" "$f/agent_v117.py" --check
python3 -IB "$b/index-Codex.py" "$f/agent_v117.py" --check
out=$(mktemp -d)
python3 -IB "$b/focus-Codex.py" "$f/agent_v117.py" "$out/focus.json"
cmp "$out/focus.json" "$b/focus-Codex.json"
```

[Implementation](implement-Codex.py) pins the earlier version and decision and checks all five reversible stages. The [binding delta](bindings-Codex.json.xz) covers the earlier and experimental programs. [Functions](functions-Codex.tsv), [fields](state-Codex.tsv), [compiled name uses](variables-Codex.tsv.xz), [possible definitions](flow-Codex.json.xz), [conditional loads](conditional-Codex.tsv) and the [graph](graph-Codex.json.xz) cover the installed program. They identify 38 classes, 1,290 functions, 619 fields, 2,144 compiled scopes, 19,356 name pairs, 45,932 loads, 48,392 possible definition links, 1,731 joins with multiple origins and 50 names subject to checked loads. Of 19,314 prior pairs, 19,239 retain mapped uses and 75 change. The 42 additions have 56 instructions. See the [variable review](../v117-plan/design-Codex.md) for writers, readers, aliases, defaults, lifetime and interventions.

[Profiles](trace-Codex.json.xz) exercise 312 of 323 Loom fields. [Seed controls](owners-Codex.json) preserve every expected result on 1,222 histories per seed. The 108,343 and 108,860 uncached reads differ exclusively in a generator at line 7721. Static reachability, conditional reads and unobserved fields require separate scrutiny. No claim of exhaustive runtime coverage follows from the static index.

To reproduce the original pre-freeze process in a separate checkout, follow the [plan replay](../v117-plan/README-Codex.md) with `bounded` as `selected` in a scratch directory `q`. Run `implement-Codex.py "$q" --install` only on the unnumbered v116 working control. Run `build-Codex.py` with the peer cache, keeping the development report both here and at `q/development.json`. Run the seven replay groups plus compatibility and team checks in scratch. Keep bindings and opening controls in `q/../out`. Check the focus panel and profiles independently on the working and distribution files with distribution results in `q/../repeat`. Rebuild the index on the working file and check the distribution. Run `owners-Codex.py` with Python `-B` and hash seeds 0 and 11 into a separate directory and combine with `--compare`. Capture using `verify-Codex.py "$q" --capture`. [Freeze](freeze-Codex.py) revalidates the committed artifacts before calling the shared version writer once. Existing numbered files cannot be overwritten.

The focus panel compares complete visits with the approved script inputs. The timing tests include a previously accepted edit. Some suites overlap. Prepared model briefs and actions leave autonomous interpretation unmeasured.
