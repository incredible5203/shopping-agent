# Private record-list annotation trial

A [reversible trial](record-list-Codex.py) abbreviates 40 occurrences of `list[_Record]` in annotations by adding `_RR=list[_Record]` immediately after the existing `_Strs` alias. Each reference saves ten bytes. The new binding costs 18 bytes including its newline. The net saving is **382 bytes** on both pinned sources.

| Original | Before | Trial bytes | Room up to 899,999 | Identical non-module instruction streams |
|---|---:|---:|---:|---:|
| Frozen v88 | 899,075 | 898,693 | 1,306 | 2,123 / 2,123 |
| `three89` diagnostic | 900,320 | 899,938 | 61 | 2,124 / 2,124 |

The [evidence](record-list-Codex.json) pins both originals and both generated sources. The trial neither installs a release nor checks its purchasing decisions. In particular, fitting `three89` into the file limit does not resolve its remaining behavioral risks.

## What was checked

* The script requires exactly 40 matches, no previous `_RR`, no changed public entry point and one assignment of `_Record`. Every added use is an annotation load. Removing the new binding and expanding those loads reproduces the original AST. Reversing the source transformation reproduces the exact original bytes.
* On CPython 3.12.15 the module adds a lookup of the built-in `list`, a lookup of the existing `_Record`, a subscription and a store to `_RR`. The top-level bytecode grows from 5,784 to 5,796 bytes. Resolving operand names, ignoring encoding prefixes, removing those four operations and expanding deferred annotation strings gives the same 1,928 module operations. All non-module `co_code` bytes, names, variable layouts, flags, stack sizes and exception tables match. Constant pools differ where annotations are built, including the nested declaration in `Interview.check_heard`.
* The 40 occurrences occupy 39 annotation fields on 33 definitions. The return type of `Loom.context` contains the type twice. The script resolves every field with `typing.get_type_hints` in its module namespace, including the nested and decorated declarations. It also checks the 26 directly discoverable affected callables that expose the annotations at runtime. Import uses a local client stub. No episode or external call runs. The sole extra name is private. `__all__` still exposes only `agent_main`, whose raw annotations, signature and resolved types are unchanged.

## Limits and rollback

The module uses deferred annotations. Internal raw type strings, signature text, source locations and the module dictionary change. A tool comparing internal annotations as strings would see the alias. An external rebind of `_Record` after import could also make the stored alias stale. No such rebind or internal annotation reader was found in the pinned code. Recheck if the typing policy, imports, decorators, namespace use or Python version changes. Keep the alias and all 40 uses together. Revert both in one operation. Run behavior, packaging and submission checks separately before using a candidate.

From `private/oro` with CPython 3.12.15, rerun both comparisons and verify the evidence.

```sh
D=forks/fork_2/analysis/v89-plan
python3 -IB "$D/record-list-Codex.py" --archive
```
