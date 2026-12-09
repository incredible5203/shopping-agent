import sys
sys.path.insert(0, __import__('os').path.dirname(__file__)); from _load import load
a = load(sys.argv[1])
tools = [{'type': 'function', 'function': {'name': 'say', 'description': 'Send a message to the shopper', 'parameters': {'type': 'object', 'properties': {'text': {'type': 'string'}}, 'required': ['text']}}}]
ep = a.Episode({'environment': {'policy_view': {'query': 'A dresser and a nightstand. Total of 3 messages from your side.', 'tools': tools, 'max_steps': 60}}})
ep.gateway.no_credit = True
ep.kit.roles = {'ask': 'say', 'detail': 'd'}
ep.brief.read_literal_terms()
ep.brief.items = [a.Item('dresser', 'Dressers', 1, []), a.Item('nightstand', 'Nightstands', 1, [])]
def put(rows):
    for ident, aisle, facts in rows:
        ep.shelf.absorb({'id': ident, 'name': aisle + ' ' + ident, 'aisle_name': aisle, 'price': 10, 'stock_ok': True, 'facts': facts}, 1, True)
def send(text):
    ep.interviewer.sent += 1; print('Q:', text); return 'No preference.'
ep.interviewer.send = send
ep.interviewer.understand = lambda q, r, v=None: {'needs': [], 'no_preference': []}
put([('p-401', 'Dressers', {'color': 'white', 'material': 'oak', 'finish': 'matte'}), ('p-402', 'Dressers', {'color': 'black', 'material': 'pine', 'finish': 'gloss'})])
print('-- first run (only dressers seen)'); ep.interviewer.run(); print('done', ep.interviewer.done, 'sent', ep.interviewer.sent)
put([('p-501', 'Nightstands', {'color': 'grey', 'height': '50 cm'}), ('p-502', 'Nightstands', {'color': 'brown', 'height': '60 cm'})])
print('-- second run (nightstands seen)'); ep.interviewer.run(); print('done', ep.interviewer.done, 'sent', ep.interviewer.sent)
