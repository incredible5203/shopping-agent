# Reproduce the v113 freeze and state review

Use isolated Python 3.12 from the private repository. These checks do not install a miner or contact external services.

```bash
f=forks/fork_2
u=$f/analysis/v113-build
python3 -IB "$u/verify-Codex.py"
python3 -IB "$u/profile-Codex.py" "$f/agent_v113.py" --check
python3 -IB "$u/index-Codex.py" "$f/agent_v113.py" --check
```

[Implementation](implement-Codex.py) applies the [checked changes](patch-Codex.json) to numbered v112, verifies each inverse and digest, and restores the original syntax after undoing the four reason constants. Only the bodies of `Runtime.act`, `Loom.buy_holds`, `Ending.purchase_hold` and `Ending.quote_lines` and the last method's signature may differ from the compact control. The [common writer wrapper](freeze-Codex.py) is only for the original freeze.

## Evidence map

* [All bindings](variables-Codex.tsv.xz), [methods and callers](functions-Codex.tsv), [owner-qualified state](state-Codex.tsv) and [conditional reads](conditional-Codex.tsv) were generated on the local distribution. The full [graph](graph-Codex.json.xz) resolves method order, aliases and field sites. The [flow map](flow-Codex.json.xz) traces 45,694 loads, including 1,731 joins with multiple possible origins. The [plan's binding comparison](../v113-plan/decision/bindings-Codex.json.xz) was reproduced exactly across the candidate family.
* [Instance traces](trace-Codex.json.xz) and [other component observations](components-Codex.json) cover 1,222 retained visits. The broad trace omitted 11 Loom fields. [Focused calls](../v113-plan/decision/baskets-Codex.json.xz) show `initial_read` absent at the start of all 102 instrumented visits and set in 92. The other ten fields remain unobserved by the broad trace. This is separate from static coverage. The [residual map](residual-Codex.json) reuses the physical labels only after equality checks. Sixteen edit-only failures remain.
* [Fresh history](history-Codex.json) covers the original entry, chronology, seller, price, buyer and product controls, with [approval](approval-Codex.json.xz), [revision](combined-Codex.json.xz) and [compound](constraints-Codex.json.xz) observations. The [verifier](verify-Codex.py) compares the focused archives against the immutable decision and tests build-commit identity. The [repeat-order check](order-Codex.py) preserves case keys and prints per-field differences. Its [eight passes](order-Codex.json) use a v112 oracle for the v112 baseline. The older harness reserves the name `base` for the preceding v111 reference.
* For a fresh run follow [the plan protocol](../v113-plan/README-Codex.md) with scratch paths `root/first`, `root/final` and `root/out`. Run `panels`, `pricing` and `bindings` for the final family directly into `root/out`. Run `order-Codex.py "$root/final" "$root/out"`. Keep the installed builder output as `development.json` and `builder.json`. The original freeze used `verify-Codex.py "$root/final" --capture` to capture checked history before the build commit. Peer counts can change as new local versions appear. Do not recapture over an archive.
