"""Like exp_msgerr, but a real budget: every message after the first TWO is refused with an
error observation (as the guide says: 'a message over that budget is refused').  The planner
never declares questions_limit (it is unknown to the scripted planner, like a model that omits it)."""
import io, contextlib
import exp_tf6
from r3_tf6_world import RecordedTF6World
orig = RecordedTF6World.handle
def handle(self, name, args):
    if name == 'message' and sum(1 for c in self.calls if c['name'] == 'message') > 2:
        return {'error': 'question budget exceeded; message not delivered'}
    return orig(self, name, args)
RecordedTF6World.handle = handle
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    w = exp_tf6.run('normal', verbose=True)
print(w.outcome, [(c['name'], (c['args'].get('content') or '')[:34]) for c in w.calls])
print([l for l in buf.getvalue().splitlines() if 'feedback' in l][-1][:300])
