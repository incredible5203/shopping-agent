"""Honest per-task compilations of the real goal texts (quotes are verbatim substrings of the goal)."""
from world import GOALS

def facts(d): return d.get('facts') or {}

CFG = {
    't-4c419a2ae3': dict(search='shirt square neck', kind='Shirts', kind_quote='Shirts for me', budget=396,
        requirements=[{'id': 'collar', 'item': '1', 'field': 'collar', 'op': 'eq', 'value': 'square neck', 'hard': True, 'source_id': 'query', 'quote': "the collar's got to be a square neck"},
                      {'id': 'stock', 'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'source_id': 'query', 'quote': "Only what's on the shelf"}],
        fits=lambda d: facts(d).get('collar') == 'square neck', optional_question='Do you have a colour preference for the shirt?',
        decline_text='Nothing on the shelf is an in-stock square-neck shirt within 396 US cents.'),
    't-9bcd8e8a37': dict(search='polyester shirt', kind='shirt', kind_quote="I'm after a shirt", budget=405,
        requirements=[{'id': 'material', 'item': '1', 'field': 'material', 'op': 'one_of', 'value': ['polyester', '100% polyester'], 'hard': True, 'source_id': 'query', 'quote': "it's got to be polyester"},
                      {'id': 'stock', 'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'source_id': 'query', 'quote': "Only what's actually on the shelf"}],
        fits=lambda d: facts(d).get('material') in ('polyester', '100% polyester'), optional_question='Do you have a sleeve-length preference?',
        decline_text='Nothing on the shelf is an in-stock polyester shirt within 405 US cents.'),
    't-0040fbe66b': dict(search='router', kind='Routers', kind_quote="Routers are what I'm after", budget=1500, cheapest=True, pages=2, open=8,
        requirements=[{'id': 'voltage', 'item': '1', 'field': 'input_voltage', 'op': 'eq', 'value': '5v', 'hard': True, 'source_id': 'query', 'quote': 'the input voltage has to read 5V'},
                      {'id': 'stock', 'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'source_id': 'query', 'quote': "Only show me what's actually on the shelf"}],
        fits=lambda d: str(facts(d).get('input_voltage', '')).replace(' ', '') in ('5v',), optional_question='Do you have a power-consumption preference?',
        decline_text='Nothing on the shelf is an in-stock router with 5V input within 1500 US cents.'),
}
for t, c in CFG.items():
    for r in c['requirements']: assert r['quote'] in GOALS[t], (t, r['quote'])
    assert c['kind_quote'] in GOALS[t]

def encodings(task):
    n = CFG[task]['budget']
    return {'cents': {'budget': n, 'money_unit': 'US cents', 'price_unit': 'US cents'},
            'usd': {'budget': n / 100, 'money_unit': 'USD', 'price_unit': 'USD'},
            'nounit': {'budget': n, 'money_unit': '', 'price_unit': ''}}
