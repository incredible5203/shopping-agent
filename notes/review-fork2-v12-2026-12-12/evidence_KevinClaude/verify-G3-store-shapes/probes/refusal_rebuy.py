"""Offline: with the model unavailable (no_credit), the first checkout is refused with a race-shaped note
({"observation": {...}, "refusal": [note]}, finished False). Does the agent's ending code check out again at once?
Uses the repo's checks/finish.py fixture (in-process store, model stubbed with 503). Usage: python3 -I refusal_rebuy.py AGENT"""
import json, runpy, sys
FIX = runpy.run_path('/work/_tensor/oro/private/oro/forks/fork_2/checks/finish.py', run_name='fixture')
NOTES = {
    'stockout': "That pick is gone, mate, stalled right at the starting line, so we will need a new one.",
    'budget': "The furnace repair took a bite, so I'm working with 300 cents, US from now on.",
    'reprice': "Small storm warning: the listing for your suggestion has crept upward since we started chatting.",
}

class RefuseOnce(FIX['Store']):
    def __init__(self, listings, note, kind):
        super().__init__(listings)
        self.note, self.kind, self.refused = note, kind, False
    def respond(self, body):
        action = body.get('action') or {}
        if action.get('name') == 'checkout' and not self.refused:
            self.refused = True
            self.step += 1
            self.calls.append('checkout(refused)')
            if self.kind == 'stockout':
                for l in self.listings.values():
                    l['in_stock'] = False
            if self.kind == 'reprice':
                for l in self.listings.values():
                    l['price'] = int(l['price'] * 1.3)
            return {'observation': {'observation': {'fine_result': True}, 'refusal': [self.note]}, 'finished': False, 'step': self.step}
        return super().respond(body)

def run(m, client, kind, entry, steps):
    L = FIX['listing']('p-h00001', 'Hoodies', 280, {'color': 'black', 'material': 'cotton'})
    ep, _ = FIX['episode'](m, client, [L], [('hoodie', 'Hoodies', 1, ['color: black'])], budget=1000, steps=steps,
                           cart=[('p-h00001', 1)])
    store = RefuseOnce({'p-h00001': L}, NOTES[kind], kind)
    store.cart = {'p-h00001': 1}
    client.handler = store.respond
    err = None
    try:
        if entry == 'finish':
            ep.finish()
        elif entry == 'finish_again_then_finish':
            r = ep.finish(again=True)
            if not ep.finished:
                ep.finish()
        elif entry == 'bare_finish':
            ep.bare_finish()
            if not ep.finished:
                ep.bare_finish()
    except Exception as exc:
        err = f'{type(exc).__name__}: {exc}'[:160]
    return {'note': kind, 'entry': entry, 'max_steps': steps, 'calls': store.calls,
            'ended': store.ended[0] if store.ended else 'not ended', 'error': err}

m, client = FIX['load'](sys.argv[1])
for kind in ('stockout', 'budget', 'reprice'):
    for entry in ('finish', 'finish_again_then_finish', 'bare_finish'):
        for steps in (40, 6):
            print(json.dumps(run(m, client, kind, entry, steps)))
