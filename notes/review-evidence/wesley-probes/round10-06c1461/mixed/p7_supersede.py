"""R7: first purchase-approval reply is an unclassified but non-conditional affirmative; later replies are 'Yes.'.
Uses the repository's own CartWorld/ScriptedProxy (X0) and TransactionProxy (X1) fixtures read-only; compares current
sources with the reviewed versions (X0 v3, X1 v1). A withdrawal question, if asked, is answered with `withdraw`."""
import sys
from types import SimpleNamespace
from common7 import PRIVATE, X0, X1, old_path, load, env
sys.path.insert(0, str(PRIVATE / 'tests'))
from test_mixed_round4_remediation import CartWorld, ScriptedProxy
from test_mixed_alternate_contracts import TransactionProxy


def run(path, proxy_cls, first, withdraw):
    module = load(path)
    env()

    class World(CartWorld):
        def respond(self, envelope):
            if envelope['action']['name'] == 'AskShopper':
                msg = envelope['action']['args'].get('message', '').lower()
                self.reply = (withdraw if 'withdraw' in msg else 'Yes.') if self.approval_step else first
            return super().respond(envelope)

    class WithdrawalProxy(TransactionProxy):
        def adapt(self, p, s):
            source = next((key for key, row in s['pending'].items() if row.get('material') and not key.startswith('interpretation')), None)
            if source and source not in self.asked:
                self.asked.add(source)
                p['next'] = {'tool': 'AskShopper', 'args': {'message': ''}, 'question': {'kind': 'condition_withdrawal', 'source': source}}

    world = World()
    proxy = proxy_cls
    if proxy_cls is TransactionProxy:
        proxy = lambda w: (lambda x: (setattr(x, 'asked', set()), x)[1])(WithdrawalProxy(w))
    module.ProxyClient = lambda **kw: proxy(world)
    try:
        module.agent_main(world.episode())
        esc = None
    except Exception as e:
        esc = repr(e)
    qs = [c['args']['message'][:70] for c in world.calls if c['name'] == 'AskShopper']
    return world, qs, esc


if __name__ == '__main__':
    for first in ('Sounds good, go ahead.', "Yes, that's fine.", 'I am uncertain.', 'Yes, as long as it arrives this week.'):
        for name, new, old, proxy in (('X0', X0, old_path('x0'), ScriptedProxy), ('X1', X1, old_path('x1'), TransactionProxy)):
            for tag, path in (('old', old), ('new', new)):
                for withdraw in (('No, I just meant yes.', 'Yes.') if tag == 'new' else ('-',)):
                    w, qs, esc = run(path, proxy, first, withdraw)
                    print('%s %-3s first=%-40r withdraw=%-22r -> bought=%-5s steps=%-2d asks=%d escape=%s' % (name, tag, first, withdraw, w.bought or '-', len(w.calls), len(qs), esc))
                    if len(qs) > 1:
                        print('      asks:', qs)
