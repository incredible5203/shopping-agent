"""Cross-check released Hero process misses against all sampled passing orders on that task."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import csv
import gzip
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'interview'))
from public_interview import PAIR, QUESTION

MISS = 'process_requirement_missed'
PRICE = re.compile(r'(\d+) (?:US )?(?:cents?|pennies)\b', re.I)


def load(path):
    return json.loads(path.read_bytes())


def receipt(r, s):
    return bool(r['cart'] and r['cart'] == s['cart'] and r['total'] == s['total'] and r['total'] is not None)


def wide_after_unclear(r):
    dialogs = r['messages']
    if len(dialogs) < 2 or not PAIR.fullmatch(dialogs[-2][1]) or r['labels'][-2] != 'unclear':
        return False
    last = QUESTION.fullmatch(dialogs[-1][1])
    return bool(last and len(re.split(', | or ', last[1])) >= 4)


def measure(orders):
    result = Counter()
    for r in orders:
        result['orders'] += 1
        result['complete_final_receipt'] += bool(r['cart'])
        result[f"constraints_{r['facts']}"] += 1
        result['unclear'] += 'unclear' in r['labels']
        result['pace'] += 'crowded' in r['labels']
        result['zero_with_clarification_or_pacing'] += r['facts']==0 and not set(r['labels']).isdisjoint({'unclear','crowded'})
        prices = [(i,q) for i,q,a in r['messages'] if q.startswith(('The order total','The full price','Before checkout, the full price'))]
        if prices:
            assert len(prices)==1
            i,q=prices[0]
            vals = PRICE.findall(q)
            if not (len(vals)==1 and r['cart'] and r['total'] is not None):
                result['price_unverified'] += 1
            elif int(vals[0]) == r['total']:
                result['price_equal_to_receipt'] += 1
            else:
                result['price_different_from_receipt'] += 1
    return result


def compare(main, other, out):
    out.mkdir(exist_ok=True, parents=True)
    roles = {}
    for path in [HERE.parent/'interview/reply-labels.json', HERE/'additional-labels.json']:
        for k, hashes in load(path).items():
            for h in hashes:
                assert h not in roles
                roles[h]=k
    topics = load(HERE/'topics.json')
    records = [json.loads(line) for p in (main,other) for line in gzip.open(p)]
    assert len(records)==len({r['eid'] for r in records})==12780
    counts=Counter((r['n'],r['vid']) for r in records)
    assert set(counts.values())=={180} and len(counts)==71
    who=[r for r in records if r['hero']]
    assert len(who)==720 and all(r['query'] is None and not r['issues'] for r in who)
    orders=[r for r in who if r['term']=='placed_order']
    misses=[r for r in who if r['result']==MISS]
    assert len(orders)==549 and len(misses)==300 and all(r['term']=='placed_order' for r in misses)
    tasks={(r['n'],r['task']) for r in misses}
    peers=defaultdict(list)
    review={}
    for r in records:
        task=(r['n'],r['task'])
        passing=r['term']=='placed_order' and r['result']=='passed' and task in tasks
        if passing:
            peers[task].append(r)
        if passing or r['hero'] and r['term']=='placed_order':
            review[r['eid']]=r
    used=set()
    for r in review.values():
        digests=[sha256(a.encode()).hexdigest() for _,q,a in r['messages']]
        used.update(digests)
        r['labels']=[roles[h] for h in digests]
        r['facts']=r['labels'].count('specified')
    assert set(load(HERE/'additional-labels.json').keys())=={'unclear','crowded','specified','other'}
    assert len(used)==679 and all(h in used for hs in load(HERE/'additional-labels.json').values() for h in hs)
    groups=defaultdict(Counter)
    widening=Counter()
    filters=defaultdict(Counter)
    task_counts=defaultdict(set)
    references=set()
    rows=[]
    for r in sorted(misses,key=lambda row:(row['n'],row['task'],row['eid'])):
        matches=peers[r['n'],r['task']]
        assert all(s['world']==r['world'] for s in matches)
        references.update(s['eid'] for s in matches)
        by_val=[s for s in matches if r['validator']==s['validator']]
        by_basket=[s for s in matches if receipt(r,s)]
        clean=[s for s in by_basket if not r['notice'] and not s['notice']]
        both=[s for s in by_val if receipt(r,s)]
        own=[s for s in matches if s['hero']]
        for name,subset in [('any',matches),('validator',by_val),('receipt',by_basket),
                            ('receipt_without_notices',clean),('validator_and_receipt',both),('second_Hero_run',own)]:
            if not subset:
                continue
            task_counts[name].add((r['n'], r['task']))
            filters[name]['misses']+=1
            filters[name]['pairings']+=len(subset)
            filters[name]['greater_in_every_pass']+=all(s['facts']>r['facts'] for s in subset)
            filters[name]['equal_in_every_pass']+=all(s['facts']==r['facts'] for s in subset)
        example=min(both or by_basket or by_val or own or matches,key=lambda s:s['eid'],default=None)
        category='no_passing_order_in_sample'
        detail=''
        target=topics.get(r['task'])
        if matches:
            if all(s['facts']>r['facts'] for s in matches):
                category='fewer_constraint_replies'
                assert target
                detail='bundled' if r['eid'] in target['bundled_in'] else 'not_named_for_item'
            else:
                assert all(s['facts']==r['facts'] for s in matches) and not target
                category='equal_count'
        else:
            assert not target
        for group in ('combined',str(r['n'])):
            groups[group][category]+=1
            if detail:
                groups[group][detail]+=1
        wide=wide_after_unclear(r)
        if wide:
            widening[detail or category]+=1
        rows.append(dict(race=r['n'],task=r['task'],hero_episode=r['eid'],constraint_replies=r['facts'],
            labels='|'.join(r['labels']),wide_after_unclear=wide,passing_orders=len(matches),same_validator=len(by_val),
            same_receipt=len(by_basket),same_both=len(both),other_Hero_pass=len(own),
            passing_min=min((s['facts'] for s in matches),default=''),
            passing_max=max((s['facts'] for s in matches),default=''),comparison=category,
            topics='|'.join(target['topic']) if target else '',question_review=detail,
            example_passing_episode=example['eid'] if example else ''))
    for name in filters:
        filters[name]['tasks']=len(task_counts[name])
    assert set(topics)=={r['task'] for r in rows if r['topics']}
    for t,tag in topics.items():
        assert set(tag['bundled_in'])=={r['hero_episode'] for r in rows if r['task']==t and r['question_review']=='bundled'}
    result=dict(race_version_counts=Counter(n for n,vid in counts),rows=len(records),
        Hero=len(who),Hero_ordered=len(orders),Hero_ordered_messages=sum(len(r['messages']) for r in orders),
        distinct_miss_tasks=len(tasks),unique_comparator_passes=len(references),
        reviewed_distinct_replies=len(used),process_misses=measure(misses),
        passed_orders=measure([r for r in orders if r['result']=='passed']),
        other_order_failures=measure([r for r in orders if r['result'] not in (MISS,'passed')]),
        by_race=groups,wide_after_unclear=widening,overlapping_filters=filters)
    assert sum(widening.values()) == 116
    with (out/'misses.csv').open('w',newline='') as fp:
        writer=csv.DictWriter(fp,fieldnames=rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (out/'summary.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    assert __debug__ and len(sys.argv)==4
    compare(*map(Path,sys.argv[1:]))
