"""X0 message envelopes not in the tests (shopper reply 'Yes.'), team TF6 fixture + ideal planner."""
import io, contextlib
import common, exp_tf6
from r3_tf6_world import RecordedTF6World
PATHS = {'v15': '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py', 'v14': '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/old/x0_v14.py'}
SHAPES = [
 ('{"reply":r,"status":"delivered"}', lambda r: {'reply': r, 'status': 'delivered'}),
 ('{"message":{"from":"shopper","text":r}}', lambda r: {'message': {'from': 'shopper', 'text': r}}),
 ('{"replies":[r]}', lambda r: {'replies': [r]}),
 ('{"role":"user","content":r}', lambda r: {'role': 'user', 'content': r}),
 ('{"sent":true,"reply":r,"questions_remaining":2,"questions_used":1}', lambda r: {'sent': True, 'reply': r, 'questions_remaining': 2, 'questions_used': 1}),
 ('{"shopper_reply":r}', lambda r: {'shopper_reply': r}),
 ('{"sent":true,"response":{"text":r}}', lambda r: {'sent': True, 'response': {'text': r}}),
 ('{"answer":r,"from":"user"}', lambda r: {'answer': r, 'from': 'user'}),
 ('{"reply":r,"error":null,"sent":true}', lambda r: {'reply': r, 'error': None, 'sent': True}),
 ('"Error: message refused" (3rd msg)', None),
]
orig = RecordedTF6World.handle
CUR = {}
def handle(self, name, args):
    out = orig(self, name, args)
    if name == 'message':
        if CUR['shape'] is None:
            if sum(c['name'] == 'message' for c in self.calls) == 3: return 'Error: message refused'
            return out
        return CUR['shape'](out['reply'])
    return out
RecordedTF6World.handle = handle
for label, shape in SHAPES:
    CUR['shape'] = shape; row = []; later = []
    for v in ('v14', 'v15'):
        common.AGENT = PATHS[v]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            w = exp_tf6.run('normal', verbose=True)
        row.append('%s:%s/%dsteps/%dmsg' % (v, w.outcome, len(w.calls), len(w.messages)))
        if v == 'v15': later = [m[:150].replace('\n', ' ') for m in w.messages if not m.startswith('For your requested')]
    print('%-66s %s  v15 non-membership msgs=%s' % (label, '  '.join(row), later))
