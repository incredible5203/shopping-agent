"""Measure released observations only. No miner, store or grader is loaded."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import hashlib
import json
import lzma
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OLD = ROOT/'notes/race52-57-main-Codex/source'
NEW = ROOT/'winners/research/race58-2026-12-19'
PUBLIC = ROOT/'winners/research/public-request-taxonomy.json'
SEARCH = re.compile('query|seek|lookup|hunt|locate|search', re.I)
PRODUCT = re.compile('p-[0-9a-f]{12}')
CATEGORY = 'category shelf product_group product_class product_aisle group area product_section aisle item_department'.split()
# These are observed response shapes for offline counting. The miner receives none of these tables.
CART = dict(line='count qty_held line_count item_count units_total qty_total'.split(),
            full='your_trolley contents_lines selection selection_items current_selection bag_items contents selection_lines current_contents current_bag'.split())
QUANTITY = CART['line'] + 'item_pieces amount_total number amount_held units item_units pieces_total count_held'.split()
WRITES = set('HoldToBasket hold_item stash_to_basket hold_to_cart set SetToCart set_to_cart itemAdd SelectionStash '
             'stash_selection setSelection item_set HoldItem AddToBasket ItemHold StashItem setToBasket addItem holdItem'.split())
READS = set('SummaryMyItems summary_my_items bag_items bagItems my_items summaryBag BagList ItemsBag '
            'myItemsSummary bag MyItemsSummary bagList'.split())


def releases():
    with (NEW/'episodes.csv').open() as f:
        ids = {r['url'].split('/')[-2] for r in csv.DictReader(f) if r['agent']=='SPAIN'}
    assert len(ids)==180
    seen = set()
    for race in range(52,59):
        path = NEW/'feedback.jsonl.xz' if race==58 else OLD/f'race{race}.jsonl.xz'
        with lzma.open(path,'rt') as f:
            for line in f:
                obj = json.loads(line)
                b = obj if race==58 else obj['body']
                if race==58 and b['episode_result_id'] not in ids:
                    continue
                assert b['episode_result_id'] not in seen and b['query'] is None
                seen.add(b['episode_result_id'])
                assert b['phase']=='RACE' and b['step_count']==len(b['interaction'])
                yield race,b


def products(node):
    if isinstance(node,list):
        for part in node:
            yield from products(part)
    elif isinstance(node,dict):
        if any(k in node for k in CATEGORY):
            yield node
        else:
            for part in node.values():
                if isinstance(part,(dict,list)):
                    yield from products(part)
    elif isinstance(node,str) and ' | ' in node and 'p-' in node:
        yield dict(pair.split(': ',1) for pair in node.split(' | ') if ': ' in pair)


def cart_reply(obs):
    candidates = [obs]+[v for v in obs.values() if isinstance(v,dict)]
    for node in candidates:
        for field in CART['full']:
            if field in node and isinstance(node[field],list):
                cart = {}
                for line in node[field]:
                    pid, = [v for v in line.values() if isinstance(v,str) and PRODUCT.fullmatch(v)]
                    # The 54/0897 cart has both number (units) and amount (price).
                    qty = next((line[k] for k in QUANTITY if k in line),line.get('amount'))
                    assert type(qty) is int and qty>=0 and pid not in cart
                    if qty:cart[pid] = qty
                return 'snapshot',cart
    for node in candidates:
        if any(k in node for k in CART['line']):return 'line',None
    return 'ack',None


def observe(b):
    labels = defaultdict(set)
    kinds,formats,searches = set(),set(),set()
    views = writes = notes = replies = 0
    batch = set()
    basket = None
    pages = Counter()
    for step in b['interaction']:
        replies += int(bool(step['shopper_message']))
        for c in step['calls']:
            tool,obs = c['tool_name'],c['observation']
            if SEARCH.search(tool):
                searches.add(tool)
                visible = set()
                for record in products(obs):
                    pid = next((v for v in record.values() if isinstance(v,str) and PRODUCT.fullmatch(v)),None)
                    group = next((record[k] for k in CATEGORY if k in record),None)
                    if pid and isinstance(group,str) and group.strip():
                        labels[pid].add(group)
                        visible.add(group)
                pages['several' if len(visible)>1 else 'one' if visible else 'no_label'] += 1
                # Record only the direct format of pages containing listings.
                if isinstance(obs,dict):
                    for page in obs.values():
                        if isinstance(page,list) and page and 'p-' in str(page[0]):
                            formats.add('text' if isinstance(page[0],str) else 'record')
            if tool not in WRITES|READS or not isinstance(obs,dict):
                continue
            kind,basket = cart_reply(obs)
            # A bare edit, acknowledged write or opaque result invalidates any previous snapshot.
            if tool in WRITES:
                kinds.add(kind)
                batch.add('array' if any(isinstance(v,list) for v in c['args'].values()) else 'scalar')
                writes += 1
            else:
                views += 1
            if (any(isinstance(v,list) and v and isinstance(v[0],str) for v in obs.values())
                    and any(isinstance(v,dict) for v in obs.values())):
                notes += 1
    outcome = b['failure_category'] or 'passed'
    assert b['passed']==(outcome=='passed')
    end = b['termination_code']
    final = b['interaction'][-1]['calls'][-1]['tool_name'] if end in ('placed_order','declined') else None
    size = category = units = None
    if end=='placed_order':
        if basket:
            size = 'one_id' if len(basket)==1 else 'several_ids'
            units = 'repeated_units' if max(basket.values())>1 else 'one_each'
            groups = {g for pid in basket for g in labels[pid]}
            if any(len(labels[pid])!=1 for pid in basket):category='unknown'
            else:category = 'one_label' if len(groups)==1 else 'several_labels'
        else:
            size = category = units = 'unknown'
    return dict(task=b['task_id'],episode=b['episode_result_id'],passed=b['passed'],end=end,verdict=outcome,final=final,
                labels=set().union(*labels.values()),formats=formats,searches=searches,kinds=kinds,batch=batch,
                ids=size,units=units,categories=category,writes=writes,views=views,notes=notes,
                replies=replies,steps=b['step_count'],pages=pages,
                signature=tuple(sorted(basket.items())) if end=='placed_order' and basket else None,
                quantity_shape='/'.join([size,units]) if size else None,
                label_shape='/'.join([size,category]) if size else None)


def totals(rows):
    by_task = defaultdict(list)
    for r in rows:by_task[r['task']].append(r)
    assert all(len(group)==2 for group in by_task.values())
    orders = [r for r in rows if r['end']=='placed_order']
    def tally(items):
        return dict(n=len(items),outcomes=Counter(r['verdict'] for r in items))
    def split(k):
        return {value:tally([r for r in orders if r[k]==value]) for value in sorted({r[k] for r in orders})}
    paired = [pair for pair in by_task.values() if all(r['signature'] for r in pair)]
    same = [pair for pair in paired if pair[0]['signature']==pair[1]['signature']]
    mixed = [pair for pair in same if pair[0]['passed']!=pair[1]['passed']]
    return dict(tasks=len(by_task),attempts=len(rows),passing_attempts=sum(r['passed'] for r in rows),
                searches_by_visible_labels=sum((r['pages'] for r in rows),Counter()),
                one_and_several_pages=sum(bool(r['pages']['one'] and r['pages']['several']) for r in rows),
                paired_observed_orders=len(paired),paired_same_ids_and_units=len(same),
                same_cart_split_result=Counter(r['verdict'] for pair in mixed for r in pair if not r['passed']),
                pass_count_per_task=Counter(str(sum(r['passed'] for r in v)) for v in by_task.values()),
                terminals={end:tally([r for r in rows if r['end']==end]) for end in sorted({r['end'] for r in rows})},
                orders_by_ids=split('ids'),orders_by_category=split('categories'),orders_by_units=split('units'),
                ids_and_units=split('quantity_shape'),ids_and_labels=split('label_shape'),
                variable_steps=[min(r['steps'] for r in rows),max(r['steps'] for r in rows)],
                with_cart_envelope=sum(bool(r['notes']) for r in rows),
                with_basket_read=sum(bool(r['views']) for r in rows),with_two_edits=sum(r['writes']>=2 for r in rows),
                with_three_replies=sum(r['replies']>=3 for r in rows))


def profile(rows):
    def collect(k):return sorted(set().union(*(r[k] for r in rows)))
    labels = collect('labels')
    endings = {end:sorted({r['final'] for r in rows if r['end']==end}) for end in ('placed_order','declined')}
    assert all(len(v)==1 for v in endings.values())
    return dict(**totals(rows),search=collect('searches'),formats=collect('formats'),write_input=collect('batch'),
                write_result=collect('kinds'),category_count=len(labels),search_categories=labels,
                terminal_tools=endings,shared=bool(endings['placed_order']==endings['declined']))


def measure():
    groups = defaultdict(list)
    for n,b in releases():
        groups[str(n)+'/'+b['family']].append(observe(b))
    assert len(groups)==21 and all(len(v)==60 for v in groups.values())
    worlds = {key:profile(v) for key,v in groups.items()}
    all_rows = sum(groups.values(),[])
    races = {str(n):totals([r for k,rows in groups.items() if k.startswith(str(n)+'/') for r in rows])
             for n in range(52,59)}
    source = [OLD/f'race{i}.jsonl.xz' for i in range(52,58)]+[NEW/'feedback.jsonl.xz',NEW/'episodes.csv',PUBLIC]
    digest = {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in source}
    prompts = json.loads(PUBLIC.read_bytes())['tasks']
    assert len(prompts)==30 and all(r['scope']=='public_qualifying_request_only_not_race' for r in prompts)
    assert all(r['task_id'] not in {x['task'] for x in all_rows} for r in prompts)
    qualifying = Counter(r['visible_attribute_shape'] for r in prompts)
    def higher(world,a,b,field):
        left,right = [world['orders_by_ids'][k] for k in (a,b)]
        return left['outcomes'][field]*right['n']>right['outcomes'][field]*left['n']
    rates = Counter()
    for world in worlds.values():
        assert {'one_id','several_ids'}<=world['orders_by_ids'].keys()
        if higher(world,'one_id','several_ids','passed'):rates['higher_pass_one_id'] += 1
        if higher(world,'several_ids','one_id','process_requirement_missed'):rates['higher_procedure_miss_several_ids'] += 1
    assert len(all_rows)==1260 and len({r['task'] for r in all_rows})==630
    paired_evidence = []
    for key,rows in groups.items():
        by_task = defaultdict(list)
        for row in rows:
            by_task[row['task']].append(row)
        for task,(x,y) in by_task.items():
            if x['signature'] and x['signature']==y['signature'] and x['passed']!=y['passed']:
                paired_evidence.append(dict(world=key,task=task,ids_and_units=[list(p) for p in x['signature']],
                     attempts=[{k:r[k] for k in ('episode','verdict','steps','views','writes','replies','notes')} for r in (x,y)]))
    assert len(paired_evidence)==sum(totals(all_rows)['same_cart_split_result'].values())
    return dict(inputs=digest,same_cart_split_examples=paired_evidence,
                within_world_order_contrasts=dict(rates),qualifying_annotations=dict(visible_attributes=qualifying),
                main=totals(all_rows),worlds=worlds,races=races,
                distinct_search_categories=len(set().union(*(r['labels'] for r in all_rows))),
                world_features={k:Counter('/'.join(w[k]) for w in worlds.values())
                                for k in ('formats','write_input','write_result')},
                shared_endpoints=sum(w['shared'] for w in worlds.values()))


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--record'])
    data = measure()
    expected = HERE/'worlds20.json'
    if sys.argv[1:]:expected.write_text(json.dumps(data,sort_keys=True,indent=1,ensure_ascii=False)+'\n')
    assert json.loads(expected.read_bytes())==data
    print('Verified',len(data['worlds']),'worlds,',data['main']['tasks'],'tasks,',data['main']['attempts'],'attempts')
