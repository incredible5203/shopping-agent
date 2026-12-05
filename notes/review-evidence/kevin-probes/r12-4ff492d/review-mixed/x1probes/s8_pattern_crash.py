"""S8: a JSON-Schema (ECMA-262) `pattern` that Python's re cannot compile raises re.error inside accepts();
re.error is not in run_episode's caught tuple, so agent_main raises and the episode is lost."""
import sys, re
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
import model as M
print('re.error is ValueError subclass?', issubclass(re.error, ValueError))
class PatWorld(RealTF6World):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        for t in self.tools:
            if t['function']['name'] == 'view':
                t['function']['parameters']['properties']['product_id']['pattern'] = '^\\p{N}+$'
m = load(); w = PatWorld('normal')
try:
    run(m, w, M.IdealModel(w, 'plain'))
    print('no exception; calls', [c['name'] for c in w.calls])
except Exception as e:
    print('agent_main raised', type(e).__name__, e, '; env calls made before crash:', [c['name'] for c in w.calls])
