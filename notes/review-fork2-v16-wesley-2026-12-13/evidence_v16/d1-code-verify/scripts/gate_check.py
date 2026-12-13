# Independent gate re-check (no dist write): security, identity, explanatory text, team identity on v15/v16,
# and structural/prompt Jaccard vs the source, compared with dist/gate-v16.json's top rows.
import sys
sys.dont_write_bytecode = True
import importlib.util, json, ast
from pathlib import Path
ROOT = Path('/work/_tensor/oro/private/oro')
spec = importlib.util.spec_from_file_location('bf_mod', ROOT/'forks/fork_1/build_fork.py')
bf = importlib.util.module_from_spec(spec); spec.loader.exec_module(bf)
bf.use_line('fork_2')
print('control', bf.CONTROL.relative_to(ROOT), 'ancestor', bf.ANCESTOR.relative_to(ROOT) if bf.ANCESTOR else None)
ctl = bf.features(bf.CONTROL)
for v in ['agent_v15.py', 'agent_v16.py']:
    p = ROOT/'forks/fork_2'/v; text = p.read_text(); tree = ast.parse(text)
    sec = bf.security(tree) + bf.dunder_strings(tree)
    print(v, 'bytes', len(text.encode()), 'security', len(sec), 'identity', len(bf.identities(text)), 'explanatory', len(bf.explanatory_text(text)), 'team', len(bf.new_identity(tree)[0]))
    a, fa, pa = bf.features(p); b, fb, pb = ctl
    print('   vs source: structural', round(len(a&b)/len(a|b), 6), 'prompt', round(len(pa&pb)/len(pa|pb), 6) if pa|pb else None, 'identical_functions', sum(len(fa[k])*len(fb[k]) for k in set(fa)&set(fb)))
g = json.loads((ROOT/'forks/fork_2/dist/gate-v16.json').read_text())
print('dist/gate-v16.json ok', g.get('ok'), 'compared', g.get('compared'), 'top', g.get('similarity', [])[:2])
