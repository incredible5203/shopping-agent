import runpy, sys, json
H = runpy.run_path('' + __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'h.py') + '', run_name='h')
m = H['m']
R = getattr(m, '_resolved', lambda s: s)
S = m._shape
add = {'type': 'object', 'properties': {'op': {'const': 'add'}, 'item_id': {'type': 'string'}, 'quantity': {'type': 'integer'}}, 'required': ['op', 'item_id']}
rem = {'type': 'object', 'properties': {'op': {'const': 'remove'}, 'item_id': {'type': 'string'}}, 'required': ['op', 'item_id']}
nested = {'type': 'object', 'properties': {'change': {'oneOf': [add, rem]}}, 'required': ['change']}
top = {'oneOf': [add, rem]}
for name, schema, value in (('nested discriminated union', nested, {'change': {'op': 'remove', 'item_id': 'p-1'}}),
                            ('top-level discriminated union', top, {'op': 'remove', 'item_id': 'p-1'})):
    f = []
    out = S(value, R(schema), 'args', f)
    print(name, '| sent', json.dumps(value), '-> shaped', json.dumps(out), f)
# enum-typed discriminator variant
add2 = {'type': 'object', 'properties': {'op': {'type': 'string', 'enum': ['add']}, 'item_id': {'type': 'string'}}, 'required': ['op', 'item_id']}
rem2 = {'type': 'object', 'properties': {'op': {'type': 'string', 'enum': ['remove']}, 'item_id': {'type': 'string'}}, 'required': ['op', 'item_id']}
f = []; out = S({'op': 'remove', 'item_id': 'p-1'}, R({'oneOf': [add2, rem2]}), 'args', f)
print('enum discriminator | shaped', json.dumps(out), f)
