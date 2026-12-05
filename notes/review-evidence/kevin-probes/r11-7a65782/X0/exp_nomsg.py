"""World without a message tool (the miner guide: 'Where the world has a message tool...').
TF6 tools minus `message`, team's complete-flag catalog, ideal planner (no questions possible)."""
import json, copy
from types import SimpleNamespace
import common, exp_tf6
from r3_tf6_world import RecordedTF6World
orig_init = RecordedTF6World.__init__
def init(self, mode='normal'):
    orig_init(self, mode)
    self.tools = [t for t in self.tools if t['function']['name'] != 'message']
RecordedTF6World.__init__ = init
# make the scripted planner skip membership questions (impossible without a message tool)
src = open(exp_tf6.__file__).read().replace("if product['product_id'] not in asked: return 'message'", "if False: return 'message'")
src = src.replace("{'tool': 'message', 'role': 'message'}, ", "")
ns = {'__name__': 'exp_tf6_nomsg'}
exec(compile(src.split("if __name__ == '__main__':")[0], 'exp_tf6_nomsg', 'exec'), ns)
ns['run']('normal', verbose=True)
