from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import *
from collections import defaultdict
import csv
from functools import lru_cache

CORPUS=ROOT/'notes/race52-57-main-Codex'
PRACTICE=ROOT.parent.parent/'harvest/practice-world-2026-12-11/extracted/world/tools.json'
LABELS=['placed_order','declined']
@lru_cache(maxsize=1)
def surface():
    hist=defaultdict(list)
    replies=defaultdict(list)
    inputs={}
    def add(n,b,who):
        k=str(n)+'/'+b['family']
        if who in ('leader','SPAIN'):
            hist[k]
            if b['termination_code'] in LABELS:
                c=b['interaction'][-1]['calls'][-1]
                hist[k].append((b['termination_code'],c['tool_name'],c['args']))
        for step in b['interaction']:
            s=step['shopper_message']
            if isinstance(s,str) and s.strip():
                replies[str(n)+'/'+who].append(s)
    for n in range(52,58):
        path=CORPUS/f'source/race{n}.jsonl.xz'
        inputs[path.name]=sha(path.read_bytes())
        with lzma.open(path,'rt') as f:
            for line in f:add(n,json.loads(line)['body'],'leader')
    with (RACE/'episodes.csv').open() as f:
        ids={r['url'].split('/')[-2]:r['agent'] for r in csv.DictReader(f)}
    path=RACE/'feedback.jsonl.xz'
    inputs[path.name]=sha(path.read_bytes())
    with lzma.open(path,'rt') as f:
        for line in f:
            b=json.loads(line)
            who=ids[b['episode_result_id']]
            add(58,b,who if who in ('fork4','train','SPAIN','jasmine') else 'witness')
    out={}
    for k,data in hist.items():
        by=[[r for r in data if r[0]==label] for label in LABELS]
        assert all(by)
        def single(a):
            s=set(a)
            assert len(s)==1,s
            return s.pop()
        names=[single(r[1] for r in side) for side in by]
        fields=sorted({key for _,_,d in data for key in d})
        modes={}
        if names[0]==names[1]:
            for key in fields:
                v=[{r[2].get(key) for r in side} for side in by]
                if all(len(x)==1 and None not in x for x in v) and v[0]!=v[1]:
                    modes[key]=[x.pop() for x in v]
            assert len(modes)==1
        out[k]=dict(terminal=len(data),names=names,by=list(map(len,by)),fields=fields,modes=modes)
    grammar=r'(?:(?:please|only|exactly) )?[a-z][a-z-]{1,23}(?: please)?|(?:(?:please|only|exactly) [a-z]+ [a-z]+|[a-z]+ [a-z]+ please)|[a-z][a-z-]+ is [a-z][a-z-]+|[a-z]{2,24} or [a-z]{2,24}'
    profile={}
    for k,words in replies.items():
        profile[k]=dict(n=len(words),over80=sum(len(s)>80 for s in words),
            literal=sum(bool(re.fullmatch(grammar,s.casefold().strip().rstrip('.!?'))) for s in words))
    return dict(inputs=inputs,worlds=out,replies=profile)

def project(loom):
    result={}
    for k,w in surface()['worlds'].items():
        names=w['names']
        if not w['modes']:
            for label,desc in [('simple',['Place the order.','Decline the order.']),
                ('extended',['Buy everything currently in the basket. Ends the session.',
                             'End the session without buying anything. No substitution is made.'])]:
                result[k+'/'+label]=fresh.probe(loom,[fresh.tool(n,d) for n,d in zip(names,desc)],names,[{},{}],[{},{}],[True,True])
            continue
        key,(a,b)=next(iter(w['modes'].items()))
        args=[{key:a},{key:b}]
        for tag,text in [('explicit',f'Choose {a} to place the order or {b} to leave without buying.'),
                         ('neutral','Complete the transaction.'),('absent','')]:
            for extra in [False,True] if len(w['fields'])>1 else [False]:
                t=fresh.tool(names[0],text,{key:dict(type='string',enum=[b,a])})
                if extra:
                    for p in set(w['fields'])-{key}:t['function']['parameters']['properties'][p]=dict(type='string')
                for order,hints in [('aligned',args),('swapped',args[::-1]),('empty',[{},{}])]:
                    result[k+'/'+tag+'/'+order+('/extra' if extra else '')]=fresh.probe(loom,[t],names,args,hints,[True,True])
    return result

def practice(loom):
    names=['settle_purchase','give_up_task']
    tools=[{'type':'function','function':{k:row[k] for k in ('name','description','parameters')}}
           for row in json.loads(PRACTICE.read_bytes())['tools'] if row['name'] in names]
    assert len(tools)==2
    return dict(input=sha(PRACTICE.read_bytes()),test=fresh.probe(loom,tools,names,[{},{}],[{},{}],[True,True]))

if __name__=='__main__':
    print(json.dumps(surface(),indent=1))
    for arm in ('v18','DMRCFUH'):
        a=ex.load(variant(arm))
        r=project(a.Loom)
        print(arm,'practice',practice(a.Loom))
        for kind in sorted(set(k.split('/',2)[-1] for k in r)):
            print(kind,Counter(v['passed'] for k,v in r.items() if k.split('/',2)[-1]==kind))
