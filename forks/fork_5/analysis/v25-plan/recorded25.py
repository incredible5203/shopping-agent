"""Read existing local model outputs as observations only. Do not execute other miners."""
from pathlib import Path
import sys,gzip,csv,io,hashlib,re,json,collections
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
TASKS=ROOT/'notes/qualifying-replica/data/tasks.json.gz'
RUNS=(68,72,76,78,80,82,84)
FILES=[next((ROOT/'forks/fork_2/eval').glob(f'run{n}-f2v*-subject-replica/calls.jsonl')) for n in RUNS]
def sha(raw):return hashlib.sha256(raw).hexdigest()

def norm(x):return ' '.join(re.findall('[a-z0-9]+',str(x).lower()))
def snippet(text,tag):return text.partition(tag)[2].strip().split('\n\n')[0]
def number(text,unit):
    found=set(re.findall(r'(?<![\d.,])(\d+(?:,\d{3})*)\s+(?:'+unit+r')\b',text,re.I))
    return int(found.pop().replace(',','')) if len(found)==1 else None
def literal(goal):
    return {'steps':number(goal,'steps?|moves?|tool calls?'),'messages':number(goal,'messages?'),
            'budget':number(goal,'US cents?'),'pick':bool(re.search(r'\b(?:cheapest|lowest price|least expensive)\b',goal,re.I))}

def cart(text):
    # Compare only the proposed listing records. A lead need not equal the paid basket.
    block=snippet(text,"RECORDS OF THE CART'S LISTINGS:")
    rows=[]
    for line in block.splitlines():
        try:r=json.loads(line.partition(': ')[2])
        except ValueError:return []
        if not isinstance(r,dict) or not isinstance(r.get('id'),str) or type(r.get('qty'))!=int:return []
        rows.append(r)
    return rows

def visible(text,rows):
    # A deliberately literal checker with no access to the task key or hidden answers.
    need=snippet(text,'REQUIREMENTS IN FORCE:')
    lines=[x for x in need.splitlines() if x.startswith('- item:')]
    if len(lines)!=1 or len(rows)!=1:return None,None,'scope'
    r=rows[0]
    qty=None
    m=re.search(r'\bquantity (\d+)',lines[0])
    if m:qty=int(m[1])
    limit=number(need,'US cents?')
    if not qty or limit is None or type(r.get('price')) not in (int,float):return None,None,'missing number'
    if qty!=r['qty'] or r['price']*qty>limit or r.get('stock_ok') is False:return False,False,'hard conflict'
    terms=lines[0].partition('requirements: ')[2]
    attrs={norm(k):norm(v) for k,v in (r.get('facts') or {}).items()}
    if not terms:return None,True,'missing terms'
    for pair in terms.split('; '):
        key,sep,value=pair.partition(': ')
        if not sep or norm(key) not in attrs:return False,True,'no exact field'
        if attrs[norm(key)]!=norm(value):return False,True,'no exact value'
    return True,True,'literal fit'

def verdict(guess,target):
    if target is None:return 'unknown'
    if guess is None:return 'defer'
    return 'right' if guess==target else 'wrong'

def scan():
    tasks=json.loads(gzip.decompress(TASKS.read_bytes()))
    agent=(HERE.parent.parent/'agent_v24.py')
    if not agent.exists():agent=HERE.parent.parent/'agent.py'
    raw=agent.read_bytes()
    assert sha(raw)=='dab53c82bb0bc1b85046f91be18ff0f5a9e5b06febfa16a4dc1c93d3f1bf823e'
    sys.path.insert(0,str(HERE))
    from core25 import ex
    frozen=ex.load(raw.decode())
    constants={k:getattr(frozen,k) for k in ('BRIEF','SHAPE','CHECK')}
    observed=[]
    counts=collections.Counter()
    for run,path in zip(RUNS,FILES):
        for pos,line in enumerate(path.open(),1):
            d=json.loads(line)
            text=d['request']['messages'][-1].get('content')
            if not isinstance(text,str):continue
            kind=next((k for k,s in [('BRIEF','You prepare a shopping task'),('CHECK','You are the last check before'),('SHAPE','A store tool returned the result')] if text.startswith(s)),None)
            if not kind:continue
            counts[kind]+=1
            task=d['episode'].split(':')[-1]
            data=tasks[task]
            try:reply=json.loads(d['response']['choices'][0]['message']['content'])
            except (TypeError,KeyError,ValueError,IndexError):reply={}
            if not isinstance(reply,dict):reply={}
            def add(field,model,code,guard,target,why='',basket='',support=0):
                observed.append(dict(run=run,row=pos,task=task,kind=kind,field=field,model=d['model'],same_prefix=int(text.startswith(constants[kind])),
                    request=sha(text.encode()),basket=basket,support=support,model_vote=model,code_vote=code,guard_vote=guard,label=target,
                    model_result=verdict(model,target),code_result=verdict(code,target),guard_result=verdict(guard,target),reason=why))
            if kind=='BRIEF':
                goal=snippet(text,'\nREQUEST:\n')
                if not goal or goal!=data['goal_text'].strip():counts['goal mismatch']+=1;continue
                code=literal(goal)
                for key in ('budget','steps','messages','pick'):
                    vote=reply.get(key)
                    if key=='pick':vote=vote=='cheapest' if vote in ('any','cheapest','least','most') else None
                    elif type(vote) not in (int,float):vote=None
                    target={'budget':data['labels']['rules'].get('budget'),'steps':data['step_limit'],
                            'messages':data['message_limit'],'pick':data['labels']['rules'].get('cheapest')}[key]
                    add(key,vote,code[key],vote if code[key] is None or key=='pick' else code[key],target)
            elif kind=='CHECK':
                rows=cart(text)
                key=json.dumps(sorted((r['id'],r['qty']) for r in rows),separators=(',',':'))
                m=reply.get('ok')
                if not isinstance(m,bool):m=None
                strict,hard,why=visible(text,rows)
                guard=False if hard is False else m if strict is not None and m==strict else None
                label=data['labels']['orders'].get(key,{})
                # Only one empirical category on this precise task, SKU and count.
                target=label['category']=='correct' if len(label.get('counts',{}))==1 else None
                add('order',m,strict,guard,target,why,key,label.get('n',0))
            else:
                # The reference replica has one fixed six-key search contract.
                try:obs=json.loads(text.split('RESULT (first rows only):\n')[-1])
                except ValueError:counts['shape parse']+=1;continue
                if not isinstance(obs,dict):continue
                if not (isinstance(obs.get('listings_set'),list) and obs['listings_set'] and 'count_count' in obs and 'further' in obs
                        and '"token_token"' in text and {'price','stock_ok'}<=set(obs['listings_set'][0])):
                    counts['other schema']+=1;continue
                ref={'rows':'listings_set','count':'count_count','next':'further','next_arg':'token_token','price':'price','stock':'stock_ok'}
                for k,v in ref.items():
                    model=reply.get(k)
                    add(k,model if type(model)==str else None,None,None,v,'fixed schema only')
    return observed,dict(counts)

def study():
    out,counts=scan()
    buf=io.StringIO()
    table=csv.DictWriter(buf,fieldnames=list(out[0]),lineterminator='\n')
    table.writeheader()
    table.writerows(out)
    def score(rows):
        return dict(n=len(rows),tasks=len({v['task'] for v in rows}),inputs=len({v['request'] for v in rows}),
            **{name:dict(collections.Counter(v[name+'_result'] for v in rows)) for name in ('model','code','guard')},
            joint=dict(collections.Counter(v['model_result']+'/'+v['code_result'] for v in rows)),
            models=dict(collections.Counter(v['model'] for v in rows)),prefix=sum(v['same_prefix'] for v in rows))
    groups={}
    for key in sorted({v['field'] for v in out}):
        rows=[v for v in out if v['field']==key]
        groups[key]={'all':score(rows),'later':score([v for v in rows if v['run'] in RUNS[-2:]])}
        if key=='order':
            first={}
            for v in rows:
                if v['label'] is not None:first.setdefault((v['task'],v['basket']),v)
            joint=collections.defaultdict(list)
            for v in rows:
                if v['label'] is not None:joint[(v['task'],v['basket'])].append(v['model_vote'])
            groups[key].update(distinct=score(list(first.values())),different_votes=sum(len(set(s))>1 for s in joint.values()),
                sensitivity={str(n):score([v for v in first.values() if v['support']>=n]) for n in (1,2,5,10)},
                by_reason={s:score([v for v in rows if v['reason']==s]) for s in sorted({v['reason'] for v in rows})},
                repeated=score([v for v in first.values() if v['support']>=2]),
                accepted_wrong=sum(v['label'] is False and v['model_vote'] is True for v in rows),
                refused_right=sum(v['label'] is True and v['model_vote'] is False for v in rows))
    return dict(sources={str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in (TASKS,*FILES)},
                counts=counts,fields=groups),buf.getvalue()

if __name__=='__main__':
    data,rows=study()
    print(data['counts'])
    for k,v in data['fields'].items():print(k,v['all']['joint'],v['all']['prefix'])
    if '--record' in sys.argv:
        assert (HERE.parent.parent/'agent_v24.py').exists()
        (HERE/'recorded.json').write_text(json.dumps(data,indent=1,sort_keys=True)+'\n')
        (HERE/'recorded.csv').write_text(rows)
    elif '--pilot' not in sys.argv:
        assert json.loads((HERE/'recorded.json').read_bytes())==data
        assert (HERE/'recorded.csv').read_text()==rows
