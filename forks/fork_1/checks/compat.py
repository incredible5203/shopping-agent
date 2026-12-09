import sys
sys.path.insert(0, __import__('os').path.dirname(__file__)); from _load import load
a = load(sys.argv[1])
ep = a.Episode({'environment': {'policy_view': {'query': 'a slipcover that fits my Harsi 801', 'tools': [], 'max_steps': 40}}})
ep.gateway.no_credit = True
ep.kit.roles = {'detail': 'd'}
ep.brief.items = [a.Item('slipcover', 'Slipcovers', 1, [a.Need('compatibility', 'eq', 'Harsi 801')])]
rows = [
 'product_id: p-101 | item_label: Stretch Dining Chair Covers [RO2557] | list_price: 300 | in_stock: True | group_name: Slipcovers | narrative: Compatible with: ROR-5220. See part RO3139 for the rest. | traits_table: color=grey; material=spandex',
 'product_id: p-102 | item_label: Sofa Cover Set [RO7892] | list_price: 400 | in_stock: True | group_name: Slipcovers | narrative: Compatible with: ROR-1220, ROR-5230. | traits_table: color=blue; material=cotton',
 'product_id: p-103 | item_label: Chair Pad Cover [RO3526] | list_price: 350 | in_stock: True | group_name: Slipcovers | narrative: Compatible with: ROR-5220, Drata 622. Part RO7892 also fits: Harsi 801. | traits_table: color=tan; material=linen',
 'product_id: p-104 | item_label: Plain Cover [RO1111] | list_price: 100 | in_stock: True | group_name: Slipcovers | narrative: Fits: KAT-2510, KAT-2530. | traits_table: color=red; material=poly',
]
ep.shelf.absorb(a.normalise({'matches': rows}), 1, True)
for ident in ('p-101', 'p-102', 'p-103', 'p-104'):
    l = ep.shelf.listings[ident]
    print(ident, ep.assessor.compatible(l), ep.assessor.standing(l, 1)[:2])
