"""Public race 55 status and resumable released feedback. No network unless --status or --fetch."""
import argparse, datetime, gzip, json, os, sys, time, urllib.error, urllib.request, uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = 'https://api.oroagents.com/v1/public/'
RID = '743d92b6-7b21-471a-83db-e42f9459ab1e'
IDS = {'me':'06b21289-8008-77b2-8000-49da91954453', 'XING':'06b1adc2-b034-7c57-8000-8e1f4caa8b0e',
       'train':'06b1ffcf-5e69-7ed8-8000-3a258824ea4f', 'sasu_v8':'06b18422-cab0-7988-8000-c61201e76116'}
RAW = HERE/'raw'
LAST = 0

def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    b = json.dumps(data, ensure_ascii=False, indent=1).encode()
    if path.suffix=='.gz':
        b=gzip.compress(b)
    tmp=path.with_name(path.name+'.part')
    tmp.write_bytes(b)
    tmp.replace(path)

def wait(reason):
    print('Pending:',reason,flush=True)
    sys.exit(75)

def get(route):
    global LAST
    for attempt in range(4):
        time.sleep(max(0, .9 + LAST - time.monotonic()))
        LAST = time.monotonic()
        try:
            req=urllib.request.Request(BASE+route,headers={'Accept-Encoding':'gzip','User-Agent':'research-client/1'})
            with urllib.request.urlopen(req,timeout=60) as f:
                data=f.read()
                if f.headers.get('Content-Encoding')=='gzip':
                    data=gzip.decompress(data)
                return json.loads(data)
        except urllib.error.HTTPError as ex:
            if ex.code not in (429, 500,502,503,504): raise
            time.sleep(20)
        except (urllib.error.URLError, TimeoutError, EOFError, json.JSONDecodeError):
            time.sleep(5)
    wait('public GET retry limit for '+route)

def cached(path, route, validate):
    if path.exists():
        body=json.loads(gzip.decompress(path.read_bytes()))['body']
        if validate(body):return body
    body=get(route)
    if not validate(body):wait('unreleased or incomplete '+route)
    atomic(path,{'request':'GET '+BASE+route,'http_status':200,'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'body':body})
    return body

def episodes(doc,vid):
    for group in doc.get('generated_results') or []:
        ident=group['identity']
        if ident.get('agent_version_id')!=vid or not ident.get('detail_released'):
            continue
        for it in (group.get('items') or {}).get('items') or []:
            if it.get('episode_result_id'):
                yield it

def status():
    race=get('races/'+RID)
    details=race['race']
    assert (details['race_id'],details['suite_id'],details['race_number'])==(RID,160,55)
    atomic(HERE/'race55.json',race)
    print('race 55',details['status'],details.get('race_completed_at'),details.get('scored_count'),'of',details.get('qualifier_count'),flush=True)
    if details['status']!='RACE_COMPLETE':wait('race still running')
    listed={q['agent_version_id']:q for q in race['qualifiers']}
    curr=get('races/current')
    atomic(HERE/'current.json',curr)
    carry={q['agent_version_id'] for q in curr['qualifiers']} if curr['race']['race_number']==56 and curr['race']['suite_id']==160 else None
    data={}
    for name,vid in IDS.items():
        doc=get('agent-versions/'+vid+'/status')
        assert doc['agent_version_id']==vid
        row=next((x for x in doc.get('window') or [] if x['race_id']==RID and not x.get('is_seed')),None)
        print(name,vid,'in 55 list',vid in listed,'in 56 list',vid in carry if carry is not None else 'unknown',
              'eliminated race',doc.get('eliminated_in_race_number'),'raw',row and row.get('raw_score'),
              'anchor',row and row.get('anchor'),'delta',row and row.get('delta'),'weighted',doc.get('race_score'),flush=True)
        if row and row.get('raw_score') is not None:
            data[vid]=doc
        elif vid in listed and not listed[vid].get('is_discarded'):
            wait('no score yet for '+name)
    if IDS['me'] not in data:wait('no race record for me v2')
    atomic(HERE/'status55.json',data)
    return data

def fetch(data):
    sel={'agents':[dict(race_id=RID,race_number=55,agent_version_id=vid,agent_name=name) for name,vid in IDS.items() if vid in data]}
    if RAW.exists() and (RAW/'race-selection.json').exists():
        assert json.loads((RAW/'race-selection.json').read_text())==sel, 'changed roster, inspect before continuing'
    atomic(RAW/'race-selection.json',sel)
    for a in sel['agents']:
        vid=a['agent_version_id']
        doc=cached(RAW/'race'/RID/vid/'problems.json.gz',f'agent-versions/{vid}/problems?race_id={RID}',
                   lambda d:d.get('agent_version_id')==vid and len({i['episode_result_id'] for i in episodes(d,vid)})==180)
        for n,it in enumerate(episodes(doc,vid),1):
            eid=it['episode_result_id']
            assert str(uuid.UUID(eid))==eid
            cached(RAW/'feedback'/eid[:2]/(eid+'.json.gz'),f'episode-results/{eid}/feedback',
                   lambda b:b.get('episode_result_id')==eid and b.get('task_id')==it['item_id'] and 'interaction' in b)
            if n%30==0:print(a['agent_name'],n,'of 180',flush=True)

if __name__=='__main__':
    os.umask(0o077)
    ap=argparse.ArgumentParser(description=__doc__)
    modes=ap.add_mutually_exclusive_group(required=True)
    modes.add_argument('--status',action='store_true',help='only public race results and carry')
    modes.add_argument('--fetch',action='store_true',help='public status plus four registered agents, released bodies only')
    args=ap.parse_args()
    data=status()
    if args.fetch:fetch(data)
