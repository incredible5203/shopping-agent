"""Read only released feedback. Write the reduced working data outside Git."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'v0'))
from races import HERO, PUBLIC, RUNS, read

EXTRA = {52: Path('../../harvest/race52-2026-12-13/raw2'), 55: RUNS/'anthony-2026-12-16/race55/raw'}

# The last complete shop receipt after all cart writes is the only cart comparison allowed.
# Columns are edit, receipt tool(s), line array, product key, quantity key and displayed total.
RECEIPTS = {
    'w-0a1d70c91597': ('HoldToBasket', ['SummaryMyItems'], 'your_trolley','item_id','qty_total','cart_total'),
    'w-8e8aeb57598c': ('hold_item', ['hold_item'], 'contents_lines','item_product_id','line_count','cart_running_total'),
    'w-b8a5cf662217': ('stash_to_basket', ['summary_my_items','stash_to_basket'], 'selection','ref_ref','item_pieces','running_total'),
    'w-0ce5e4072945': ('hold_to_cart', ['bag_items'], 'selection_items','item_product_id','amount_total','running_total'),
    'w-3c4469463556': ('set', ['bagItems'], 'current_selection','item_id','count','amount_due_cost'),
    'w-ee5000788d43': ('SetToCart', ['SetToCart'], 'selection_items','pid','count','amount_due_cost'),
    'w-08976aa5bd58': ('set_to_cart', ['my_items'], 'current_selection','product_id','number','amount_due_cost'),
    'w-583a30c71cc5': ('itemAdd', ['summaryBag'], 'bag_items','id','amount_held','cart_total'),
    'w-d79724be2b95': ('HoldToBasket', ['BagList'], 'contents','key','units','cart_cart_total'),
    'w-3efe9e38bcbd': ('SelectionStash', ['SelectionStash','ItemsBag'], 'current_selection','id','item_units','amount_due_cost'),
    'w-5b4ef211636c': ('stash_selection', ['stash_selection'], 'selection_lines','item_id_code','amount','cart_subtotal'),
    'w-c93b483198fd': ('setSelection', ['myItemsSummary'], 'current_contents','item_id_code','qty_held','cart_amount_due'),
}


def extract(b):
    edit, views, lines, sku, qty, price = RECEIPTS[b['family']]
    cart, total, first, last = None, None, None, None
    messages, notices, actions = [], [], []
    for step in b['interaction']:
        for c in step['calls']:
            tool, obs = c['tool_name'], c['observation']
            pos = len(actions)
            actions.append(tool)
            if isinstance(obs, dict) and 'observation' in obs:
                notices.append([pos, tool, {k:v for k,v in obs.items() if k != 'observation'}])
                obs = obs['observation']
            if tool == edit:
                if first is None:
                    first = pos
                last, cart, total = pos, None, None
            if tool in views and isinstance(obs,dict) and lines in obs and price in obs:
                basket = Counter()
                for v in obs[lines]:
                    assert isinstance(v[sku], str) and type(v[qty]) is int and v[qty] > 0
                    basket[v[sku]] += v[qty]
                cart, total = sorted(basket.items()), obs[price]
        if step['shopper_message'] is not None:
            args = [v for c in step['calls'] for v in (c['args'] or {}).values() if isinstance(v,str)]
            assert len(args) == 1 and len(step['calls']) == 1
            messages.append([len(actions)-1, args[0], step['shopper_message']])
    if len(actions) != b['tool_call_count'] or b['step_count'] != len(b['interaction']):
        cart, total = None, None
    return dict(task=b['task_id'], world=b['family'], eid=b['episode_result_id'],
                result='passed' if b['passed'] else b['failure_category'], term=b['termination_code'],
                messages=messages, first=first, last=last, cart=cart, total=total,
                notice=notices, tools=sorted(set(actions)), calls=len(actions),
                steps=b['step_count'], issues=b['observable_issues'], query=b['query'],
                keys=sorted(b), interaction_length=len(b['interaction']))


def main(out, extra55):
    seen=set()
    roots=[(55,EXTRA[55])] if extra55 else [*PUBLIC.items(),(52,EXTRA[52])]
    with gzip.open(out,'wt',encoding='utf-8') as fp:
        for n,root in roots:
            agents=json.loads((root/'race-selection.json').read_bytes())['agents']
            for r in agents:
                vid, rid = r['agent_version_id'], r['race_id']
                if (rid,vid) in seen:
                    continue
                seen.add((rid,vid))
                hashes = []
                index=read(root/'race'/rid/vid/'problems.json.gz',hashes)
                assert index['agent_version_id']==vid and int(r['race_number'])==n
                pairs=set()
                for g in index['generated_results']:
                    assert g['identity']['detail_released'] and g['items']['detail_released']
                    assert g['identity']['agent_version_id']==vid
                    for item in g['items']['items']:
                        eid=item['episode_result_id']
                        b=read(root/'feedback'/eid[:2]/(eid+'.json.gz'),hashes)
                        assert b['episode_result_id']==eid and b['task_id']==item['item_id'] and b['phase']=='RACE'
                        assert type(b['passed']) is bool and b['passed']==(item['verdict_status']=='passed')
                        validator=item['validator_hotkey']
                        assert validator == g['identity']['validator_hotkey']
                        assert (b['task_id'],validator) not in pairs
                        pairs.add((b['task_id'],validator))
                        row=extract(b)
                        row.update(n=n, vid=vid, validator=validator, hero=vid==HERO, agent=r['agent_name'])
                        print(json.dumps(row,ensure_ascii=False),file=fp)
                assert len(pairs)==180 and len(set(t for t,v in pairs))==90
                print(n,vid,sha256(''.join(sorted(hashes)).encode()).hexdigest(),flush=True)


if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('primary','peer55')
    main(sys.argv[2],sys.argv[1]=='peer55')
