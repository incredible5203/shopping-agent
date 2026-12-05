"""Team's live TF6 fixture; the message tool returns the shopper's plain 'Yes.' but in an
envelope with one extra metadata field (shape variation across worlds)."""
import io, contextlib
import exp_tf6
from r3_tf6_world import RecordedTF6World
SHAPE = None
orig = RecordedTF6World.handle
def handle(self, name, args):
    out = orig(self, name, args)
    if name == 'message' and SHAPE:
        out = SHAPE(out['reply'])
    return out
RecordedTF6World.handle = handle
for label, shape in [('{"reply": r}', None), ('{"reply": r, "questions_remaining": 4}', lambda r: {'reply': r, 'questions_remaining': 4}),
                     ('{"shopper": r}', lambda r: {'shopper': r}), ('{"from": "shopper", "text": r}', lambda r: {'from': 'shopper', 'text': r}), ('r (bare string)', lambda r: r)]:
    SHAPE = shape
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        w = exp_tf6.run('normal', verbose=True)
    print('%-42s -> %-10s steps=%d messages=%d' % (label, w.outcome, len(w.calls), sum(c['name'] == 'message' for c in w.calls)))
