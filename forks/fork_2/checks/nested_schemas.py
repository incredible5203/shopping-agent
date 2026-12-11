"""Offline cases for D8: tool schemas with `$ref`, `allOf`, `anyOf` and `oneOf` (agent_v4 plan).

**The defect.** `_shape` and the schema readers handled flat objects and simple arrays. A tool whose parameters use
`$ref`, `allOf`, `anyOf` or `oneOf` was shaped wrongly, or its fields were not found. The assumption was that tool
parameters are flat.

**The change.** `_resolved` is applied to each tool's parameters at intake:
- local references are inlined;
- `allOf` is merged;
- simple `anyOf`/`oneOf` branches are exposed as a type list.

`_shape` then picks the branch a value fits, and fills a missing required argument that has a `const`, a `default`, a
single allowed value, or an object type with nothing required.

**The cases.** Synthetic tools built from general JSON-schema patterns, no world's tool list. Each case must produce
a valid argument object and no fault:
- shaping model-style arguments;
- the agent's own message builder, for an ask tool behind a `$ref`.

D43's held-out interface set measures the same axis in full and is run by someone who does not build fork_2.

Usage: python3 -I checks/nested_schemas.py AGENT_PATH
"""
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')

QUERY_IN_OBJECT = {'type': 'object', 'properties': {'query': {'$ref': '#/$defs/Query'}}, 'required': ['query'],
                   '$defs': {'Query': {'type': 'object', 'properties': {'text': {'type': 'string'}, 'page': {'type': 'integer', 'default': 1}},
                                       'required': ['text', 'page'], 'additionalProperties': False}}}
FILTERS_REF = {'type': 'object', 'properties': {'words': {'type': 'string'}, 'filters': {'$ref': '#/definitions/Filters'}},
               'required': ['words', 'filters'], 'definitions': {'Filters': {'type': 'object', 'properties': {'in_stock': {'type': 'boolean'}}}}}
TERMS_ANYOF = {'type': 'object', 'properties': {'terms': {'anyOf': [{'type': 'string'}, {'type': 'array', 'items': {'type': 'string'}}]}},
               'required': ['terms']}
CART_ALLOF = {'allOf': [{'type': 'object', 'properties': {'listing': {'type': 'string'}}, 'required': ['listing']},
                        {'type': 'object', 'properties': {'count': {'type': 'integer', 'minimum': 1}}, 'required': ['count']}]}
MODE_ONEOF = {'type': 'object', 'properties': {'words': {'type': 'string'},
                                              'mode': {'oneOf': [{'const': 'text'}, {'const': 'category'}]},
                                              'sort': {'type': 'string', 'enum': ['relevance']}},
              'required': ['words', 'sort']}
ASK_REF = {'type': 'object', 'properties': {'message': {'$ref': '#/$defs/Msg'}}, 'required': ['message'],
           '$defs': {'Msg': {'type': 'object', 'properties': {'body': {'type': 'string', 'maxLength': 400}}, 'required': ['body']}}}

SHAPES = [
    ('a search query nested in an object behind a $ref, with a defaulted page', QUERY_IN_OBJECT, {'query': {'text': 'wool socks'}},
     lambda v: v == {'query': {'text': 'wool socks', 'page': 1}}),
    ('a required filters object behind a definitions $ref, left out by the caller', FILTERS_REF, {'words': 'kettle'},
     lambda v: v.get('filters') == {} and v.get('words') == 'kettle'),
    ('anyOf string or list of terms: a string stays a string', TERMS_ANYOF, {'terms': 'red mug'}, lambda v: v == {'terms': 'red mug'}),
    ('anyOf string or list of terms: a list stays a list', TERMS_ANYOF, {'terms': ['red', 'mug']}, lambda v: v == {'terms': ['red', 'mug']}),
    ('allOf of two parts: both required fields kept, a string count coerced', CART_ALLOF, {'listing': 'p-1', 'count': '2'},
     lambda v: v == {'listing': 'p-1', 'count': 2}),
    ('a required single-value enum filled', MODE_ONEOF, {'words': 'lamp'}, lambda v: v.get('sort') == 'relevance' and v.get('words') == 'lamp'),
]


def main():
    m, _client = LIB['load'](sys.argv[1])
    resolved = getattr(m, '_resolved', lambda s: s)
    good = 0
    total = 0
    for name, schema, value, ok in SHAPES:
        faults = []
        got = m._shape(value, resolved(schema), 'args', faults)
        passed = not faults and ok(got)
        good += passed
        total += 1
        print('ok ' if passed else 'BAD', name, '|', got, faults)
    tools = [{'type': 'function', 'function': {'name': 'tell_shopper', 'description': 'send a message to the shopper', 'parameters': ASK_REF}}]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 30}, 'binding': {}}})
    ep.roles = {'ask': 'tell_shopper'}
    args = ep.message_args('What colour would you like for the mug?')
    faults = []
    shaped = m._shape(args or {}, ep.schemas['tell_shopper'], 'args', faults)
    passed = bool(args) and not faults and shaped == {'message': {'body': 'What colour would you like for the mug?'}}
    good += passed
    total += 1
    print('ok ' if passed else 'BAD', "the agent's message builder fills an ask tool behind a $ref |", shaped, faults)
    print('passed', good, 'of', total)


if __name__ == '__main__':
    main()
