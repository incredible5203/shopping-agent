"""X0: null vs OMISSION for the fresh fields where null blocked (does null behave like omission?)."""
import sys, json
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/x0probes')
import common, exp_crash_lib as X
S = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-mixed/old/x0_v17.py'
N = '/work/_tensor/oro/private/oro/implementations/mixed_adaptive/agent.py'
orig_chat = common.chat
DROP = {'f': None}
def chat(content=None, tool_calls=None, **kw):
    if DROP['f'] and isinstance(content, str) and content.startswith('{'):
        d = json.loads(content); d.pop(DROP['f'], None); content = json.dumps(d)
    return orig_chat(content, tool_calls, **kw)
common.chat = chat
X.common.chat = chat
for v, path in (('v18', N), ('v17', S)):
    common.AGENT = path
    for field in ['candidate_items', 'item_intents', 'same_seller', 'pareto']:
        DROP['f'] = None; a = X.run_mut(field, None, quiet=True)[0]
        DROP['f'] = field; b = X.run('omit_' + field, quiet=True)[0]
        DROP['f'] = None
        print('%-3s %-16s null->%-10s omit->%s' % (v, field, a, b))
