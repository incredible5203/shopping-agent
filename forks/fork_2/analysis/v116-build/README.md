# Local verification of train v116

[Build review](../../build-log-agent-v116-Codex.md) · [Approved scope](../../update-plan-agent-v116-Codex-2026-12-22.md) · [Pinned inputs](../v116-plan/decision-Codex.json) · [Validation](validation-Codex.json) · [Historical checks](history-Codex.json)

Use Python 3.12.15 with assertions enabled in the private repository. These commands do not update a numbered version.

```bash
f=forks/fork_2
a=$f/analysis
b=$a/v116-build
python3 -IB "$b/verify-Codex.py"
python3 -IB "$b/profile-Codex.py" "$f/agent_v116.py" --check
python3 -IB "$b/index-Codex.py" "$f/agent_v116.py" --check
out=$(mktemp -d)
python3 -IB "$b/focus-Codex.py" "$f/agent_v116.py" "$out/focus.json"
cmp "$out/focus.json" "$b/focus-Codex.json"
```

[Implementation](implement-Codex.py) checks the v115 archive, the plan commit, all 117 decision inputs and the [four reversible stages](patch-Codex.json). Reversing the constant substitutions restores the original syntax tree. The following three stages preserve the entire compacted tree outside `Interview.note_reply`. The [intermediate guard](scoped-visits-Codex.json) runs before the neutral-message clause. [Its revisions](scoped-revisions-Codex.json) and [mapped uses](scoped-bindings-Codex.json.xz) provide an additional comparison with the frozen source. [The other arms](bindings-Codex.json.xz) reproduce the full archived inventory. See [all five strings and uses](../v116-plan/literal-sites-Codex.tsv).

The installed [graph](graph-Codex.json.xz), [definition and use ledger](variables-Codex.tsv.xz), [callers](functions-Codex.tsv), [field sites](state-Codex.tsv), [flow](flow-Codex.json.xz) and [conditional loads](conditional-Codex.tsv) cover all compiled scopes. The [instance profile](trace-Codex.json) samples 1,222 histories and compares each instrumented visit to its original observation. The [additional components](components-Codex.json) cover 210 fields. The [seed comparison](owners-Codex.json.xz) distinguishes a change in short-circuit lookup counts from changes in values. A stale category assignment is a separate defect with [independent evidence](../v116-plan/ownership-Codex.json).

To rebuild the evidence use a disposable checkout at the implementation stage, before creating the archive. Follow the [trial protocol](../v116-plan/README-Codex.md) with `limited` as `selected` and a fresh scratch directory `q`. Keep `q/arms/selected.py` byte-identical to both installed files. Run `implement-Codex.py "$q" --install` and the ordinary [builder](build-Codex.py) with the peer feature directory. Retain the report as `q/development.json` and `development-Codex.json` here. Run binding and opening controls into `q/../out`. The intermediate arm is obtained by applying the first three patch stages and running the same focused panel, revisions and binding comparison on that source as `scoped`. Use the other seven replay groups, team and compatibility checks on the full candidate. The builder and team peer counts may advance.

Run the profile on the working file and with `--repeat` on the distribution in `q/../repeat`, then rebuild the index from the working source and check it on distribution. Run `owners-Codex.py` with Python `-B` and hash seeds 0 and 11 into a separate directory and combine with `--compare`. Run `focus-Codex.py` on both artifacts, keeping the distribution result at `q/../repeat/focus-Codex.json`. The verifier takes `"$q" --capture` before committing the build. [The freeze step](freeze-Codex.py) checks the committed bytes and invokes the common writer once. Do not repeat the write after a version exists.

`focus-Codex.py` checks the 1,672-case paired panel, separate 256 language and 64 timing histories, 144 literal tests, 48 model-brief inputs and eight ownership probes. The timing test scores effects after a first authorized edit. The historical physical labels refer to previously verified records. Panels overlap, and a scripted brief and planned actions leave autonomous interpretation unmeasured.
