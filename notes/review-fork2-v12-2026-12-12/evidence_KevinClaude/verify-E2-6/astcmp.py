"""Compare function bodies (AST dump) between agent_v8.py and agent_v12.py. Parses as text only; nothing is executed."""
import ast, sys
A = '/work/_tensor/oro/private/oro/forks/fork_2/agent_v8.py'
B = '/work/_tensor/oro/private/oro/forks/fork_2/agent_v12.py'
names = ['ruled_out', 'ruled_lines', 'ruled_hold', 'swap_ruled', 'cart_sound', 'sound_end', 'finish', 'proven_basket',
         'proven_candidates', 'order_proven', 'decline_now', 'near_gap', 'near_lines', 'faulty_cart', 'late_review',
         'buy_holds', 'absorb', 'whole_cart', 'cart_holding', 'end_episode']
def funcs(path):
    tree = ast.parse(open(path).read())
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in names:
            out.setdefault(node.name, []).append(ast.dump(node))
    return out
fa, fb = funcs(A), funcs(B)
for n in names:
    print(n, 'same' if fa.get(n) == fb.get(n) else 'DIFFERENT', len(fa.get(n, [])), len(fb.get(n, [])))
# the ending-call handler containing late_ruled_decline
def handler(path):
    src = open(path).read(); tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and 'late_ruled_decline' in ast.get_source_segment(src, node) and node.name != 'ruled_lines':
            return node.name, ast.dump(node)
ha, hb = handler(A), handler(B)
print('late_ruled_decline handler:', ha[0], hb[0], 'same' if ha[1] == hb[1] else 'DIFFERENT')
