import sys, json
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-per-task/run')
sys.path.insert(1, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-per-task')
mod = __import__(sys.argv[1])
from load import feedback
class X(mod.CatalogRows):
    pass
for eid in sys.argv[2:]:
    x = X(); x._state(); x.stock_key = None; x.trace = []
    b = feedback(51, eid)
    fb_steps = []
    for st in b['interaction']:
        for c in st['calls']:
            o = c.get('observation')
            x.absorb(o)
            if mod._fact_block(o) is not None:
                fb_steps.append((st['step_index'], c['tool_name'], 'top'))
    print(eid[:8], b['task_id'], 'passed', b['passed'], 'rows', len(x.rows), 'full', len(x.full), sorted(x.full)[:12])
