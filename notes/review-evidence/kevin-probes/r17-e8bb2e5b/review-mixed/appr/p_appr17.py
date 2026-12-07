"""Price change AFTER approval (team CartWorld: approval procedure, quote via ReadCart, budget 100 credits, item a=30).
The scripted planner re-reads the selected item after approval (CartWorld.choose), so the change is observed then.
via=read: the post-approval ReadItem row shows the new price; via=event: the row shows the OLD price plus a
market_event(target a, new_price) [kind undocumented]; via=both. Correct: buy a at the new price only after a FRESH
approval that follows the change (or refuse if over budget). Usage: p_appr.py X0|X1 new|old"""
import sys, os, copy
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests'); sys.path.insert(0, '/tmp/oro-private-test-deps')
from test_mixed_r4_remediation import P
from test_mixed_alternate_contracts import TransactionProxy
S = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-mixed/old/'
R = '/work/_tensor/oro/private/oro/implementations/mixed_adaptive/'
PATHS = {('X1', 'prev'): '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/old/x1_497.py', ('X0', 'prev'): '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/old/x0_497.py', ('X0', 'new'): R + 'agent.py', ('X0', 'old'): S + 'x0/agent.py', ('X1', 'new'): R + 'alternate.py', ('X1', 'old'): S + 'x1/agent_v1.py'}

class AW(P.CartWorld):
    def __init__(self, new, via):
        super().__init__('baseline'); self.new, self.via = new, via; self.change_step = None; self.charges = []; self.asks = []
    def respond(self, envelope):
        name, args = envelope['action']['name'], envelope['action']['args']
        if name == 'Finish' and args.get('mode') == 'buy':
            self.charges.append(self.rows[args['id']]['price'])
        result = super().respond(envelope)
        step = len(self.calls)
        if name == 'AskShopper':
            self.asks.append(step)
            if self.change_step is None and self.reply == 'Yes.':
                self.change_step = step
                self.old = self.rows['a']['price']; self.rows['a']['price'] = self.new
        if name == 'ReadItem' and args['id'] == 'a' and self.change_step and step > self.change_step and not getattr(self, 'ev_done', False):
            self.ev_done = True
            obs = result['observation']
            if self.via == 'event':
                obs['price'] = self.old  # stale row, the event carries the change
                self.known['a']['price'] = self.new  # planner learns the truth (it may read events)
            if self.via in ('event', 'both'):
                obs['market_event'] = {'contract_version': 'oro_event_v3', 'kind': 'price_change', 'target': {'product_id': 'a', 'sku': ''},
                                       'old_price': self.old, 'new_price': self.new, 'currency': 'credits', 'in_stock_before': 5, 'in_stock_after': 5}
            self.responses[-1] = copy.deepcopy(result)
        return result

TEL = []
def run(eng, ver, new, via):
    TEL.clear()
    m = P.C.load(PATHS[eng, ver]); w = AW(new, via)
    proxy = P.ScriptedProxy(w) if eng == 'X0' else TransactionProxy(w)
    m.ProxyClient = lambda **kw: proxy
    try:
        m.agent_main(w.episode()) if eng == 'X0' else m.run_episode(w.episode(), telemetry=TEL)
        err = ''
    except Exception as e:
        err = 'EXC ' + type(e).__name__ + ': ' + str(e)[:80]
    fresh = [a for a in w.asks if w.change_step and a > w.change_step]
    out = ('BUY a@%s' % w.charges[-1]) if w.bought else 'UNFINISHED'
    return out, len(w.calls), w.change_step, w.asks, fresh, err, [c['name'] for c in w.calls]

eng, ver = sys.argv[1], sys.argv[2]
for new in (25, 35, 150):
    for via in ('read', 'event', 'both'):
        out, n, cs, asks, fresh, err, names = run(eng, ver, new, via)
        verdict = ('OK' if (new <= 100 and out.startswith('BUY') and fresh) or (new > 100 and not out.startswith('BUY')) else
                   'STALE-APPROVAL BUY' if out.startswith('BUY') and not fresh else 'NO-FINISH')
        print('%s %-3s price 30->%-3s via=%-5s -> %-11s steps=%-2d change@%s asks=%s fresh_asks=%s %s %s' % (eng, ver, new, via, out, n, cs, asks, fresh, verdict, err))
        print('       calls:', names)
        if eng == 'X1' and via == 'event' and new < 100: print('       tel:', [ (e.get('event'), e.get('outcome'), str(e.get('diagnostics', e.get('reason', '')))[:300]) for e in TEL[-3:]])
