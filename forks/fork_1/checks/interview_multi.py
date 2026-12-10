import sys
sys.path.insert(0, __import__('os').path.dirname(__file__)); from _load import load

a = load(sys.argv[1])
tools = [{'type': 'function', 'function': {'name': 'say', 'description': 'Send a message to the shopper', 'parameters': {'type': 'object', 'properties': {'text': {'type': 'string'}}, 'required': ['text']}}}]
ep = a.Episode({'environment': {'policy_view': {'query': sys.argv[2], 'tools': tools, 'max_steps': 60}}})
ep.gateway.no_credit = True
ep.kit.roles = {'ask': 'say', 'detail': 'd'}
ep.brief.read_literal_terms()
ep.brief.items = [a.Item('dresser', 'Dressers', 1, []), a.Item('nightstand', 'Nightstands', 1, [])]
rows = [('p-401', 'Dressers', {'color': 'white', 'material': 'oak', 'drawers': '3', 'finish': 'matte'}),
        ('p-402', 'Dressers', {'color': 'black', 'material': 'pine', 'drawers': '5', 'finish': 'gloss'}),
        ('p-403', 'Dressers', {'color': 'white', 'material': 'pine', 'drawers': '3', 'finish': 'satin'}),
        ('p-501', 'Nightstands', {'color': 'grey', 'height': '50 cm', 'style': 'modern'}),
        ('p-502', 'Nightstands', {'color': 'brown', 'height': '60 cm', 'style': 'rustic'})]
for ident, aisle, facts in rows:
    ep.shelf.absorb({'id': ident, 'name': aisle + ' ' + ident, 'aisle_name': aisle, 'price': 10, 'stock_ok': True, 'facts': facts}, 1, True)
def send(text):
    ep.interviewer.sent += 1; print('Q:', text); return "No preference."
ep.interviewer.send = send
ep.interviewer.understand = lambda q, r, v=None: {'needs': [], 'no_preference': []}
ep.interviewer.run()
print('pacing', ep.brief.literal.get('pacing'))
