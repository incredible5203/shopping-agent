"""One more chance only with new page fields, and re-open a topic only with room to spare."""
from pathlib import Path
from unittest.mock import patch
import types,json,sys,runpy
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A=runpy.run_path(str(J.parent/'v85-reassessment/adverse-Codex.py'))
def build(arm):
    s=T['base']
    if arm in ('retry','changed','both'):
        if arm=='retry':s=A['change'](s,'        self.shapes[name]=None\n','')
        else:
            s=A['change'](s,'        if name in self.shapes:\n            return self.shapes[name]',"""        if name in self.shapes:
            keys=getattr(self,'shape_fields',{}).get(name)
            if self.shapes[name]or not keys or not isinstance(observation,dict)or not keys<set(observation):return self.shapes[name]""")
            s=A['change'](s,'        self.shapes[name]=None\n',"""        self.shape_fields=getattr(self,'shape_fields',{})
        self.shape_fields[name]=None if name in self.shapes else set(observation)
        self.shapes[name]=None
""")
    if arm in ('again','spare','both'):
        old='if not crowded and len(labels)<=self.limits.list_short:'
        cond='new' if arm=='again' else '(new or len(self.lanes)>1 or len(self.lanes.get(number,()))>self.limits.list_last+1)'
        s=A['change'](s,old,'if '+cond+' and not crowded and len(labels)<=self.limits.list_short:')
    return s
def trial(arm):
    src=build(arm)
    ns={'__name__':'offline'}
    exec(compile(src,'trial','exec'),ns)
    def fresh():
        a=object.__new__(ns['Loom'])
        a.scope,a.trace=[],[]
        return a
    pages={}
    for mode in ('stable','recover','persistent','valid','decoy','same_keys'):
        a=fresh()
        a.shapes={}
        a.price_key=a.stock_key=None
        a.schemas={'scan':{'properties':{'after':{'type':'string'}}}}
        calls=[]
        def ask(lists,observation,name):
            calls.append(name)
            if mode=='valid'or mode in ('recover','same_keys') and len(calls)>1:
                return dict(rows='goods',count='total',next='more',next_arg='after')
            if mode=='decoy'and len(calls)>1:return dict(rows='goods',count='reviews',next='token',next_arg='after')
            return {}
        a.ask_shape=ask
        row=dict(goods=[dict(id='paper'),dict(id='pins')])
        data=dict(total=8,more='next')
        if mode in ('stable','valid','same_keys'):row.update(data)
        results=[]
        for i in range(4):
            if i==1 and mode=='decoy':row.update(reviews=91,token='unrelated')
            if i==1 and mode in ('recover','persistent'):row.update(data)
            if i==1 and mode=='same_keys':row['more']='updated'
            if i==2 and mode=='persistent':row['other']=0
            results.append(a.paging('scan',row.copy()))
        pages[mode]=[len(calls),sum(bool(x)for x in results)]
    topics={}
    for n in (3,4,5):
        for other in (0,1):
            a=fresh()
            a.quiet_lists=[]
            a.limits=types.SimpleNamespace(list_short=3,list_pair=2,list_wide=4,list_last=3)
            a.wide_ok=False
            a.msgs_free=lambda:1
            a.told_about=lambda *args:False
            a.plan_order=[]
            a.ask_mode='lists'
            labels=['flavor','allergen','weight','origin','pack'][:n]
            a.set_lanes({1:labels,**({2:['size']}if other else {})})
            a.settle(1,labels[:2],False,[],False)
            topics[str(n)+'/'+str(other)]=a.next_ask(a.lanes,a.lane_found,a.lane_spent,a.lane_used)
    return dict(pages=pages,topics=topics,bytes=len(src.encode()))
if __name__=='__main__':
    proxy=types.ModuleType('src.agent.proxy_client')
    proxy.ProxyClient=A['R']['NoProxy']
    with patch.dict(sys.modules,{'src.agent.proxy_client':proxy}):
        rows={k:trial(k)for k in ('control','retry','changed','again','spare','both')}
    print(json.dumps(rows,sort_keys=True,indent=1))
