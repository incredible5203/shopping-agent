"""Team's live TF6 fixture; the 3rd message (membership question about h3) is refused by the
environment with an error observation (e.g. over the stated question budget). h1 (red BL22B,
tier 0) is already confirmed.  Does the refusal text get treated as a shopper statement?"""
import io, contextlib
import exp_tf6
from r3_tf6_world import RecordedTF6World
ERR = None
orig = RecordedTF6World.handle
def handle(self, name, args):
    if name == 'message' and ERR is not None and sum(1 for c in self.calls if c['name'] == 'message') == 3:
        return ERR
    return orig(self, name, args)
RecordedTF6World.handle = handle
for err in [None, {'error': 'question budget exceeded; message not delivered'}, {'error': 'invalid arguments'}, 'Error: message refused']:
    ERR = err
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        w = exp_tf6.run('normal', verbose=True)
    out = buf.getvalue().splitlines()
    print('%-62r -> %s; calls=%s' % (err, w.outcome, [ (c['name'], (c['args'].get('content') or '')[:28]) for c in w.calls if c['name'] in ('message','place_test_order','add_to_cart')]))
    fb = [l for l in out if 'last guard feedback' in l]
    if fb: print('    ', fb[-1][:230])
