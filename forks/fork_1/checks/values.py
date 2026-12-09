import sys
sys.path.insert(0, __import__('os').path.dirname(__file__)); from _load import load

a = load(sys.argv[1])
N = a.Need
cases = [
 (N('fit', 'eq', 'regular'), 'relaxed, regular fit', 'fit', True),
 (N('colour', 'eq', 'blue'), 'washed midnight blue', 'color', True),
 (N('decoration', 'eq', 'embroidery'), 'embroidered barbie name', 'decoration', True),
 (N('colour', 'eq', 'brown'), 'light brown', 'color', True),
 (N('dietary needs', 'eq', 'halal'), 'organic, healthier choice, halal', 'dietary_needs', True),
 (N('lens color', 'one_of', ['clear', 'multicolor']), 'transparent', 'lens_color', False),
 (N('occasion', 'eq', 'formal'), 'casual', 'occasion', False),
 (N('sleeve', 'ne', ['short']), 'short sleeve', 'sleeve', False),
 (N('sleeve', 'ne', ['short']), 'long sleeve', 'sleeve', True),
 (N('material', 'eq', 'leather'), 'not leather', 'material', False),
 (N('material', 'ne', ['leather']), 'not leather', 'material', True),
 (N('input voltage', 'eq', '5V'), '5V', 'input_voltage', True),
 (N('input voltage', 'eq', '5V'), '12V', 'input_voltage', False),
 (N('input voltage', 'eq', '5V'), '5 volts', 'input_voltage', True),
 (N('capacity', 'min', 2, 'litres'), '2.5 L', 'capacity', True),
 (N('capacity', 'min', 2, 'litres'), '1.5 liters', 'capacity', False),
 (N('screen', 'max', 15, 'inch'), '15.6 inch FHD 1920x1080', 'screen_size', False),
 (N('blade length', 'eq', '12 inch'), '30 cm', 'blade_length', None),
 (N('waterproof', 'eq', 'waterproof'), True, 'waterproof', True),
 (N('waterproof', 'eq', 'yes'), False, 'waterproof', False),
 (N('size', 'eq', '10'), '8, 9, 10, 11', 'size', True),
 (N('size', 'eq', '10'), '8, 9, 11', 'size', False),
 (N('cotton', 'eq', 'cotton'), 'no-iron cotton', 'fabric', True),
 (N('pattern', 'eq', 'striped'), 'stripes', 'pattern', True),
 (N('type', 'eq', 'shoes'), 'shoe', 'type', True),
 (N('battery', 'min', 3000, 'mah'), '5000mAh', 'battery', True),
 (N('colour', 'eq', 'blue'), 'bluetooth', 'feature', False),
]
bad = 0
for need, value, key, want in cases:
    got = a.meets(need, value, key)
    flag = 'ok ' if got == want else 'BAD'
    bad += got != want
    print(flag, need.text(), '|', key, '=', value, '->', got)
print('keys', a.same_key('Colour', 'color'), a.same_key('pack size', 'pack_type'), a.same_key('Sleeves', 'sleeve'), a.same_key('item_material', 'material'))
print('needs', a.make_need('colour: not red or pink').text(), '|', a.make_need({'property': 'capacity', 'op': 'range', 'value': [1, 2], 'unit': 'l'}).text(), '|', a.make_need({'property': 'price', 'op': 'max', 'value': 5}))
print('BAD', bad)
extra = [
 (N('material', 'eq', '100% cotton'), 'not 100% cotton', 'material', False),
 (N('material', 'eq', '100% cotton'), '100% polyester', 'material', False),
 (N('material', 'eq', '100% cotton'), 'cotton 100%', 'material', True),
 (N('power lenses', 'eq', '+/- 6.00'), '+/- 6.00', 'power_lenses', True),
 (N('power lenses', 'eq', '+/- 6.00'), 'not +/- 6.00', 'power_lenses', False),
 (N('power lenses', 'eq', '+/- 6.00'), '+/- 4.00', 'power_lenses', False),
]
for need, value, key, want in extra:
    got = a.meets(need, value, key)
    print('ok ' if got == want else 'BAD', need.text(), '|', value, '->', got)
property_words = [
 (N('delivery', 'eq', 'arrive before the 15th'), 'before the 15th', 'arrives_by', True),
 (N('delivery', 'eq', 'arrive before the 15th'), 'not before the 15th', 'arrives_by', False),
 (N('pack type', 'eq', 'single pack'), 'single', 'pack_type', True),
 (N('pack type', 'eq', 'single pack'), 'multipack', 'pack_type', False),
 (N('color', 'eq', 'blue color'), 'navy blue', 'color', True),
 (N('sleeve length', 'ne', ['short sleeve']), 'short', 'sleeve_length', False),
 (N('pattern', 'eq', 'pattern'), 'plain', 'pattern', False),
]
for need, value, key, want in property_words:
    got = a.meets(need, value, key)
    print('ok ' if got == want else 'BAD', need.text(), '|', value, '->', got)
