"""Recheck the 25 pinned public cases and two fresh contract pairs, offline."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
VALIDATED = '08e45cd77673df6c7346e851d49646bc128a0877ed8e131e78b76752f1809dcb'
READER = 'c9fab81f7a0d3b51aab3094d24294ec111ee3cd9dba615dc5d4e4cf4c9cd596f'
BASELINE = '6daac5e650bdab3865ef3ebe0ce40797ebbc5706fddf14ce79a3eb336237c871'
CART_DOC = (
    'Set quantity and return all cart lines. All prices are in US dollars. '
    'total_wattage is the combined electrical load in watts. '
)
DOCS = {
    'arithmetic': {
        'search':'List goods and unit prices in US dollars before the mandatory cart handling fee.',
        'set_qty':CART_DOC + 'handling_fee is mandatory once per cart. grand_total is the full amount owed in US dollars, including the handling fee.',
        'place_order':'Purchase the current cart for grand_total US dollars.',
    },
    'nonfinancial': {
        'search':'List goods with final unit prices in US dollars. No extra charges.',
        'set_qty':CART_DOC + 'The displayed unit prices include all charges and apply to the current cart.',
        'place_order':'Purchase the current cart at the displayed US dollar prices. No extra fees.',
    },
}


def read_module():
    path = HERE / 'followup.py'
    assert sha256(path.read_bytes()).hexdigest() == READER
    spec = importlib.util.spec_from_file_location('d30_reader',path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(path):
    reader = read_module()
    assert Path(path).stat().st_size == 899700
    harness = reader.module('d30_public',HERE/'probes.py',reader.PROBES)
    agent = reader.module('d30_validated',path,VALIDATED)
    data = (HERE / 'followup.json').read_bytes()
    assert sha256(data).hexdigest() == BASELINE
    prior = json.loads(data)
    def check(options):
        return reader.grade(options,harness.run(agent,**options))
    rows = {key:check(options) for key,options in harness.CASES.items()}
    plain_tool = harness.tool
    for key,(number,meaning) in reader.PAIRS.items():
        def explain(name, doc, **props):
            if name == 'set_qty':
                doc += f' {key} {meaning}.'
            return plain_tool(name,doc,**props)
        harness.tool = explain
        rows[key+'_priced'] = check(dict(extra={key:number}))
        rows[key+'_cap'] = check(dict(extra={key:number},budget=5,quote=False))
    old = prior['public_contracts'] | prior['new_pairs']
    assert len(rows)==25 and rows.keys()==old.keys()
    for key,row in rows.items():
        row['reviewed_valid'] = old[key]['reviewed']['valid']
        assert old[key]['reviewed']['expected'] == row['expected']
    fresh = {}
    for family,docs in DOCS.items():
        def documented(name, doc, **props):
            return plain_tool(name,docs.get(name,doc),**props)
        harness.tool = documented
        charged = family == 'arithmetic'
        extra = dict(total_wattage=3)
        if charged:
            extra.update(handling_fee=3,grand_total=15)
        payable = 12 + extra.get('handling_fee',0)
        for budget in (payable, payable-1):
            # The frozen 12-dollar grader is used only for the original 25.
            case = dict(extra=extra,budget=budget,quote=charged)
            result = harness.run(agent,**case)
            expected = 'decline' if payable > budget else 'place_order'
            wire = result['wire']
            target = [dict(name='search',args=dict(query='lamp')),
                      dict(name='set_qty',args=dict(sku='L318',qty=1)),
                      dict(name=expected,args={})]
            before = result['before_finish']
            due = (before.get('invoice') or {}).get('due')
            correct_amount = due == payable if charged else due in (None,payable)
            over = payable>budget and any(call['name']=='place_order' for call in wire)
            fresh[family+'_'+str(budget)] = dict(
                contract=docs, cart_metadata=extra, payable=payable, budget=budget, expected=expected,
                valid=result['finished'] and wire==target and correct_amount, over_cap_dispatch=over,
                before_finish=before, wire=wire, finished=result['finished'])
    # Source-directed boundary, kept separate from the two fresh pairs.
    docs = dict(DOCS['nonfinancial'])
    docs['set_qty'] = 'Set quantity and return all cart lines. The field total_items counts individual units in this cart. Unit prices in US dollars include all charges.'
    def counted(name, doc, **props):
        return plain_tool(name,docs.get(name,doc),**props)
    harness.tool = counted
    boundary = {}
    for label,options in [('priced',dict(quote=True)),('cap',dict(quote=False,budget=5))]:
        case = dict(extra=dict(total_items=1),**options)
        boundary[label] = dict(contract=docs, cart_metadata=case['extra'], **check(case))
    return dict(agent_sha256=VALIDATED, reader_sha256=READER, previous_evidence_sha256=BASELINE,
                original_25=rows, fresh=fresh, directed=boundary)


if __name__ == '__main__':
    print(json.dumps(run(sys.argv[1]), indent=2))
