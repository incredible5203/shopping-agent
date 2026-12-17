"""Audit released race feedback. Run from private/oro, optionally append 55=path/to/raw etc."""
import collections
from hashlib import sha256
import gzip
import io
import json
from pathlib import Path
import pickle
import sys

HERO = '06b1d486-c5b2-70e7-8000-2336ebb6c310'
RUNS = Path('../../local-runs')
PUBLIC = {52: RUNS/'hero-2026-12-17/race52', 53: RUNS/'wesley-2026-12-14/race53/raw',
          54: RUNS/'wesley-2026-12-15/race54/raw', 55: RUNS/'hero-2026-12-17/race55'}
CACHE = {
    53: (RUNS/'wesley-2026-12-13/racecache53/runs53.pkl','c54530cd76480692e8dc3eba3a8da77690451d16fb57fc1b1c69f3aad1e6332a'),
    54: (RUNS/'wesley-2026-12-15/cache54/runs54.pkl','6f31c452b18e9da5057a9f488120c2be9b4968e5f98250581b5d24f8b27b2949')
}


class Records(pickle.Unpickler):
    def find_class(self,module,name):
        raise ValueError('Expected only plain data from the pinned public race reader')


def read(path, digests):
    payload = path.read_bytes()
    digests.append(sha256(payload).hexdigest())
    data = json.loads(gzip.decompress(payload))
    assert data.get('http_status',200) == 200
    return data.get('body',data)


def verdict(r):
    if r['passed']:
        return 'passed'
    if r['term']=='declined' and r['category']=='request_not_met':
        return 'declined_unmet'
    if r['term']=='placed_order' and r['category']=='request_not_met':
        return 'ordered_unmet'
    return r['category'] or 'unclassified'


def total(rows):
    return {'runs':len(rows),'verdicts':collections.Counter(map(verdict,rows)),
            'by_ending':{k:collections.Counter(verdict(r) for r in rows if r['term']==k)
                         for k in sorted({r['term'] for r in rows})},
            'ended':collections.Counter(r['end'] for r in rows)}


def by(rows,field):
    return {k:collections.Counter(verdict(r) for r in rows if r[field]==k) for k in sorted({r[field] for r in rows})}


def raw_runs(root, record, digests):
    key = record['agent_version_id']
    data = read(root/'race'/record['race_id']/key/'problems.json.gz',digests)
    assert data['agent_version_id']==key
    result={}
    for group in data['generated_results']:
        assert group['identity']['agent_version_id']==key
        assert group['identity']['detail_released'] and group['items']['detail_released']
        for item in group['items']['items']:
            eid=item['episode_result_id']
            row=read(root/'feedback'/eid[:2]/(eid+'.json.gz'),digests)
            assert row['episode_result_id']==eid and row['phase']=='RACE' and row['task_id']==item['item_id']
            assert type(row['passed']) is bool and row['passed']==(item['verdict_status']=='passed')
            pair=(row['task_id'],item['validator_hotkey'])
            assert pair not in result
            result[pair] = dict(passed=row['passed'],category=row['failure_category'],term=row['termination_code'],
                                world=row['family'],end=row['end_reason'],steps=row['step_count'],
                                replies=sum(i['shopper_message'] is not None for i in row['interaction']))
    return result


def compare(hero,control):
    common=sorted(hero.keys() & control.keys())
    wins=collections.Counter()
    losses=collections.Counter()
    tied=collections.Counter()
    for k in common:
        a,b=hero[k],control[k]
        if a['passed']!=b['passed']:
            if a['passed']:
                wins[verdict(b)]+=1
            else:
                losses[verdict(a)]+=1
        else:
            tied['both_passed' if a['passed'] else 'both_failed']+=1
    return {'common_task_validator':len(common),'hero_only_by_peer_failure':wins,
            'peer_only_by_hero_failure':losses,'ties':tied}


def race(n,root):
    selector=root/'race-selection.json'
    agents=json.loads(selector.read_bytes())['agents']
    selected=[r for r in agents if r['agent_version_id']==HERO and int(r['race_number'])==n]
    assert len(selected)==1
    ref=selected[0]
    digests=[sha256(selector.read_bytes()).hexdigest()]
    hero=raw_runs(root,ref,digests)
    body_sha=sha256(''.join(sorted(digests[1:])).encode()).hexdigest()
    tasks=collections.defaultdict(list)
    maxima=collections.Counter()
    for (task,validator),row in hero.items():
        tasks[task].append(row)
        maxima[row['world']]=max(maxima[row['world']],row['replies'])
    for row in hero.values():
        row['at_max']='at_max' if row['replies']==maxima[row['world']] else 'below_max'
    assert len(hero)==180 and len(tasks)==90 and all(len(g)==2 for g in tasks.values())
    comparisons={}
    peers=collections.defaultdict(list)
    peer_count=0
    for other in agents:
        if other['race_id']!=ref['race_id'] or other['agent_version_id']==HERO:
            continue
        runs=raw_runs(root,other,digests)
        peer_count+=1
        if other['agent_name'] in ('sasu_v8','XING','me','train'):
            comparisons[other['agent_name']]=dict(version=other['agent_version_id'],**compare(hero,runs))
        for key in hero.keys() & runs.keys():
            peers[key].append(runs[key]['passed'])
    result=dict(race_id=ref['race_id'],source=HERO,hero_bodies_and_index_sha256=body_sha,
                selector_and_all_inputs_sha256=sha256(''.join(sorted(digests)).encode()).hexdigest(),
                **total(list(hero.values())),by_world=by(list(hero.values()),'world'),
                max_observed_replies=maxima,replies_by_result=by(list(hero.values()),'at_max'),
                passes_per_task=collections.Counter(str(sum(r['passed'] for r in g)) for g in tasks.values()),
                discordant_failure=collections.Counter(verdict(r) for g in tasks.values() if sum(r['passed'] for r in g)==1
                                                       for r in g if not r['passed']),
                comparisons=comparisons,other_versions=peer_count,
                same_task_and_validator_with_any_peer=len(peers),
                same_task_and_validator_at_least_one_peer_passed=by_peer(hero,peers,1),
                same_task_and_validator_at_least_two_peers_passed=by_peer(hero,peers,2))
    if n in CACHE:
        path,pin=CACHE[n]
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==pin
        derived=[r for r in Records(io.BytesIO(raw)).load() if r['agent']=='Hero']
        assert len(derived)==len(hero)
        inputs={(t,v[:6]):r for (t,v),r in hero.items()}
        assert len(inputs)==len(hero)
        for row in derived:
            v=inputs.pop((row['task'],row['validator']))
            assert row['race']==n and all(v[k]==row[k] for k in ('passed','category','term','steps'))
            held=row['held_spread'] or set()
            hit=held & (row['heard_spread'] or set())
            v['hearing']='unknown' if not held else 'none' if not hit else 'all' if held==hit else 'some'
            v['size']='4+' if row['items']>=4 else str(row['items'] or 'unknown')
        result.update(proxy_source_sha256=pin,proxy_hearing=by(list(hero.values()),'hearing'),
                      proxy_items=by(list(hero.values()),'size'))
    return result,list(hero.values())


def by_peer(hero,peers,minimum):
    return collections.Counter(verdict(hero[k]) for k,v in peers.items() if sum(v)>=minimum)


def main(args):
    inputs=PUBLIC.copy()
    for arg in args:
        n,raw=arg.split('=',1)
        inputs[int(n)]=Path(raw)
    races,all_rows={},[]
    for number,root in sorted(inputs.items()):
        races[str(number)],rows=race(number,root)
        all_rows.extend(rows)
    tagged=[r for r in all_rows if 'hearing' in r]
    out=dict(races=races,combined=total(all_rows),proxy_races=sorted(CACHE),
             replies_by_result=by(all_rows,'at_max'),
             proxy_hearing=by(tagged,'hearing'),proxy_items=by(tagged,'size'))
    print(json.dumps(out,indent=2,sort_keys=True))


if __name__=='__main__':
    assert __debug__
    main(sys.argv[1:])
