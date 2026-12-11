import runpy, sys, time, json
H = runpy.run_path('' + __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'h.py') + '', run_name='h')
m = H['m']
R, S = m._resolved, m._shape
# 1. pydantic v1 style enum behind allOf+$ref with description
s1 = {'type': 'object', 'properties': {'item_id': {'type': 'string'}, 'action': {'description': 'what to do', 'allOf': [{'$ref': '#/definitions/Action'}]}, 'quantity': {'type': 'integer'}},
      'required': ['item_id', 'action'], 'definitions': {'Action': {'title': 'Action', 'enum': ['add', 'remove'], 'type': 'string'}}}
r1 = R(s1)
print('allOf enum resolved ->', json.dumps(r1['properties']['action']))
f = []; print('shape action=ADD ->', S({'item_id': 'p-1', 'action': 'ADD'}, r1, 'args', f), f)
f = []; print('shape action=delete ->', S({'item_id': 'p-1', 'action': 'delete'}, r1, 'args', f), f)
# 2. recursive filter schema: time and size
s2 = {'type': 'object', 'properties': {'filter': {'$ref': '#/$defs/F'}}, '$defs': {'F': {'type': 'object', 'properties': {
      'and': {'type': 'array', 'items': {'$ref': '#/$defs/F'}}, 'or': {'type': 'array', 'items': {'$ref': '#/$defs/F'}},
      'not': {'$ref': '#/$defs/F'}, 'field': {'type': 'string'}, 'eq': {'type': 'string'}}}}}
t = time.time(); r2 = R(s2); dt = time.time() - t
print('recursive filter: %.2fs, json size %d' % (dt, len(json.dumps(r2))))
s3 = {'type': 'object', 'properties': {'q': {'$ref': '#/$defs/N'}}, '$defs': {'N': {'anyOf': [{'$ref': '#/$defs/N'}, {'type': 'string'}]}}}
t = time.time(); r3 = R(s3); print('self anyOf ref: %.2fs size %d' % (time.time() - t, len(json.dumps(r3))))
s4 = {'type': 'object', 'properties': {'n': {'$ref': '#/$defs/T'}}, '$defs': {'T': {'type': 'object', 'properties': {k: {'$ref': '#/$defs/T'} for k in 'abcdef'}}}}
t = time.time(); r4 = R(s4); print('six self-refs per node: %.2fs size %d' % (time.time() - t, len(json.dumps(r4))))
