"""A candidate build against a reference arm, function by function, with docstrings left out of the comparison.

For the builder of v18 (v18-briefing.md). The default reference is arms/v17_j5k6.py: v17 with the cart judgment
in its fifth design and the planner rule in its final form. A build of v18 should hold the same code. Prints the
functions that differ, the functions only one of them has, and the module-level constants that differ.

With the spend ceiling raised for the light model (v18-briefing.md, section 2.3) the reference is
arms/v17_j5k6_capl.py: give it as the second argument.

Against arms/arm_v18_ref.py (the same with seven functions of class P returned to the source) three source helpers
are expected to be missing from a build, because nothing calls them: CartLines.cheaper_read, CartLines.others,
CartLines.showing_order.

usage: python3 -I -B compare_build.py CANDIDATE [REFERENCE]      (default reference: arms/v17_j5k6.py)
"""
import ast
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
candidate = sys.argv[1]
reference = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '..', 'arms', 'v17_j5k6.py')
EXPECTED_ONLY_IN_REFERENCE = {'CartLines.cheaper_read', 'CartLines.others', 'CartLines.showing_order'}


def without_docstrings(tree):
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], 'value', None), ast.Constant) and isinstance(body[0].value.value, str):
                node.body = body[1:] or [ast.Pass()]
    return tree


def read(path):
    tree = without_docstrings(ast.parse(open(path).read()))
    funcs, consts = {}, {}

    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                funcs[prefix + child.name] = ast.dump(child)
                walk(child, prefix + child.name + '.')
            elif isinstance(child, ast.ClassDef):
                walk(child, prefix + child.name + '.')
    walk(tree, '')
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            consts[node.targets[0].id] = ast.dump(node.value)
    return funcs, consts


cf, cc = read(candidate)
rf, rc = read(reference)
differ = sorted(n for n in cf if n in rf and cf[n] != rf[n])
only_ref = sorted(set(rf) - set(cf))
only_cand = sorted(set(cf) - set(rf))
const_diff = sorted(k for k in set(cc) | set(rc) if cc.get(k) != rc.get(k))
print(f'candidate {candidate}: {len(cf)} functions, {os.path.getsize(candidate)} bytes; reference {os.path.relpath(reference)}: {len(rf)} functions')
print(f'functions that differ (docstrings aside): {len(differ)}' + (': ' + ', '.join(differ) if differ else ''))
print(f'only in the reference: {len(only_ref)}' + (': ' + ', '.join(only_ref) if only_ref else '')
      + ('   (the three source helpers nothing calls)' if only_ref and set(only_ref) == EXPECTED_ONLY_IN_REFERENCE else ''))
print(f'only in the candidate: {len(only_cand)}' + (': ' + ', '.join(only_cand) if only_cand else ''))
print(f'module constants that differ: {len(const_diff)}' + (': ' + ', '.join(const_diff) if const_diff else ''))
same = not differ and not only_cand and not const_diff and set(only_ref) <= EXPECTED_ONLY_IN_REFERENCE
print('RESULT: the candidate holds the same code as the reference' if same else 'RESULT: the candidate differs from the reference in the places listed')
