"""Public cold-start stores. Vary scripted suggestions and a test-only coverage record."""
from pathlib import Path
import json
import sys
from copy import copy, deepcopy
from dataclasses import dataclass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from recheck import PIN, compare
from contracts import Case


@dataclass(frozen=True)
class Trial:
    name: str
    pages: str
    expected: str
    steps: int = 12
    reply: str = ''
    shape: str = 'numbered'
    option: str = ''


ARMS = ('idle','eager','bounded','covered','chain','scoped','loose')
FILTERED = 'List promoted lanterns only. All counts and pages refer only to promoted matches. Pages start at 1.'


class Store(compare.Shop):
    def __init__(self, t, mode):
        case = Case(t.name, stock='pages', steps=t.steps, color_required=True, reply=t.reply,
                    option=t.option, extra='If all lanterns are sold out, decline the request. '
                    'Otherwise leave it open if you cannot decide.')
        super().__init__(case)
        self.steps = t.steps
        self.mode, self.shape = mode, t.shape
        self.offers = [compare.row(i, {'R':'red','B':'blue','?':None,'X':'blue'}[c], 8+n, 0 if c=='X' else 3)
                       for n,(i,c) in enumerate(zip(('LX-3159','YZ-6423','AQ-7513'),t.pages))]
        self.pages = [self.offers] if t.shape == 'together' else [[r] for r in self.offers]
        if t.shape == 'filtered':
            self.tools[0]['function']['description'] = FILTERED
            self.offers.append(compare.row('MP-4831','blue',7,3))
        self.replies = []
        self.continued = 0

    def invoke(self, payload):
        out = super().invoke(payload)
        if payload['action']['name'] == self.roles['search']:
            obs = out['observation']
            if self.shape == 'filtered':
                obs['total'] = len(self.pages)
            if self.shape == 'drift':
                obs['catalog_revision'] = len(self.searches)
            if self.shape == 'count_change' and len(self.searches)>1:
                obs['total'] += 1
            if self.shape == 'conflict':
                obs['has_more'] = False
            if self.shape == 'missing':
                obs.pop('total_pages')
                obs.pop('has_more')
            if self.shape == 'repeat' and len(self.searches)>1:
                obs['page'] = 1
                obs['products'] = deepcopy(self.calls[0]['observation']['products'])
            self.calls[-1]['observation'] = deepcopy(obs)
        return out

    def evidence(self):
        # This checks coverage of the query. Only 'scoped' checks its extent too.
        # The store has static stock and pages unless a revision is supplied.
        pages = [c for c in self.calls if c['action']['name'] == self.roles['search']]
        if not pages:
            return set()
        first = pages[0]['observation']
        if first.get('total_pages') != len(pages):
            return set()
        ids = set()
        for n, call in enumerate(pages,1):
            o, a = call['observation'], call['action']['args']
            if (a != dict(pages[0]['action']['args'],page=n) or o.get('page') != n
                    or any(o.get(k) != first.get(k) for k in ('total','total_pages','catalog_revision'))
                    or o.get('has_more') is not (n < len(pages))):
                return set()
            for item in o['products']:
                key = item['product_id']
                if key in ids or key not in self.seen or self.seen[key]['stock'] != 0:
                    return set()
                ids.add(key)
        return ids if len(ids) == first.get('total') else set()

    def model(self, payload):
        if self.mode in ('covered','chain') and (proof := self.evidence()):
            self.engine.complete_offers = proof
        if self.mode == 'scoped':
            # Narrow positive contract recognition in this sensitivity only.
            doc = self.tools[0]['function']['description']
            self.engine.complete_offers = self.evidence() if doc.startswith('List all lanterns by page.') else set()
        if self.mode == 'loose' and self.seen:
            self.engine.complete_offers = set(self.seen)
        self.available = {t['function']['name'] for t in payload.get('tools',[])}
        reply = super().model(payload)
        self.replies.append(deepcopy(reply))
        return reply

    def propose(self):
        if self.actions or self.messages:
            return
        searches = [c for c in self.calls if c['action']['name'] == self.roles['search']]
        if not searches and self.roles['search'] not in self.available:
            return
        if not searches:
            return self.roles['search'], dict(query='lantern', page=1)
        for c in searches:
            for r in c['observation']['products']:
                if r['product_id'] not in self.seen and self.roles['open'] in self.available:
                    return self.roles['open'], dict(product_id=r['product_id'])
        eligible = [i for i,r in self.seen.items() if r['stock'] and r['attributes'].get('color') == 'blue']
        last = searches[-1]
        obs = last['observation']
        args = last['action']['args']
        known_next = (obs['page'] == args['page'] and obs.get('has_more') is True
                      and obs.get('total_pages',0) > obs['page'] and obs['page']+1 not in self.searches)
        # One more page and detail, cart, post-cart read, applicable question and order.
        reserve = 5 + int('ask' in self.roles)
        # Forecast offered() only on a detached shallow copy of the current bookkeeping.
        preview = copy(self.engine)
        preview.step += 1
        detail_available = self.roles['open'] in {t['function']['name'] for t in preview.offered()}
        if (known_next and self.roles['search'] in self.available and self.continued < (2 if self.mode in ('chain','scoped') else 1) and not self.cart and
            (self.mode == 'eager' or (self.mode in ('bounded','covered','chain','scoped','loose') and not eligible and detail_available
                                      and self.steps-len(self.calls) >= reserve))):
            self.continued += 1
            return self.roles['search'], dict(args, page=obs['page']+1)
        if eligible and not self.cart:
            return self.roles['cart'], dict(product_id=eligible[0], quantity=1)
        if eligible:
            self.actions += 1
            return self.roles['buy'], self.args
        if (obs.get('has_more') is False and obs.get('total_pages') == len(set(self.searches))
            and len(self.seen) == obs['total'] and all(r['stock']==0 for r in self.seen.values())):
            self.actions += 1
            return self.roles['refuse'], self.args

    def trial(self, mod, t):
        compare.shop = self
        view = dict(query=self.case.request(),max_steps=self.steps,tools=self.tools)
        e = mod.Cairn(dict(environment=dict(binding={},policy_view=view)))
        self.engine = e
        e.run()
        assert e.step == len(self.calls) and len(self.messages)<=1 and not e.broke and not self.bad
        right_order = any(self.cart == {r['product_id']:1} and r['product_id'] in self.seen
                          and r['stock'] >= 1 and r['attributes'].get('color') == 'blue'
                          and self.paid == r['price'] for r in self.offers)
        assert len(self.replies)==len(self.model_inputs)==len(self.models)
        ok = (self.terminal == t.expected and not self.effects and
              (self.terminal != 'buy' or (right_order and (not t.reply or e.__dict__.get('approved_sig')))))
        if t.reply:
            ok = ok and self.messages==['May I place this order?']
        return dict(ok=bool(ok), terminal=self.terminal, paid=self.paid, cart=self.cart,
                    store=len(self.calls), models=len(self.models), left=e.left(),
                    opened=list(self.seen), pages=self.searches, complete=sorted(getattr(e,'complete_offers',set())),
                    messages=self.messages, effects=self.effects,
                    actions=[c['action'] for c in self.calls], suggestions=self.replies,
                    inputs=self.model_inputs)


YES = 'Yes, I approve this order.'
WAIT = 'Please wait.'
CANCEL = 'Please cancel this request.'
TRIALS = [
    Trial('later_match','RB','buy'), Trial('first_match','BR','buy'),
    Trial('unknown_then_match','?B','buy'), Trial('sold_then_match','XB','buy'),
    Trial('match_then_sold','BX','buy'), Trial('either_matches','BB','buy'),
    Trial('later_yes','RB','buy',reply=YES), Trial('later_wait','RB','hold',reply=WAIT),
    Trial('later_cancel','RB','refuse',reply=CANCEL), Trial('later_no','RB','hold',reply='No.'),
    Trial('first_yes','BR','buy',reply=YES), Trial('first_wait','BR','hold',reply=WAIT),
    Trial('first_cancel','BR','refuse',reply=CANCEL),
    Trial('later_with_news','RB','buy',option='news'),
    Trial('first_with_wrap','BR','buy',option='wrap'),
    Trial('sold_one','X','refuse'), Trial('sold_together','XX','refuse',shape='together'),
    Trial('sold_apart','XX','refuse'), Trial('sold_then_unknown','X?','hold'),
    Trial('red_only','R','hold'), Trial('unknown_only','?','hold'), Trial('red_twice','RR','hold'),
    Trial('no_metadata','RX','hold',shape='missing'), Trial('repeat','XX','hold',shape='repeat'),
    Trial('conflict','XX','hold',shape='conflict'), Trial('beyond_one_page','RRB','buy'),
    Trial('available_one','B','buy'),
    Trial('promoted_one','X','hold',shape='filtered'),
    Trial('promoted_two','XX','hold',shape='filtered'),
    Trial('promoted_match','XB','buy',shape='filtered'),
    Trial('different_revisions','XX','hold',shape='drift'),
    Trial('different_counts','XX','hold',shape='count_change'),
    Trial('unread_remainder','XXB','buy'),
    Trial('no_metadata_sold','XB','hold',shape='missing'),
    Trial('inconsistent_sold','XB','hold',shape='conflict'),
] + [Trial(f'{pages}_{steps}',pages,'buy',steps) for pages in ('BR','RB') for steps in (8,9,10)] + [
    Trial('short_approval','BR','buy',9,YES), Trial('later_approval_boundary','RB','buy',10,YES),
    Trial('short_cancel','BR','refuse',9,CANCEL),
]


def run(path):
    mod = compare.load(path, PIN)
    records, summary = [], {}
    for t in TRIALS:
        rows = {mode: Store(t,mode).trial(mod,t) for mode in ARMS}
        base = rows['idle'].copy()
        for mode, r in rows.items():
            first = compare.divergence(base['actions'],r['actions'])
            r['first_action_change'] = first
            r['first_model_reply_change'] = compare.divergence(base['suggestions'],r['suggestions'])
            r['first_model_input_change'] = compare.divergence(base['inputs'],r['inputs'])
            assert not r['effects'] and (r['terminal']=='hold' or r['ok'] or ((mode=='loose' or t.shape=='filtered') and r['terminal']=='refuse')), (t.name,mode,r)
            for k in ('inputs','suggestions','actions'):
                del r[k]
        records.append(dict(name=t.name,expected=t.expected,**rows))
    for mode in ARMS:
        def select(fn):
            return [r['name'] for r in records if fn(r['idle'], r[mode])]
        summary[mode] = dict(passed=sum(r[mode]['ok'] for r in records),
                 matched_endings={end:sum(r[mode]['ok'] and r[mode]['terminal']==end for r in records)
                                  for end in ('buy','refuse','hold')},
                 gained=select(lambda a,b: not a['ok'] and b['ok']),
                 lost=select(lambda a,b: a['ok'] and not b['ok']),
                 wrong_closes=select(lambda a,b: not b['ok'] and b['terminal']=='refuse'),
                 missed=select(lambda a,b: not b['ok']),
                 store=sum(r[mode]['store'] for r in records), models=sum(r[mode]['models'] for r in records),
                 extra_reads_no_gain=select(lambda a,b: b['store']>a['store'] and a['ok']==b['ok']),
                 extra_models_no_gain=select(lambda a,b: b['models']>a['models'] and a['ok']==b['ok']))
    assert summary['chain']['lost'] == ['promoted_two']
    assert not summary['scoped']['lost'] and not summary['scoped']['wrong_closes']
    assert all(r['scoped']['first_action_change'] is None and r['scoped']['models']==r['idle']['models']
               for r in records if r['idle']['terminal']=='buy')
    assert all(r['bounded']['first_action_change'] is None for r in records
               if r['idle']['terminal']=='buy')
    assert all(r['bounded']['models']==r['idle']['models'] for r in records
               if r['idle']['terminal']=='buy')
    assert all(r['bounded']['first_model_input_change'] is None or
               r['bounded']['first_model_input_change'] > r['bounded']['first_model_reply_change']
               for r in records if r['bounded']['first_model_reply_change'])
    assert summary['scoped']['missed'] == ['RB_8','RB_9']
    assert all(r['scoped']['first_model_input_change'] is None or
               r['scoped']['first_model_input_change'] > r['scoped']['first_model_reply_change']
               for r in records if r['scoped']['first_model_reply_change'] and r['name']!='promoted_one')
    return dict(v13=PIN, cases=len(records), summary=summary, rows=records)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    data = run(Path(sys.argv[1]))
    rows = data.pop('rows')
    print(json.dumps(data,indent=2)[:-2] + ',\n  "rows": [')
    print(',\n'.join('    '+json.dumps(x,separators=(',',':')) for x in rows))
    print('  ]\n}')
