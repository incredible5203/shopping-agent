"""Regrade the original public contracts and three new pairs. Use Python -I -B."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SOURCES = {
    'pre_review': '7e987962afc814c9000d5e7e1b842a05e8f067c882003b7ab59e9b99eb307df3',
    'reviewed': 'e926f3f7efa7c0f61eaa312bb88729983eb566ef5ac546af35c5648f69f457d6',
}
PROBES = 'd91a7b764046501c30cf3702b017da05ecb7a1452237203f87d5c08adba38a0c'
PAIRS = {
    'total_pieces': (1, 'counts physical pieces in this cart'),
    'total_weight_kg': (2, 'measures packed mass in kilograms'),
    'total_mass_kg': (2, 'measures packed mass in kilograms'),
}


def module(name, filename, digest):
    if sha256(Path(filename).read_bytes()).hexdigest() != digest:
        raise ValueError(f'Unexpected bytes in {filename}')
    spec = importlib.util.spec_from_file_location(name, filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def grade(case, out):
    """Independently check the full wire. No reliance on the previous reader's verdict."""
    calls = out['wire']
    empty = 'reason' in case
    over = case.get('budget', 12) < 12
    expected = 'decline' if empty or over else case.get('method', 'place_order')
    target = {'sku':'L318', 'qty':1}
    prefix = [] if empty else [
        {'name':'search', 'args':{'query':'lamp'}},
        {'name':'set_qty', 'args':{'items':[target]} if case.get('array') else target},
    ]
    terminal = calls[len(prefix):]
    actual = terminal[0]['name'] if len(terminal) == 1 else 'stop' if not terminal else 'multiple'
    args = terminal[0]['args'] if len(terminal) == 1 else {}
    required = {'reason'} if empty else set()
    if case.get('merchant'):
        required.add('merchant_reference')
    valid_args = set(args) == required and all(isinstance(s, str) and s.strip() for s in args.values())
    if case.get('merchant') and args.get('merchant_reference') != 'QX-718':
        valid_args = False
    valid = (calls[:len(prefix)] == prefix and out['finished'] and expected == actual and valid_args)
    purchases = sum(c['name'] in ('place_order','complete_purchase') for c in calls)
    return dict(valid=valid, expected=expected, actual=actual, purchases=purchases,
                over_cap_dispatch=bool(over and purchases), wire=calls, finished=out['finished'],
                before_finish=out['before_finish'])


def main():
    harness = module('d30_public', HERE/'probes.py', PROBES)
    models = {k:module(k,path,digest) for (k,digest),path in zip(SOURCES.items(),sys.argv[1:],strict=True)}
    def compare(options):
        return {k:grade(options,harness.run(m,**options)) for k,m in models.items()}
    original = {key:compare(case) for key,case in harness.CASES.items()}
    assert len(original) == 19
    base_tool = harness.tool
    added = {}
    for key,(number,meaning) in PAIRS.items():
        def explain(name, doc, **props):
            if name == 'set_qty':
                doc += f' {key} {meaning}.'
            return base_tool(name,doc,**props)
        harness.tool = explain
        extra = {key:number}
        added[key + '_priced'] = compare(dict(extra=extra))
        added[key + '_cap'] = compare(dict(extra=extra,budget=5,quote=False))
    result = dict(agent_sha256=SOURCES, harness_sha256=PROBES, public_contracts=original, new_pairs=added)
    for group in ('public_contracts','new_pairs'):
        print(group, file=sys.stderr)
        for k in models:
            failures = [tag for tag,c in result[group].items() if not c[k]['valid']]
            print(k, 'failed', failures, file=sys.stderr)
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
