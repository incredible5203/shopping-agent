"""Finite contacts and failed page readers. End at the first new question or simulated inference."""
from pathlib import Path
from unittest.mock import patch
import json, types, runpy, sys

J=Path(__file__).parent
G=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path('winners/research/race60-Codex_train/adaptation/probes-Codex_train.py')

def change(source,original,new):
    assert source.count(original)==1
    return source.replace(original,new)

def trial(q,arm,source):
    out={}
    path=q/f'arms/{arm}.py'
    if arm in ('v84','joint','pricedrop'):assert path.read_text()==source
    else:path.write_text(source)
    loom=runpy.run_path(str(path))['Loom']
    def make():
        a=object.__new__(loom)
        a.scope,a.trace=[],[]
        return a
    for name in ('always_bad','recovered','valid'):
        a=make()
        a.shapes={}
        a.price_key=a.stock_key=None
        a.schemas={'scan':{'properties':{'after':{'type':'string'}}}}
        page={'shelf':[{'id':'p1'},{'id':'p2'}],'size':10,'more':'m7'}
        good=dict(rows='shelf',count='size',next='more',next_arg='after')
        calls=[]
        def ask(*args):
            calls.append(name)
            return good if name=='valid' or name=='recovered' and len(calls)>1 else {}
        a.ask_shape=ask
        result=[a.paging('scan',page) for _ in range(4)]
        assert all(r in (None,(10,2,'after','m7'))for r in result)
        out[name]=dict(reader_calls=len(calls),continuations=sum(bool(r)for r in result))
    for labels in (['finish','frame','gauge','material','length'],['flavor','allergen','weight','origin','pack']):
        a=make()
        a.quiet_lists=[]
        a.limits=types.SimpleNamespace(list_short=3,list_pair=2,list_wide=4,list_last=3)
        a.wide_ok=False
        a.msgs_free=lambda:1
        a.told_about=lambda *args:False
        a.plan_order=[]
        a.ask_mode='lists'
        a.set_lanes({1:labels})
        a.settle(1,labels[:2],False,[],False)
        i,asked=a.next_ask(a.lanes,a.lane_found,a.lane_spent,a.lane_used)
        assert i==1 and len(asked)==3
        # Same partial reply. One buyer still needs field 2, another needs field 5.
        out[labels[0]]=dict(next_topics=asked,second_available=labels[1] in asked,last_available=labels[4] in asked)
    return out

def main(q):
    base=G['build']('v84')
    variants={'v84':base,'pricedrop':G['build']('pricedrop'),'joint':G['build']('joint'),
        'askagain':change(base,'if not crowded and len(labels)<=self.limits.list_short:',
                          'if new and not crowded and len(labels)<=self.limits.list_short:'),
        'retry':change(base,'        self.shapes[name]=None\n','')}
    data={a:trial(q,a,s)for a,s in variants.items()}
    assert data['v84']==data['joint']==data['pricedrop']
    for group in ('finish','flavor'):
        for a in variants:
            row=data[a][group]
            assert row['second_available']==(a=='askagain') and row['last_available']==(a!='askagain')
    for a in variants:
        assert data[a]['valid']==dict(reader_calls=1,continuations=4)
        assert data[a]['always_bad']==dict(reader_calls=4 if a=='retry' else 1,continuations=0)
        assert data[a]['recovered']==(dict(reader_calls=2,continuations=3) if a=='retry' else dict(reader_calls=1,continuations=0))
    (q/'adverse.json').write_text(json.dumps(data,sort_keys=True))

if __name__=='__main__':
    assert __debug__
    proxy=types.ModuleType('src.agent.proxy_client')
    proxy.ProxyClient=R['NoProxy']
    with patch.dict(sys.modules,{'src.agent.proxy_client':proxy}):main(Path(sys.argv[1]))
