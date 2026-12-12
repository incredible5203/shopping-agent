"""AST-compare reply-handling code paths between sasu_v8 and fork_2 v0 (and v8, v11)."""
import ast, sys, hashlib
P = {'sasu': '/work/_tensor/oro/private/oro/winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py',
     'v0': '/work/_tensor/oro/private/oro/forks/fork_2/agent_v0.py', 'v8': '/work/_tensor/oro/private/oro/forks/fork_2/agent_v8.py',
     'v11': '/work/_tensor/oro/private/oro/forks/fork_2/agent_v11.py'}
NAMES = ['settle', 'reorder_lane', 'finish_ask', 'take_heard', 'hear', 'answered_label', 'next_ask', 'ask_next', 'list_now', 'mixed_ask', 'lists_off', 'clear_quiet', 'msgs_free', 'keep_messages', 'ask_text', 'fit_ask', 'send']
def defs(path):
    t = ast.parse(open(path).read())
    out = {}; consts = {}
    for n in ast.walk(t):
        if isinstance(n, (ast.FunctionDef,)):
            out.setdefault(n.name, []).append((n.lineno, hashlib.sha1(ast.dump(n, include_attributes=False).encode()).hexdigest()[:10]))
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id.isupper():
            consts[n.targets[0].id] = (n.lineno, hashlib.sha1(ast.dump(n.value).encode()).hexdigest()[:10])
    return out, consts
D = {k: defs(v) for k, v in P.items()}
for name in NAMES:
    row = []
    for k in P:
        v = D[k][0].get(name)
        row.append(f"{k}:{','.join(f'{l}/{h}' for l, h in v) if v else '-'}")
    print('%-14s' % name, ' '.join(row))
for c in ('HEAR', 'LIST_SIZE', 'LIST_MIXED', 'HOLD_REPLY', 'CONFUSED_REPLY', 'DEFER_REPLY'):
    print('%-14s' % c, ' '.join(f"{k}:{D[k][1].get(c, '-')}" for k in P))
