"""C5 exposure proxy: requirement-class race replies that share no content word with the question and carry no digit
(v8's quiet_reply, agent_v12.py:8381, would skip such a reply after the first read unless a known listing word matches).
Upper bound: known listing words are not modelled."""
import collections, re, runpy, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
from exposure import text_args  # noqa
SR = runpy.run_path('/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools/shopper_replies.py', run_name='lib')
STOP = set('what which would you like for the please tell me and or a an of to in on is it do does any have has need needs your with that this be are'.split())
def words(t):
    return {w[:-1] if w.endswith('s') and len(w) > 3 else w for w in re.findall(r'[a-z0-9]+', t.lower()) if w not in STOP}
eps = load()
for r in '49 50 51'.split():
    R = [e for e in eps if e['race'] == r]
    spread = SR['reply_spread']([{'task': e['task'], 'pairs': [(s['msg'], s['reply']) for s in e['steps'] if s['reply']]} for e in R])
    c = collections.Counter(); ex = []
    for e in R:
        for s in e['steps']:
            if ROLE.get(s['tool']) != 'message' or not s['reply']:
                continue
            q = text_args(s) or str(s['msg'] or '')
            a = str(s['reply'])
            cls, _ = SR['reply_class'](a, spread, [])
            if cls != 'requirement':
                continue
            c['requirement'] += 1
            if not re.search(r'\d', a) and not (words(q) & words(a)):
                c['no_overlap_no_digit'] += 1
                if len(ex) < 4:
                    ex.append((q[:90], a[:120]))
    print(r, dict(c))
    for x in ex:
        print('    ', x)
