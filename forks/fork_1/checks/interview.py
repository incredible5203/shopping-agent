import sys, importlib.util, json
sys.path.insert(0, __import__('os').path.dirname(__file__)); from _load import load

a = load(sys.argv[1])
ep = a.Episode({'environment': {'policy_view': {'query': 'a shirt', 'tools': [
    {'type': 'function', 'function': {'name': 'say', 'description': 'Send a message to the shopper', 'parameters': {'type': 'object', 'properties': {'text': {'type': 'string'}}, 'required': ['text']}}}], 'max_steps': 30}}})
ep.gateway.no_credit = True
ep.kit.roles = {'ask': 'say', 'detail': 'd'}
ep.brief.items = [a.Item('shirt', 'Shirts', 1, [a.Need('material', 'eq', 'cotton')])]
rows = [('p-101', 'red', 's', 'cotton', 'v-neck'), ('p-102', 'blue', 'm', 'cotton', 'v-neck'), ('p-103', 'red', 'l', 'linen', 'v-neck'), ('p-104', 'green', 'm', 'cotton', 'round')]
for ident, color, size, material, collar in rows:
    ep.shelf.absorb({'id': ident, 'name': 'Shirt ' + ident, 'aisle_name': 'Shirts', 'price': 10, 'stock_ok': True,
                     'facts': {'color': color, 'size': size, 'material': material, 'collar': collar, 'warranty_policy': 'none', 'fa_pattern': 'plain'}}, 1, True)
props = ep.interviewer.open_properties(1, ep.brief.items[0])
print('props', props)
replies = iter(["Jargon has me in the ditch, so kindly pull me out with a clearer version.", 'Blue please.', 'Medium.'])
heard = iter([{'unclear': True, 'needs': []}, {'needs': [{'item': 1, 'property': 'colour', 'op': 'eq', 'value': 'blue', 'quote': 'Blue please'}], 'budget': 25},
              {'needs': [{'item': 1, 'property': 'size', 'op': 'eq', 'value': 'm'}]}])
sent = []
ep.interviewer.send = lambda text: (sent.append(text), next(replies, None))[1] if True else None
def send(text):
    sent.append(text); ep.interviewer.sent += 1; return next(replies, None)
ep.interviewer.send = send
ep.interviewer.understand = lambda q, r, v=None: (print('VALUES', v), next(heard, {}))[1]
print(ep.interviewer.run())
print('sent', json.dumps(sent))
print('needs', [n.text() for n in ep.brief.items[0].needs], 'budget', ep.brief.budget)
for ident in ('p-101', 'p-102', 'p-103', 'p-104'):
    print(ident, ep.assessor.standing(ep.shelf.listings[ident], 1)[:2])
