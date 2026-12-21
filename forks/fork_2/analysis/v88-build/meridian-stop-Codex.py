"""Paired removal of one recipient clause after observing the main Meridian results."""
from collections import Counter
from pathlib import Path
from multiprocessing import get_context
import runpy,lzma,json,sys
D=Path(__file__).parent
m=runpy.run_path(str(D/'meridian-Codex.py'))
PROTOCOL='9cea72348d846239b130b313f1172bc8843210b0c474a89848d0ce312b1c342d'
sha,pack=m['sha'],m['pack']
def cases():
    result={}
    for k,c in m['contracts']().items():
        if c['form']!='locked':continue
        suffix=' This order is for my partner.'
        assert c['request'].endswith(suffix)
        result[k]=dict(c,request=c['request'].removesuffix(suffix))
    assert len(result)==192
    return result
def execute(job):
    p,arm,order=job
    cs=cases()
    if order=='reloaded':
        blocks=[[k for k,c in cs.items()if (c['mode'],c['ending'])==iface]for iface in m['INTERFACES']]
    else:blocks=[list(cs)[::1 if order=='alternating'else -1]]
    records={}
    for keys in blocks:
        pair=m['FIX']['load'](str(p))
        for key in keys:records[key]=m['visit'](pair,cs[key])
    print(arm,order,sha(pack(records)),flush=True)
    return records
def collect(folder,candidate):
    folder.mkdir(exist_ok=True,parents=True)
    sources={'v87':m['F']/'agent_v87.py','v88':candidate}
    for arm,p in sources.items():
        b=p.read_bytes()
        assert (len(b),sha(b))==m['PINS'][arm]
    jobs=[(file,arm,order)for order in m['SCHEDULES'] for arm,file in sources.items()]
    with get_context('fork').Pool(3)as workers:rows=workers.map(execute,jobs)
    assert rows==rows[:2]*len(m['SCHEDULES'])
    orders={q:dict(zip(sources,[sha(pack(d))for d in rows[i:i+2]]))for i,q in zip(range(0,6,2),m['SCHEDULES'])}
    data=dict(cases=cases(),rows=dict(zip(sources,rows[:2])),orders=orders)
    (folder/'meridian-stop-Codex.json.xz').write_bytes(lzma.compress(pack(data),preset=4))
def report(folder,verify=False):
    main=(folder/'meridian-Codex.json.xz').read_bytes()
    blob=(folder/'meridian-stop-Codex.json.xz').read_bytes()
    base=json.loads(lzma.decompress(main))
    second=json.loads(lzma.decompress(blob))
    cs,rows,orders=second['cases'],second['rows'],second['orders']
    assert pack(cs)==pack(cases())and set(orders)==set(m['SCHEDULES'])
    result=dict(pins=m['PINS'],protocol=PROTOCOL,orders=orders,archive=sha(blob),main=sha(main),
                groups={},failures={},changed=[],lost=[],added={},extra={},worse={},changed_prompts=[])
    for arm,records in rows.items():
        digest=sha(pack(records))
        assert records.keys()==cs.keys()and all(order[arm]==digest for order in orders.values())
        groups=result['groups'][arm]={}
        failures=result['failures'][arm]={}
        for key,c in cs.items():
            r=records[key]
            reference=base['rows'][arm][key]
            x,y=reference['frames'][0],r['frames'][0]
            vals,errors=m['inspect'](c,r)
            if errors:failures[key]=errors
            vals.update(scope_stop=int(y['scope']=='stop'),scope_empty=int(not y['scope']),
                hold=int(y['mandate']=='hold'),stop=int(y['mandate']=='stop'),priced=int(y['price_hold']),
                changed_opening=int(x!=y),changed_actions=int(reference['actions']!=r['actions']),
                added_success=int(bool(m['issues'](c,reference))and not errors),
                lost_success=int(not m['issues'](c,reference)and bool(errors)))
            style=key.split('/')[-1]
            for group in ('all',style,c['script'],style+'/'+c['script'],style+'/profile/'+c['shape']):
                groups.setdefault(group,Counter()).update(vals)
    for k,c in cs.items():
        x,y=rows['v87'][k],rows['v88'][k]
        bf,af=(m['issues'](c,r)for r in (x,y))
        if af and not bf:result['lost'].append(k)
        if errors:=sorted(set(af)-set(bf)):result['added'][k]=errors
        if extra:=[s for s,n in y['effort'].items()if n>x['effort'][s]]:result['extra'][k]=extra
        if harms:=[s for s,n in y['result'].items()if n!=x['result'][s]and n!=c['expected'][s]]:result['worse'][k]=harms
        if x['local']!=y['local']:result['changed_prompts'].append(k)
        if x!=y:result['changed'].append(k)
    output=folder/'meridian-stop-Codex.json'
    if verify:assert json.loads(output.read_bytes())==json.loads(pack(result))
    else:output.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    for a,g in result['groups'].items():
        print(a,g['all'],flush=True)
        for k in ('original','variant'):
            print(k,*[g[k][j]for j in ('correct','scope_stop','stop','hold','priced','changed_actions','added_success','lost_success')])
    for k in ('lost','added','extra','worse','changed_prompts','changed'):print(k,len(result[k]))
    assert not any(result[k]for k in('lost','added','extra','worse','changed_prompts'))
    assert not result['changed']
    assert result['groups']['v88']['original']['stop']==96
    assert result['groups']['v88']['variant']['scope_empty']==96
    assert result['groups']['v88']['all']['lost_success']==16
if __name__=='__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.version_info[:3]==(3,12,15)
    assert sha((D/'meridian-stop-Codex.md').read_bytes())==PROTOCOL
    if sys.argv[1:]==['--archive']:report(D,True)
    else:
        folder=Path(sys.argv[1])
        collect(folder,Path(sys.argv[2])if len(sys.argv)>2 else m['F']/'agent_v88.py')
        report(folder)
