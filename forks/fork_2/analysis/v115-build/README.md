# Local verification of train v115

[Build review](../../build-log-agent-v115-Codex.md) · [Approved scope](../../update-plan-agent-v115-Codex-2026-12-22.md) · [Archived checks](validation-Codex.json) · [Replay results](history-Codex.json)

Use Python 3.12.15 from the private repository. The read-only checks require no credentials.

```bash
f=forks/fork_2
a=$f/analysis
b=$a/v115-build
python3 -IB "$b/verify-Codex.py"
python3 -IB "$b/profile-Codex.py" "$f/agent_v115.py" --check
python3 -IB "$b/index-Codex.py" "$f/agent_v115.py" --check
out=$(mktemp -d)
python3 -IB "$b/focus-Codex.py" "$f/agent_v115.py" "$out/focus.json"
cmp "$out/focus.json" "$b/focus-Codex.json"
```

The [reconstruction](implement-Codex.py) applies and reverses the [four stages](patch-Codex.json), verifies every pinned plan file and checks the full syntax tree outside the reply method after every stage. The [builder](build-Codex.py) calls the repository builder. [The archive step](freeze-Codex.py) requires a committed development build and refuses a second freeze.

The [graph](graph-Codex.json.xz), [flow](flow-Codex.json.xz), [scope ledger](variables-Codex.tsv.xz), [conditional loads](conditional-Codex.tsv), [field ledger](state-Codex.tsv) and [callers](functions-Codex.tsv) are tied to the installed bytes. [Remapped uses](bindings-Codex.json.xz) include the factoring-only arm, the coupled waiver and text arm and the combined source. `eligible` is assigned before both uses, `waived` before both uses and `marked` before its two readers in the same live-reply block. These short-circuited values need not be booleans. The removed `waived_grant` field no longer has a reader or writer.

[The profile](trace-Codex.json) compares 1,222 observed visits with stored uninstrumented observations. The [component map](components-Codex.json) also covers 210 fields outside the main instance. The two build profiles and approved profile must agree on every observed transition, write and visit. The only permitted count difference is an equal shift in three reads inside `CatalogRows.owner_of`. The [three-seed experiment](../v114-build/README.md) traced this to set iteration and short circuiting. That method and its caller are unchanged. The separate [ownership probe](../v115-plan/ownership-Codex.json) demonstrates stale values on a revised catalogue.

For full regeneration use a disposable checkout, the frozen v114 base and the [pinned trial protocol](../v115-plan/README-Codex.md). Its second scratch directory supplies `arms/selected.py` and `meta.json`. The companion directory `out` holds the rebuilt binding, graph, opening, order, partial-cart and pricing files. The working source and distribution each run the focused replay. The distribution repeats the instance profile under `repeat` and checks the same static index. Capture the ordinary builder result as `development.json` in scratch and `development-Codex.json` here. Run the seven replay groups, team and compatibility checks before `verify-Codex.py "$q" --capture`. Keep the same order within seller inputs. Local peer counts may advance between the plan and the build. Do not write over the numbered version.

The physical classification reuses 34,640 prior labels after checking the relevant archived histories. It is not a new random sample. The [focused comparison](focus-Codex.json) records two orderings of the same 1,192 cases. The [reference case table](../v115-plan/coverage-Codex.tsv) explains each difference from v114. The separate historical sets overlap. Do not combine them into one score.
