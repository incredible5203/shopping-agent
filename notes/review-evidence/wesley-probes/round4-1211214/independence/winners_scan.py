"""Structural containment of the two round-4 rewrites in archived winner sources.

Read-only: every source is parsed with ``ast``; nothing is imported or executed.
Identifiers, attribute names and literals are normalised, as in structure.py.
"""
import ast
import glob
import hashlib

import os as _os
from pathlib import Path as _Path
_HERE = _Path(__file__).resolve().parent
_REPO = next(p for p in _HERE.parents if (p / "prepare_miners.py").is_file())
# ORO_PRIVATE_ROOT may point at an extracted historical commit (see README.md).
PRIVATE = _Path(_os.environ.get("ORO_PRIVATE_ROOT") or _REPO)
PUBLIC = _Path(_os.environ.get("ORO_PUBLIC_ROOT") or _REPO.parents[1] / "public" / "oro")

K = 12


class Normalize(ast.NodeTransformer):
    def visit_Name(self, node):
        return ast.copy_location(ast.Name(id="_", ctx=node.ctx), node)

    def visit_arg(self, node):
        node.arg, node.annotation = "_", None
        return node

    def visit_Attribute(self, node):
        self.generic_visit(node)
        node.attr = "_"
        return node

    def visit_Constant(self, node):
        return ast.copy_location(ast.Constant(value="C"), node)

    def visit_FunctionDef(self, node):
        self.generic_visit(node)
        node.name, node.returns, node.decorator_list = "_", None, []
        return node

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        self.generic_visit(node)
        node.name, node.decorator_list = "_", []
        return node


def shingles(path):
    try:
        tree = Normalize().visit(ast.parse(open(path, encoding="utf-8", errors="replace").read()))
    except SyntaxError:
        return None
    seq = [type(node).__name__ for node in ast.walk(tree)]
    return {hashlib.blake2b(" ".join(seq[i:i + K]).encode(), digest_size=8).hexdigest() for i in range(max(0, len(seq) - K + 1))}


new = {
    "single": shingles(PRIVATE / "implementations/single_precision/agent.py"),
    "multi": shingles(PRIVATE / "implementations/multi_optimizer/agent.py"),
}
paths = sorted(glob.glob(str(PRIVATE / "winners/agents/*/agent.py")) + glob.glob(str(PRIVATE / "winners/research/raw-leaders/*/agent.py")))
best = {name: [] for name in new}
skipped = 0
for path in paths:
    other = shingles(path)
    if not other:
        skipped += 1
        continue
    for name, mine in new.items():
        best[name].append((round(len(mine & other) / len(mine), 3), path.split("/")[-2][:13]))
print("scanned", len(paths), "winner/raw-leader sources; unparsable", skipped)
for name in new:
    print(name, "top containment in a winner:", sorted(best[name], reverse=True)[:3])
