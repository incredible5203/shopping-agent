"""Recheck source shape and the historical control without installing a build."""
import ast
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial60 as t
from trial50 import rel
from core38 import bytecode


def check():
    sizes = t.sizes()
    assert all(n + 89 < 900000 for n, sha in sizes.values())
    original, layout, chosen = (t.trial(k) for k in ("B", "X", t.FINAL))
    assert rel.source("agent_v49.py") == original == rel.source("agent.py") == rel.source("dist/agent.py")
    assert ast.dump(ast.parse(original)) == ast.dump(ast.parse(layout))
    units = bytecode(*(compile(x, "<agent>", "exec", dont_inherit=True) for x in (original, layout)))
    gate = rel.gate.b
    gate.use_line("fork_5")
    tree = ast.parse(chosen)
    assert not gate.security(tree) + gate.dunder_strings(tree) + gate.identities(chosen) + gate.explanatory_text(chosen)
    assert not gate.new_identity(tree)[0]
    mod = rel.ex.load(chosen)
    models = sorted({mod.LIGHT, mod.HEAVY, mod.SPARE})
    assert models == rel.read("source.json")["models"] and mod._Limits().spend_hard == .048855

    def methods(text):
        nodes, used, _ = rel.audit.reachable(ast.parse(text))
        assert nodes.keys() == used
        return {k: ast.dump(v) for k, v in nodes.items()}

    old, new = methods(original), methods(chosen)
    assert old.keys() == new.keys() and len(old) == 1138
    changed = sorted(k for k in old if old[k] != new[k])
    assert changed == ["Request.closing_pair", "Request.split_ends", "Runtime.dispatch_issue"]
    return dict(sizes=sizes, compiled_units=units, changed=changed, reachable=len(new),
                models=models, spend=mod._Limits().spend_hard)


if __name__ == "__main__":
    data = check()
    out = t.HERE / "static.json"
    if "--record" in sys.argv:
        out.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    assert data == json.loads(out.read_bytes())
    print("Verified layout and source checks", data["compiled_units"], data["sizes"][t.FINAL])
