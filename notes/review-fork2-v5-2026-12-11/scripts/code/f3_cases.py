import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
m, client = load(sys.argv[1])
R, S = m._resolved, m._shape
def run(tag, schema, value):
    f = []; out = S(value, R(schema), 'args', f); print(tag, '->', out, f)
run('flat case-only const', {'type': 'object', 'properties': {'op': {'const': 'add'}}}, {'op': 'ADD'})
run('flat const bool given as string, no type', {'type': 'object', 'properties': {'confirm': {'const': True}}, 'required': ['confirm']}, {'confirm': 'true'})
run('allOf enum intersection empty', {'allOf': [{'type': 'object', 'properties': {'s': {'enum': ['a', 'b']}}}, {'properties': {'s': {'enum': ['c']}}}]}, {'s': 'a'})
run('allOf integer vs number', {'allOf': [{'type': 'object', 'properties': {'q': {'type': 'number'}}}, {'properties': {'q': {'type': 'integer'}}}]}, {'q': 1.5})
run('oneOf two objects no discriminator, default filled from first branch', {'oneOf': [{'type': 'object', 'properties': {'item_id': {'type': 'string'}, 'mode': {'type': 'string', 'default': 'add'}}, 'required': ['item_id', 'mode']}, {'type': 'object', 'properties': {'sku': {'type': 'string'}}, 'required': ['sku']}]}, {'sku': 'x-1'})
run('$ref + allOf enum', {'$defs': {'c': {'type': 'string', 'enum': ['red', 'blue']}}, 'type': 'object', 'properties': {'c': {'allOf': [{'$ref': '#/$defs/c'}, {'enum': ['blue', 'green']}]}}}, {'c': 'red'})
