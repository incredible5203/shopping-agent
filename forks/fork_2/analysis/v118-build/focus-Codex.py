"""Reproduce every frozen-plan action, interleaved, reversed and with new modules for each shop."""
from pathlib import Path
import runpy,sys,json,lzma
from types import SimpleNamespace
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
P=J.parent/'v118-plan'
D=P/'final'
I=runpy.run_path(str(J/'implement-Codex.py'))
R=runpy.run_path(str(P/'panels-Codex.py'))
sha,pack=R['sha'],R['pack']
def original(name,p=P):
    b=(p/(name+'-Codex.json.xz')).read_bytes()
    assert sha(b)==json.loads((p/(name+'-Codex.json')).read_bytes())['archive']
    return json.loads(lzma.decompress(b))
def timed(pair):
    cls=pair[0].Loom
    send=cls.send
    def ask(s,*args,**kwargs):
        if s.msg_used==context.when:
            s.run_cart({next(k for k,n in context.case['targets'].items()if n==1):1},[],1)
        ans=send(s,*args,**kwargs)
        context.events.append([s.step,s.msg_used,s.cart_at,getattr(s,'grant_note',None),getattr(s,'cart_pause',None),
                              s.cancelled_order,getattr(s,'copy_left',None),getattr(s,'resumed_at',None),s.pay_term])
        return ans
    cls.send=ask
    context=SimpleNamespace()
    return context
def panels(source,stores):
    stats={}
    for title in ('timing','later','late','procedure','follow','confirmation'):
        data=original(title,P if title in ('procedure','follow')else D)
        expected=data['rows']['selected']
        count=0
        for reverse in (False,True):
            api=R['E']['aqua']()[0]
            if title=='late':
                api,inputs=R['E']['aqua'](runpy.run_path(str(P/'late-Codex.py'))['cases'])
                assert inputs==data['inputs']
            pair=api['FIX']['load'](str(source))
            context=timed(pair)if title in ('timing','later')else None
            if not context and title!='late':
                class Shop(api['Pressroom']):
                    def __init__(s,c):
                        super().__init__(c)
                        for record in s.items.values():record['attributes']['finish']=c['finish']
                api['Pressroom']=Shop
                read=pair[0].Loom.read_request
                def reader(s):
                    brief=s.ask_brief()
                    if case['given']:brief['items'][0]['musts']=['finish: matte']
                    s.ask_brief=lambda:brief
                    read(s)
                    assert s.request==case['request']
                    if title!='confirmation':
                        state=dict(needs=s.needs_now(),mandate=s.mandate,scope=s.request_scope(),opening=[s.opening_block(e)for e in (True,False)])
                        assert json.loads(pack(state))==row['trace']
                pair[0].Loom.read_request=reader
            for key in sorted(expected,reverse=reverse):
                row=expected[key]
                case=inputs[key.split('/',1)[1]]if title=='late'else data['inputs'][key]
                if context:
                    world,when,_=key.split('/',2)
                    api=stores[world][0]
                    context.when=int(when)
                    context.case=case
                    context.events=[]
                visit=json.loads(pack(api['visit'](pair,case)))
                assert visit==row['visit'],(title,key,reverse)
                if context:assert json.loads(pack(context.events))==row['events']
                if not reverse:
                    count+=int(not row['errors']if 'errors'in row else row['correct']if 'correct'in row else not any(row['faults'].values()))
        stats[title]=count
        print(title,count,len(expected),flush=True)
    module=SimpleNamespace(**runpy.run_path(str(source)))
    owner=runpy.run_path(str(P/'ownership-Codex.py'))['evaluate'](module)
    assert json.loads(pack(owner))==I['read'](D/'ownership-Codex.json')['selected']
    stats['ownership']=len(owner)
    check=runpy.run_path(str(P/'extraction-Codex.py'))
    brief=json.loads(pack(check['R']['evaluate'](module)))
    ref=I['read'](P.parent/'v117-plan/final/requests-Codex.json')
    change=I['read'](P/'extraction-Codex.json')
    assert json.loads(pack(check['probe'](module)))==change['controls']['selected']
    assert brief['literal']==ref['literal'] and brief['rows']==ref['rows']|change['delta']['selected']
    stats['brief']=sum(r['correct']for r in brief['rows'].values())
    stats['literal']=sum(r['outcome']=='refuted/confirmed'for r in brief['literal'])
    return stats
def run(source,out):
    assert sha(source.read_bytes())==I['PIN']
    stores,_=R['E']['groups']()
    old=original('base-visits')
    candidate=old['rows']|original('narrow-visits')['rows']
    assert old['inputs']=={n:t for n,(_,t)in stores.items()}
    ids=sorted(candidate,key=lambda k:tuple(k.split('/')[1:])+tuple(k.split('/')[:1]))
    report={}
    separate={}
    def replay(pair,keys):
        observed={}
        for key in keys:
            n,k=key.split('/',1)
            world,cases=stores[n]
            v=json.loads(pack(world['visit'](pair,cases[k])))
            row=dict(visit=v,errors=sorted(set(world['errors'](cases[k],v))))
            assert row==candidate[key],key
            observed[key]=row
        return observed
    for kind,order in [('interleaved',ids),('reverse',ids[::-1])]:
        pair=stores['trail'][0]['FIX']['load'](str(source))
        observed=replay(pair,order)
        by=R['R']['score'](stores,old['rows'],observed)
        report[kind]=sha(pack(observed))
        print(kind,by['all'],flush=True)
    assert len(set(report.values()))==1
    assert [by[k]['correct']for k in ('foil','ceramic','challenge','trail','extra','camp')]==[336,520,304,464,256,504]
    assert by['all']['lost']==by['all']['new_error']==0
    for n,(api,cases)in stores.items():
        rows=replay(api['FIX']['load'](str(source)),(n+'/'+k for k in cases))
        separate[n]=dict(n=len(rows),digest=sha(pack(rows)))
    assert separate==I['read'](D/'separate-Codex.json')['narrow']
    print('separate',len(separate),flush=True)
    payload=dict(digests=report,program=I['META'],by=by,extra=panels(source,stores),separate=separate)
    out.write_text(json.dumps(payload,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
