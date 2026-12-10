"""Offline cases for the transcript cache, the question form, the role checks on the request reading, and aisle
questions in a basket.

* Cache: a loop call to an Anthropic model marks the system head and the transcript's last message for caching; a
  request the provider refuses for its shape is sent again unmarked, and later calls stay unmarked.
* Questions: one property per message, named in plain words, for the item's own short name, with no listed
  alternatives; a property whose plain name is not a short noun phrase, or whose values are long free text, is not asked.
* Roles: a reading that maps a tool described as ending the task to a non-finishing role, or that names no checkout
  tool, is read again by the next model; such a mapping is never adopted.
* Aisles: in a basket, an item's aisle is not asked about before a listing named like the item is on the shelf.
Usage: python3 -I checks/v7.py AGENT_PATH
"""
import sys
from types import SimpleNamespace
sys.path.insert(0, __import__('os').path.dirname(__file__)); from _load import load

a = load(sys.argv[1])
results = []


def tool(name, description, props, required=()):
    return {'type': 'function', 'function': {'name': name, 'description': description,
                                             'parameters': {'type': 'object', 'properties': props, 'required': list(required)}}}


TOOLS = [tool('LookupItems', 'Search articles by words. Returns matching articles, 4 per page.', {'Words': {'type': 'string'}}, ['Words']),
         tool('ReadOffer', 'Return a single article in full, with its traits table.', {'Item': {'type': 'string'}}, ['Item']),
         tool('SetToCart', 'Set how many units of one article the cart holds (0 takes it out).', {'ChosenListingId': {'type': 'string'}, 'AmountTotal': {'type': 'integer'}}, ['ChosenListingId', 'AmountTotal']),
         tool('MessageUser', 'Pose a question to the shopper; the reply comes back as value.', {'MessageText': {'type': 'string'}}, ['MessageText']),
         tool('ConcludeTask', 'Finish the task. KindType commit checks out the cart as a purchase; no_order closes out with no purchase. Final: the chat accepts no more actions after this.',
              {'KindType': {'type': 'string', 'enum': ['commit', 'no_order']}}, ['KindType'])]


def episode(tools=(), steps=60, query='A cola and a router.'):
    ep = a.Episode({'environment': {'policy_view': {'query': query, 'tools': list(tools), 'max_steps': steps}}})
    ep.gateway.no_credit = False
    return ep


# Cache marking and its fallback
gw = episode().gateway
chat = [{'role': 'system', 'content': 'guide'}, {'role': 'user', 'content': 'request'}, {'role': 'tool', 'tool_call_id': 'c1', 'content': 'result'}]
marked = gw.cache_marked(a.FAST_MODEL, chat)
tail_marked = isinstance(marked[-1]['content'], list) and marked[-1]['content'][0].get('cache_control') is not None
head_marked = isinstance(marked[0]['content'], list)
results.append(('loop call to an Anthropic model: system head and last message marked for caching', head_marked and tail_marked, marked[-1]['content']))
results.append(('the transcript itself is not changed by marking', chat[-1]['content'] == 'result', chat[-1]))
results.append(('a call to another provider is not marked', gw.cache_marked(a.BACKUP_MODEL, chat) == chat, None))
results.append(('a two-message call marks only the system head', isinstance(gw.cache_marked(a.FAST_MODEL, chat[:2])[1]['content'], str), None))

sent = []


class Client:
    def post_verbose(self, path, body):
        tail = body['messages'][-1]['content']
        sent.append(isinstance(tail, list))
        if isinstance(tail, list):
            return SimpleNamespace(data=None, error={'status': 400, 'body': 'invalid content block'})
        return SimpleNamespace(data={'choices': [{'message': {'content': 'ok'}}], 'usage': {'cost': 0.0001}}, error=None)


gw = episode().gateway
gw.clients['llm'] = Client()
a.time.sleep = lambda s: None
first = gw.chat([a.FAST_MODEL], chat, 100)
second = gw.chat([a.FAST_MODEL], chat, 100)
results.append(('a shape refusal of the marked call is retried unmarked, and later calls stay unmarked',
                (first or {}).get('content') == 'ok' and (second or {}).get('content') == 'ok' and sent == [True, False, False] and gw.mark_tail is False, sent))

# Question form
ep = episode()
interviewer = ep.interviewer
item = a.Item("women's sweater or cardigan", '', 1, [])
interviewer.words[(1, 'sleeve length')] = 'sleeve length'
text = interviewer.question(item, [('sleeve length', ['long', 'short'])], False, 1)
results.append(('one property, short item name, no alternatives or extra clause',
                text == "What sleeve length would you like for the women's sweater?" and ',' not in text and ' or ' not in text, text))
results.append(('a plain name that is not a short noun phrase is refused',
                not a.noun_phrase("what it's made of") and not a.noun_phrase('where they will wear them') and a.noun_phrase('screen size'), None))
ep = episode(TOOLS, query='A pair of sneakers.')
ep.kit.roles = {'detail': 'ReadOffer'}
ep.brief.items = [a.Item('sneakers', 'Sneakers', 1, [])]
rows = [('p-1', {'color': 'white', 'product details': 'outer material: mesh toe style round, lining textile'}),
        ('p-2', {'color': 'black', 'product details': 'outer material: leather toe style pointed, lining cotton'}),
        ('p-3', {'color': 'grey', 'product details': 'outer material: canvas toe style round, lining none here'})]
for ident, facts in rows:
    ep.shelf.absorb({'id': ident, 'name': 'Sneakers ' + ident, 'aisle_name': 'Sneakers', 'price': 10, 'stock_ok': True, 'facts': facts}, 1, True)
names = [name for name, _, _ in ep.interviewer.open_properties(1, ep.brief.items[0])]
results.append(('a property whose values are long free text is not asked', 'color' in names and 'product details' not in names, names))

# Role checks on the request reading
kit = a.ToolKit(TOOLS)
results.append(('a reading that maps the finishing tool to a read role, with no checkout tool, is faulty',
                bool(kit.role_fault({'search': 'LookupItems', 'detail': 'ConcludeTask', 'cart': 'SetToCart'})), kit.role_fault({'detail': 'ConcludeTask'})))
results.append(('a reading that checks out with the finishing tool is sound',
                kit.role_fault({'search': 'LookupItems', 'detail': 'ReadOffer', 'cart': 'SetToCart', 'buy': 'ConcludeTask'}) == '', None))
kit.adopt_roles({'detail': 'ConcludeTask', 'cart': 'SetToCart'})
results.append(('the finishing tool is never adopted for a read role', kit.roles.get('detail') != 'ConcludeTask' and kit.role_of('ConcludeTask') in (None, 'buy', 'decline'), kit.roles))
ep = episode(TOOLS)
asked = []
answers = [{'items': [], 'roles': {'detail': 'ConcludeTask', 'cart': 'SetToCart'}},
           {'items': [], 'roles': {'search': 'LookupItems', 'detail': 'ReadOffer', 'cart': 'SetToCart', 'ask': 'MessageUser', 'buy': 'ConcludeTask'}}]
ep.gateway.ask_json = lambda prompt, models, max_tokens=1800: asked.append(models[0]) or answers[len(asked) - 1]
ep.plan()
results.append(('a faulty reading by the strong model is read again by the next model, and the sound one is adopted',
                asked == [a.STRONG_MODEL, a.FAST_MODEL] and ep.kit.roles.get('buy') == 'ConcludeTask' and ep.kit.roles.get('detail') == 'ReadOffer', (asked, ep.kit.roles)))

# Aisle questions in a basket
ep = episode(TOOLS)
ep.brief.items = [a.Item('router', '', 1, []), a.Item('cola', '', 1, [])]
calls = []
ep.gateway.ask_json = lambda prompt, models, max_tokens=1800: calls.append(prompt) or {'labels': []}
for ident, name, aisle in (('p-1', 'TP-Link wireless router', 'Routers'), ('p-2', 'Mesh router AC1200', 'Routers')):
    ep.shelf.absorb({'id': ident, 'name': name, 'aisle_name': aisle, 'price': 10, 'stock_ok': True, 'facts': {}}, 1, False)
before = ep.assessor.aisles(2)
results.append(('no aisle question for an item before a listing named like it is on the shelf', before is None and not calls, len(calls)))
ep.shelf.absorb({'id': 'p-3', 'name': 'Coca-Cola can 330ml', 'aisle_name': 'Soft Drinks', 'price': 2, 'stock_ok': True, 'facts': {}}, 2, False)
ep.gateway.ask_json = lambda prompt, models, max_tokens=1800: calls.append(prompt) or {'labels': ['Soft Drinks']}
after = ep.assessor.aisles(2)
results.append(('once such a listing is on the shelf, the aisle is asked and adopted', bool(calls) and after is not None and len(after) == 1, (len(calls), after)))

# Searching on before giving up an item whose seen candidates are all ruled out
class L:
    def __init__(self, ident, full=True):
        self.ident, self.full = ident, full


ep = episode(TOOLS, steps=60)
ep.brief.items = [a.Item('jam', '', 1, [])]
shelf = {'p-1': L('p-1')}
state = {'p-1': 'out', 'p-2': 'eligible'}
ep.candidates = lambda index: list(shelf.values())
ep.assessor.standing = lambda listing, index, variant=None: (state[listing.ident] if listing.full else 'open', [], [])
ep.assessor.is_read = lambda listing: listing.full
searched = []
ep.cover = lambda index, room: searched.append(room) or shelf.setdefault('p-2', L('p-2', False)) and 1
ep.read_many = lambda idents, limit=99: sum(1 for i in idents if not setattr(shelf[i], 'full', True))
ep.seek(1)
results.append(('an item whose seen candidates are all ruled out is searched on, and the new one read, while steps remain',
                bool(searched) and shelf['p-2'].full and ep.standing_left(1), (searched, {k: v.full for k, v in shelf.items()})))

# Declining through a finishing tool that also ends without buying
ep = episode(TOOLS)
plan = {'items': [], 'roles': {'search': 'LookupItems', 'detail': 'ReadOffer', 'cart': 'SetToCart', 'ask': 'MessageUser',
                               'buy': 'ConcludeTask', 'decline': 'ConcludeTask'},
        'buy_args': {'KindType': 'commit'}, 'decline_args': {'KindType': 'no_order'}}
ep.gateway.ask_json = lambda prompt, models, max_tokens=1800: plan
ep.plan()
ended = []
ep.refresh_cart = lambda: None
ep.checkout.lines = lambda: {}
ep.declinable = lambda: True
ep.step = lambda tool, args: ended.append((tool, dict(args))) or {}
ep.finish()
results.append(('with no separate decline tool, the code ends without buying through the finishing tool and its no-purchase arguments',
                bool(ended) and ended[-1][0] == 'ConcludeTask' and ended[-1][1].get('KindType') == 'no_order', ended))

for name, good, detail in results:
    print('ok ' if good else 'BAD', name, '|', str(detail)[:160])
print('passed', sum(bool(g) for _, g, _ in results), 'of', len(results))
