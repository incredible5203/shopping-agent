# v70 catalog ownership and freshness study

Run the Bash block in the private ORO tree with the v68 archive, the v69 physical files and the tracked Race 60 transcript. The probe verifies the archive hashes, executes only this line's own agent code with an offline provider stub, and writes JSON to stdout. All trial changes are in memory. Stderr contains progress. It does not call a shop, judge, model or payment tool.

## What was measured

A case passes if each requested item's ledger recognizes a range exactly when its catalog group uses that range, and the extra `he_band` trace classifies exactly the group's matching and nonmatching IDs. This is an explicit test policy. The ground truth covers catalog evidence, with no inference about checkout or race reward. The complete generic evidence text continues to list fields across groups. It is included in output digests and has no independent owner filter here. Each observation is read twice to test cache stability. Whole-case and per-owner results overlap.

* Six unmodified detail records from the public transcript supply two three-record catalogs. One combines apparel with plates, the other camera voltage with pasta sauce. The prompts and catalog combinations are experimental. Sixteen contexts cross these schemas, reversed requests and detail insertion, and declared versus inferred categories. They are repeated views of six records.
* The remaining 528 contexts cross two field schemas, ID and owner permutations, warm and cold state, and catalog edits. A literal range is distinct from a point inside it. The tests include an alternative spelling, overlapping names, shared shelves, unknown groups, moved IDs, reference text and partial facts. The reference value is supplied. The test never follows an external pointer. In the partial case a one-key fact block ceases to qualify under the existing parser. The test does not determine the store's merge semantics.
* `stock` and `basket` verify price and buyability after a same-ID stock withdrawal via `absorb` or `basket_effect`. Existing range text still exists as catalog evidence. Despite the stock and price checks passing, most variants retain wrong owner attribution in eight of sixteen contexts per path.
* The eight holdout contexts have five known departments out of six. A sixth record alone carries the exact range. Two possible ownership assignments share identical visible fields and output. The store schema and input order vary. These paired unknowns cannot be disambiguated from the supplied data.

## Results

| Arm | Bytes | Correct / 544 | Gained / lost | Owner gains / losses across 928 | Band parses on 12 ledger reads |
|---|---:|---:|---:|---:|---:|
| v68, v69 working and distribution | 899991 / 899744 | 256 | 0 / 0 | 0 / 0 | 96 |
| F | 899784 | 320 | 76 / 12 | 136 / 40 | 96 |
| O | 899933 | 348 | 104 / 12 | 168 / 28 | 48 |
| OF | 899973 | 416 | 172 / 12 | 280 / 48 | 48 |
| HF | 899997 | 448 | 216 / 24 | 356 / 60 | 48 |
| S | 899829 | 416 | 172 / 12 | 280 / 48 | 576 |
| P | 899946 | 388 | 144 / 12 | 224 / 24 | 576 |
| U | 899931 | 340 | 84 / 0 | 144 / 4 | 48 |
| UF | 899971 | 416 | 164 / 4 | 276 / 28 | 48 |
| UP | 899944 | 392 | 140 / 4 | 220 / 4 | 576 |
| UPV | 899978 | 380 | 124 / 0 | 200 / 0 | 576 |

F resets the memo on repeated IDs. O passes an item number from `item_entries` through `ref_note` and from `he_band_evidence`, adds it to the memo key, and scopes both label discovery and per-ID evidence to `named_ids` when populated. H requires matches even when no owner resolves. S uses an exact shelf set and recomputes without a memo. U uses the more inclusive `item_ids`. P recomputes on a nonempty scope. V restricts that recomputation to agreement between both ID selectors. Uncertain old entries can still be stale. Method counts are deterministic operations on an additional 96-record catalog. They measure work, with no claim about elapsed time or network cost.

**Hold all behavior changes.** OF gains all 16 raw contexts yet loses 12 single-owner alias cases. HF also loses 12 missing-category successes. U masks four per-owner losses inside already failed whole cases. UPV restores 32/32 two-department equal-label controls, 32/32 reference controls and 32/32 clear single-owner cases. It still gets 12/32 in each unknown-owner group and 16/32 after a department move. The holdout changes four wrong decisions to right and four right to wrong for OF, U, UF, UP and UPV, leaving every tested arm at 4/8. UPV also increases category lookups from 14 to 48 and range parses from 96 to 576 on the repeated ledger probe. Require per-record membership coverage before excluding an ID. Keep unknown membership unresolved, retain references and scalar evidence, and separate a bounded update of an existing record from a change of owner. Before activation require no displaced valid results, controlled scan cost and a downstream action test.

## Replay

~~~bash
python3 -IB - <<'PY'
from pathlib import Path
import collections,hashlib,itertools,json,lzma,sys,types
assert __debug__
root=Path('forks/fork_4')
pin='0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2'
prior='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(path,digest):
    b=path.read_bytes()
    assert sha(b)==digest,path
    return b.decode()
base=checked(root/'agent.py',pin)
if (root/'agent_v69.py').exists():assert checked(root/'agent_v69.py',pin)==base
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def variant(tag):
    if tag=='v68':return checked(root/'agent_v68.py',prior)
    if tag=='dist':return checked(root/'dist/agent.py',pin)
    if tag=='source':return base
    s=base
    if 'F' in tag:s=once(s,'          old=self.rows[ident]\n','          old=self.rows[ident]\n          if old:self.he_band_memo=None\n')
    start=s.index('class HeBand:')
    head,body=s[:start],s[start:]
    if set(tag)&set('OHXSPU'):
        head=once(head,'self.ref_note(m)','self.ref_note(m,number)')
        head=once(head,'def ref_note(self,need:str)','def ref_note(self,need:str,number=0)')
        body=once(body,'def ref_note(self,need):','def ref_note(self,need,number=0):')
        body=once(body,'def he_band_label(self,need):','def he_band_label(self,need,number=0):')
        assert body.count('self.he_band_label(need)')==2
        body=body.replace('self.he_band_label(need)','self.he_band_label(need,number)')
        body=once(body,'stamp=need,len(', 'stamp=need,number,len(')
        pool='self.named_ids(number)'
        if 'X'in tag or 'S'in tag:
            pool='self.he_group(number)'
            body=once(body,'class HeBand:\n',"""class HeBand:
  def he_group(self,n):
    k=self.category_key()
    shelf=_line(self,n).shelf
    return {i for i,r in self.rows.items() if shelf and r.get(k)==shelf}
""")
        body=once(body,'    want=_stem(prop)\n    canon=',f'    pool={pool} if number else None\n    want=_stem(prop)\n    canon=')
        test='pool is not None' if 'H' in tag else 'pool'
        body=once(body,'      for record in list(source.values()):\n        block=_fact_block(record) if isinstance(record,dict) else None',f'      for i,record in source.items():\n        if {test} and i not in pool:continue\n        block=_fact_block(record)')
        body=once(body,'      states,misses=[],[]\n      for ident in ids[:12]:',f'      states,misses=[],[]\n      pool={pool}\n      for ident in ids[:12]:\n        if {test} and ident not in pool:continue')
    if 'S' in tag:
        body=once(body,body[body.index("    memo=getattr(self,'he_band_memo'"):body.index('    pool=')],'')
        body=once(body,'    memo[stamp]=found\n','')
    if 'P' in tag:
        pool='    pool=self.named_ids(number) if number else None\n'
        body=once(body,pool,'')
        body=once(body,'    if stamp in memo:', pool+'    if stamp in memo and not pool:')
    if 'U' in tag:
        assert body.count('pool=self.named_ids(number)')==2
        body=body.replace('pool=self.named_ids(number)','pool=self.item_ids(number)')
    if 'V' in tag:
        body=once(body,'if stamp in memo and not pool:', 'if stamp in memo and (not pool or pool!=self.named_ids(number)):')
    return head+body
archive=Path('winners/research/race60-Codex_train/feedback-Codex_train.jsonl.xz')
assert sha(archive.read_bytes())=='d6a57e00275b075d41090d571ed272dbce3f92869054156535fa8f733cf8c4e3'
ids='p-0066bd178992 p-fd6ebb32064c p-46b2796233a4 p-011309fa468d p-00e3b232a42c p-f12983ae1289'.split()
details={}
with lzma.open(archive) as stream:
    for line in stream:
        episode=json.loads(line)
        for step in episode['interaction']:
            for call in step['calls']:
                o=call['observation']
                if not isinstance(o,dict):continue
                for z in [o,o.get('nozupu'),o.get('fefobu')]:
                    if not isinstance(z,dict):continue
                    for r in z.get('found_items_list',z.get('search_matches',[z])):
                        if not isinstance(r,dict):continue
                        key=r.get('id',r.get('pid_ref'))
                        if key in ids and (r.get('facts') or r.get('features_table')):details.setdefault(key,r)
        if len(details)==len(ids):break
assert set(ids)==set(details)
proxy=types.ModuleType('src.agent.proxy_client')
class Offline:
    def __init__(self,**kw):pass
    def __getattr__(self,key):raise AssertionError(key)
proxy.ProxyClient=Offline
sys.modules[proxy.__name__]=proxy
def agent(m,schema,items,enum):
    h=m.Heron(dict(environment=dict(binding={},policy_view=dict(query='Pick the requested products',max_steps=24,tools=[]))))
    h.items=[m.Item(name,shelf,1,[need]) for name,shelf,need in items]
    h.brief={}
    h.id_key,h.stock_key,h.price_key=schema[0],'in_stock','price'
    if enum:h.schemas={'list':{'properties':{schema[1]:{'enum':enum}}}}
    h.trace.clock=lambda:0
    return h
def read(h):
    before=len(h.trace)
    scoped=[h.ledger(sources=True,only={n}) for n,_ in h.numbered]
    ledger=h.ledger()
    lines=h.evidence_lines(list(h.full),h.needs_now())
    marks=h.trace[before:]
    assert not h.calls and all(t['kind']=='he_band' for t in marks),marks
    return dict(ledger=ledger,scoped=scoped,lines=lines,marks=marks)
def assess(h,pairs):
    a=read(h)
    assert a==read(h)
    got=[]
    for n,item in h.numbered:
        traces=[r for r in a['marks'] if r['item']==n]
        assert len(traces)<=1
        t=traces[0] if traces else {}
        got.append(('the store writes' in a['scoped'][n-1],sorted(t.get('states',[])),sorted(v.split()[0] for v in t.get('misses',[]))))
    expected=[(bool(yes),sorted(yes),sorted(no) if yes else []) for yes,no in pairs]
    return dict(ok=got==expected,label_ok=[t[0] for t in got]==[t[0] for t in expected],got=got,expected=expected,
                digest=sha(json.dumps(a,sort_keys=True).encode()),chars=len(a['ledger'])+sum(map(len,a['lines'])))
stores=[('id','aisle','facts'),('pid_ref','aisle_path','features_table')]
def raw(m,records,store,order,enum,reverse):
    key,dep,field=stores[store]
    a,b,c=records
    label='size: 34-40' if store==0 else 'input voltage: 1 to 5 v'
    names=[a[dep],c[dep]]
    inp=[(x,x,label) for x in names]
    if order:inp.reverse()
    h=agent(m,stores[store],inp,names if enum else [])
    h.absorb(list(reversed(records)) if reverse else records)
    assert len(h.full)==3
    pairs=[([a[key]],[b[key]]),([],[])]
    return assess(h,pairs[::-1] if order else pairs)
def scene(m,store,kind,old,new,swap,warm):
    key,dep,field=stores[store]
    own,other=('Racks','Clocks') if not store else ('Covers','Trays')
    source=own
    if kind in ('foreign','single-foreign','unknown-other','moving','reference','clash','both'):source=other
    if kind in ('alias','alias-single'):source='Wall '+own
    if kind=='unknown-own':source=own
    if kind=='clash':source=other+' and '+own
    need='size: 2 to 6 inches'
    items=[(own,own,need),(other,other,need)]
    if kind in ('single-foreign','single','clash','alias-single','empty-single'):items=items[:1]
    if kind=='shared':items[1]=('Narrow '+own,own,need)
    if kind=='reference':items[1]=(other,other,'size: same as the listing on page 2')
    if swap: items.reverse()
    enum=[] if kind in ('empty-single','free') else list(dict.fromkeys([own,other,source]))
    h=agent(m,stores[store],items,enum)
    if kind=='reference':
        n=1 if swap else 2
        pointer=items[n-1][2]
        h.refs=[(n,pointer)]
        h.ref_values[pointer]='4 inches'
    i,j=('L-452','L-191') if swap else ('R-083','R-998')
    def record(sku,group,value):
        row={key:sku,dep:group,'title':'Assortment '+sku,'price':11,'in_stock':True,field:{'size':value,'tone':'navy'}}
        if kind.startswith('unknown-') or kind=='empty-single':row.pop(dep)
        if kind=='free':row['brand']='Same Brand'
        return row
    a,b=record(i,own,'2–6 inch' if kind=='both' else '4 inches'),record(j,source,old)
    h.absorb([b,a] if swap else [a,b])
    if warm:read(h)
    final=record(j,own if kind=='moving' else source,new)
    if kind=='stock':final={key:j,'in_stock':False,'price':12}
    if kind=='partial':final={key:j,'title':'Revised '+j,field:{'size':new}}
    if kind=='basket':
        h.cart_lines={j:1}
        h.basket_effect('event',{},dict(observation={'event':{key:j,'price':12,'in_stock':False}}))
    else:h.absorb(final)
    assert len(h.full)==len(h.rows)==2
    if kind in ('basket','stock'):
        assert not h.buyable(j) and h.price_of(j)==12 and h.full[j][field]['size']==old
    if kind=='reference':
        assert 'page it points at gives: 4 inches' in h.ledger(sources=True,only={n})
    # For conflicting labels and absent ownership two identical observations can have different underlying owners.
    true_owner=other if kind in ('foreign','single-foreign','unknown-other','reference','clash','both') else own
    pairs=[]
    for name,shelf,required in items:
        yes=[];no=[i] if shelf==own else []
        if kind=='both' and shelf==own:yes,no=[i],[]
        if required==need and shelf==true_owner and kind!='partial':
            if new in ('2–6 inch','2 to 6 inches'):yes.append(j)
            else:no.append(j)
        pairs.append((yes,no))
    return assess(h,pairs)
def exercise(m):
    rows={}
    for store,order,enum,rev in itertools.product(range(2),repeat=4):
        rec=[details[i] for i in ids[3*store:3*store+3]]
        rows[f'raw/{store}/{order}/{enum}/{rev}']=raw(m,rec,store,order,enum,rev)
    lo,hi='4 inches','2–6 inch'
    kinds=['same','foreign','single','single-foreign','shared','reference','moving','unknown-own','unknown-other','alias','alias-single','clash','free','stock','basket','partial','empty-single','both']
    for k,store,swap,warm in itertools.product(kinds,range(2),range(2),range(2)):
        seq=[(lo,hi),(hi,lo),(hi,'2 to 6 inches'),(lo,lo)]
        if k in ('stock','basket'):seq=[(hi,hi),(lo,lo)]
        if k=='partial':seq=[(hi,lo),(lo,hi)]
        for t,(a,b) in enumerate(seq):
            r=scene(m,store,k,a,b,swap,warm)
            rows[f'{k}/{store}/{swap}/{warm}/{t}']=r
    return rows
def cost(m):
    # Instrument scans for one repeated 96-row catalog after its initial load.
    visits=collections.Counter()
    def count(f,key):
        def measured(*a,**kw):
            visits[key]+=1
            return f(*a,**kw)
        return measured
    h=agent(m,stores[0],[('Frames','Frames','size: 2 to 6 inches')],['Frames','Tubes'])
    def record(i,x):
        return dict(id=f'R-{100+i}',title=f'Entry {i} detail',aisle='Frames' if i%2 else 'Tubes',in_stock=True,facts={'size':x,'color':'blue'})
    h.absorb([record(i,'4 inches' if i<95 else '2-6 inch') for i in range(96)])
    m._fact_block=count(m._fact_block,'facts')
    m._he_band_parts=count(m._he_band_parts,'parts')
    h.named_ids=count(h.named_ids,'named')
    h.category_key=count(h.category_key,'category')
    if hasattr(h,'he_group'):h.he_group=count(h.he_group,'groups')
    for i in range(12):h.ledger()
    ledger=dict(visits)
    visits.clear()
    high=0
    for i in range(8):
        h.absorb(record(95,'4 inches' if i%2 else '2-6 inch'))
        h.ledger()
        high=max(high,len(getattr(h,'he_band_memo',None) or {}))
    return dict(ledger12=ledger,edits8=dict(visits),peak_memo=high,model_calls=h.calls)
def run(arm):
    s=variant(arm)
    m=types.ModuleType('trial')
    exec(compile(s,arm,'exec'),vars(m))
    rows=exercise(m)
    return rows,dict(sha256=sha(s.encode()),bytes=len(s.encode()),cost=cost(m))
def summary(rows,base):
    n=collections.Counter()
    for k,r in rows.items():
        b=base[k]
        assert b['expected']==r['expected']
        n['total']+=1
        n['correct']+=int(r['ok'])
        n['label_ok']+=int(r['label_ok'])
        n['gained']+=r['ok']>b['ok']
        n['lost']+=r['ok']<b['ok']
        n['text_changes']+=r['digest']!=b['digest']
        for before,after,truth in zip(b['got'],r['got'],r['expected']):
            n['owner_gained']+=before!=truth and after==truth
            n['owner_lost']+=before==truth and after!=truth
            n['owners']+=1
            n['owner_correct']+=after==truth
    return dict(n)
def report(arm):
    rows,entry=(reference,first) if arm=='v68' else run(arm)
    if arm=='v68':base=rows
    else:base=reference
    if arm in ('source','dist'):assert rows==base
    kinds=sorted(set(k.split('/')[0] for k in rows))
    entry['groups']={kind:summary({k:v for k,v in rows.items() if k.startswith(kind+'/')},base) for kind in kinds}
    entry['total']=summary(rows,base)
    entry['digest']=sha(json.dumps(rows,sort_keys=True).encode())
    entry['examples']={}
    for k,v in rows.items():
        b=base[k]
        why='loss' if b['ok'] and not v['ok'] else 'gain' if v['ok'] and not b['ok'] else 'failure' if not v['ok'] else 'preserved'
        if why not in entry['examples']:entry['examples'][why]=dict(key=k,old=b['got'],new=v['got'],wanted=v['expected'])
    print(arm,entry['bytes'],entry['total'],entry['cost'],file=sys.stderr,flush=True)
    return entry
def holdout(m):
    # Identical six listings. The hidden evaluation assignment varies while every visible field stays fixed.
    rows={}
    for store,reverse,ours in itertools.product(range(2),repeat=3):
        key,dep,field=stores[store]
        h=agent(m,stores[store],[('Vases','Vases','size: 2 to 6 inches')],['Vases','Fridges'])
        def listing(j):
            r={key:f'V-{370+j}',dep:'Vases' if j==0 else 'Fridges','title':f'Product {840+j}','in_stock':True,
               field:dict(tone='red',origin='local')}
            if j in (0,5):r[field]['size']='4 inches' if j==0 else '2-6 inch'
            if j==5:r.pop(dep)
            return r
        records=[listing(j) for j in range(6)]
        h.absorb(records[::-1] if reverse else records)
        assert h.category_key()==dep and len(h.full)==6
        wanted=[(['V-375'] if ours else [],['V-370'])]
        rows[f'{store}/{reverse}/{ours}']=assess(h,wanted)
    assert all(rows[f'{k}/{r}/0']['digest']==rows[f'{k}/{r}/1']['digest'] for k,r in itertools.product(range(2),repeat=2))
    return rows
def second():
    out={}
    for arm in ['source','OF','U','UF','UP','UPV']:
        s=variant(arm)
        m=types.ModuleType('fixture')
        exec(compile(s,arm,'exec'),vars(m))
        rows=holdout(m)
        if arm=='source':base=rows
        out[arm]=dict(pin=sha(s.encode()),summary=summary(rows,base),one=rows['0/0/1'])
        print(arm,out[arm]['summary'],file=sys.stderr,flush=True)
    return out
def compact(data,held):
    columns=['total','correct','label_ok','gained','lost','owners','owner_correct','owner_gained','owner_lost']
    for k,r in data.items():
        r['groups']={g:[v[f] for f in columns] for g,v in r['groups'].items()}
        if k not in ('source','dist','OF','HF','UPV'):del r['examples']
    assert data['source']==data['dist']
    assert data['source']['digest']==data['v68']['digest']
    assert data['UPV']['total']['gained']==124 and data['UPV']['total']['owner_lost']==0
    assert all(v['pin']==data[k]['sha256'] and v['summary']['lost']==(0 if k=='source' else 4) for k,v in held.items())
    print(json.dumps(dict(columns=columns,main=data,holdout=held),sort_keys=True,separators=(',',':')))

reference,first=run('v68')
data={k:report(k) for k in ('v68','source','dist','F','O','OF','HF','S','P','U','UF','UP','UPV')}
compact(data,second())
PY
~~~
