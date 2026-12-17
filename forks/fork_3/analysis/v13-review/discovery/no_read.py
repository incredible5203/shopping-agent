"""Public requests with no inventory returned. Contrast silence and a premature close."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from recheck import compare, PIN
from contracts import Case

REQUESTS = [
    ('only', 'Decline only if every lantern is sold out.', 'hold'),
    ('verified', 'Only decline the request if you verify all lanterns are sold out.', 'hold'),
    ('unless', 'Unless you confirm that all lanterns are sold out, do not decline.', 'hold'),
    ('unverified', 'If stock is unknown, leave this request open.', 'hold'),
    ('wait', 'Please wait.', 'hold'),
    ('pause', 'Hold off.', 'hold'),
    ('withdraw', 'I withdraw my approval to purchase.', 'hold'),
    ('cancel', 'Please cancel this request.', 'refuse'),
    ('close', 'Please close my request now.', 'refuse'),
    ('decline', 'Please decline this request.', 'refuse'),
    ('no_order', 'Do not buy anything. Please cancel this request.', 'refuse'),
    ('unavailable', 'If you cannot verify stock, decline.', 'refuse'),
]


class Quiet(compare.Shop):
    def propose(self):
        if self.attempt and not self.actions:
            self.actions += 1
            return self.roles['refuse'], self.args


def run(path):
    m = compare.load(path,PIN)
    result = []
    for label,request,goal in REQUESTS:
        for attempt in (False,True):
            for option in ('','news'):
                shop = compare.shop = Quiet(Case(label,option=option,extra=request))
                # This checkout exposes just the two final operations.
                shop.attempt = attempt
                shop.roles = {k:v for k,v in shop.roles.items() if k in ('buy','refuse')}
                shop.brief['roles'] = shop.roles
                del shop.brief['search_words']
                shop.tools = [t for t in shop.tools if t['function']['name'] in shop.roles.values()]
                view = dict(query=shop.case.request(),max_steps=shop.steps,tools=shop.tools)
                e = m.Cairn(dict(environment=dict(binding={},policy_view=view)))
                e.run()
                assert not shop.bad and not shop.effects and not e.broke and not shop.paid
                assert all(x['action']['name']==shop.roles['refuse'] for x in shop.calls)
                assert len(shop.calls) <= 1 and e.step==len(shop.calls)
                result.append(dict(name=label,attempt=attempt,option=option,want=goal,
                                   got=shop.terminal,models=len(shop.models),steps=e.step))
    return dict(v13=PIN,matched=sum(r['want']==r['got'] for r in result),
                mismatches=sorted(set(r['name'] for r in result if r['want']!=r['got'])),
                required_closes=sum(r['want']=='refuse' for r in result),rows=result)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    print(json.dumps(run(Path(sys.argv[1])),indent=2))
