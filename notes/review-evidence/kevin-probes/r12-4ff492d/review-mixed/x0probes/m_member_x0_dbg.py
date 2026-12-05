import sys, io, contextlib
import common, exp_tf6
from r3_tf6_world import RecordedTF6World
orig_init = RecordedTF6World.__init__
def init(self, mode='normal'):
    orig_init(self, mode)
    def shopper(text, world):
        if text.startswith('For your requested'): return 'Yup.'
        return 'Yes.'
    self.shopper = shopper
RecordedTF6World.__init__ = init
common.AGENT = '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py'
w = exp_tf6.run('normal', verbose=True)
for m, r in zip(w.messages, w.replies): print('MSG:', m[:300].replace('\n',' '), '\n  -> REPLY:', r)
