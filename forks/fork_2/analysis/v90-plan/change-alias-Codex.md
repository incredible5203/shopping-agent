# Private annotation checks on v89

**Do not replace the raw substring `set[str]`.** Its 51 occurrences include 14 inside `frozenset[str]`. A first scratch transformation produced `frozen_SS` and failed the independent AST check. Deferred annotations let such a source import while type resolution can still fail. We discarded those bytes and repeated the comparisons on corrected sources.

The [helper](change-dual-Codex.py) abbreviates 40 `list[_Record]` expressions, 14 complete `frozenset[str]` expressions and then 37 independent `set[str]` expressions. It introduces private `_RR`, `_FS` and `_SS` bindings after the existing `_Strs`. The net reduction is **689 bytes**. Use `patch(s)` for the mechanical transformation alone and `restore(t)` to reverse it. Run `proof(s)` from the [separate verifier](change-alias-Codex.py) on each new source before accepting a transformation.

| Source | Before | After | Unchanged non-module instruction streams |
|---|---:|---:|---:|
| v89 | 899,692 | 899,003 | 2,123 / 2,123 |
| Initial combination, rejected on behavior | 900,484 | 899,795 | 2,124 / 2,124 |
| Revised diagnostic, locally named `selected` | 900,616 | 899,927 | 2,124 / 2,124 |

[Recorded evidence](change-alias-Codex.json) pins the original and compacted sources separately. Under CPython 3.12.15 the expansion recovers both the original AST and exact input bytes. All 91 alias loads occur in 89 annotation fields on 80 definitions. Each field resolves in its own module namespace, including nested declarations. The verifier also compares type hints on exposed callables and checks the public signature and the sole `agent_main` export. The only extra module names are the three aliases.

The module gains three lookup, subscription and binding sequences. Its raw bytecode grows from 5,784 to 5,822 bytes. The 1,928 other decoded operations match after normalizing operands and deferred annotation constants. Internal annotation strings, source locations and the module dictionary change. An external annotation consumer that compares raw strings could observe this. No internal reader or rebind was found on the pinned sources. Keep each binding and all uses together on rollback. Mechanical equivalence does not clear a behavioral change. The planned `wait90` comparison is recorded separately.

Run from `private/oro` with CPython 3.12.15.

```sh
D=forks/fork_2/analysis/v90-plan
python3 -IB "$D/change-alias-Codex.py" --archive
```
