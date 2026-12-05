"""S10: the first proposal's goals are validated all-or-nothing; one non-verbatim quote or a normalised currency code
rejects the whole proposal on every model, and after 3 failed rounds the episode ends with zero environment calls."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
import model as M
def paraphrased_quote(g):
    g['tests']['red']['quote'] = 'red colour'; return g
def usd(g):
    g['currency'] = 'USD'; g['budget'] = 50; g['budget_quote'] = 'under $50'; return g
for label, fix, query in (('one test quote paraphrased', paraphrased_quote, None), ("'$50' budget with currency 'USD'", usd, 'I need BL22B headphones under $50, in stock, red if possible.')):
    class Mdl(M.IdealModel):
        def propose(self, snap, request):
            out = super().propose(snap, request)
            if 'goals' in out: out['goals'] = fix(out['goals'])
            return out
    m = load(); w = RealTF6World('normal', query=query)
    h, ev, px = run(m, w, Mdl(w, 'plain'))
    wf = m._captured[-1]
    print('%-34s -> env calls=%d inference calls=%d (sonnet=%d) diag=%s' % (label, len(w.calls), len(px.inference_requests), sum(r['model'].endswith('sonnet-5') for r in px.inference_requests), wf.diagnostics[:1]))
