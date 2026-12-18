"""Normal entry point, including changed contracts and model-proposed continuations."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from choice16 import r,v
from anatomy16 import ARM
Shop=r.show['Shop']
digest=r.earlier['DIGEST']
policy='The catalog can take time to update. Replace the missing product before paying.'
message='One of the selected products has run out. Pick a replacement.'
recovery='A new request to checkout automatically reserves the missing line. Please retry.'

class Market(Shop):
    def __init__(self,a,case,cap):
        super().__init__(a,kind='none',messages=0,pair=True,limit=cap)
        self.case=case
        self.pays=0
        self.looked=False
        for row in self.rows:
            for k in set(row)-{'sku','title','category','price','stock'}:
                del row[k]
    def infer(self,body):
        if 'RESULT (first rows only):' in str(body['messages']):
            self.requests.append('shape')
            return dict(content=json.dumps(dict(rows='results',price='price',stock='stock')))
        if 'THE NOTE:' in body['messages'][0]['content']:
            self.requests.append('note')
            return dict(content=json.dumps(dict(kind='change',sold_out=True,gone=[],summary='Missing line.')))
        result=super().infer(body)
        if self.case.startswith('stock_search'):
            if self.requests[-1]=='brief':
                brief=json.loads(result['content'])
                brief['roles']['search']='search'
                result['content']=json.dumps(brief)
            if not self.looked and body.get('tools') and result.get('tool_calls'):
                result['tool_calls'][0]['function']=dict(name='search',arguments=json.dumps(dict(page=2)))
        return result
    def respond(self,path,body):
        if path=='/environment/call' and body['action']['name']=='search':
            assert body['step']==len(self.wire)+1
            self.looked=True
            self.wire.append(['search',body['action']['args']])
            return r.show['response'](dict(step=body['step'],finished=False,observation=dict(results=self.rows)))
        x=super().respond(path,body)
        if path=='/environment/call' and body['action']['name']=='checkout':
            self.pays+=1
            if self.pays==1:
                text='An item in this basket just sold out. Its identifier is unavailable.' if self.case.startswith('stock_search') else message
                x.data.update(finished=False,observation=dict(observation=dict(fine=True),refusal=[text]))
        return x

def row(a,case,cap):
    supply=case.startswith('stock')
    if supply:
        shop=Market(a,case,cap)
        text='unused'
    else:
        shop=Shop(a,messages=1,limit=cap)
        shop.rows[0]['currency']='USD'
        text='The blue mug costs 7 USD. Would you like it?'
        if case=='promotion':
            shop.query+=' My coupon reduces the price to 7 USD.'
        if case=='availability':
            text='The blue mug is unavailable. Would you like it?'
        if case=='correct':
            text='The blue mug costs 9 USD. Would you like it?'
    main=a.agent_main
    act=a.Runtime.act
    held=[]
    def inject(problem):
        view=problem['environment']['policy_view']
        if supply:
            if case.startswith('stock_search'):
                view['tools'].append(r.show['check'].tool('search',page='integer'))
            if case!='stock_silent':
                view['terms']=recovery if case in ('stock_auto','stock_search_auto') else policy
            if case=='stock_service':
                view['tools'][1]['function']['description']=recovery
            if case=='stock_override':
                view['opening']['terms']=recovery
        if case=='service':
            view['tools'][1]['function']['description']='Every item is reduced by 2 USD. Show the final price after discount.'
        if case=='binding':
            problem['environment']['binding']['terms']='The shopper has a 2 USD discount per item.'
        return main(problem)
    def watch(q,name,args):
        result=act(q,name,args)
        if name==q.buy_tool:
            held.append([q.step,bool(result),bool(getattr(q,'supply_hold',None)),q.stale_order==q.cart_lines])
        return result
    with patch.object(a,'agent_main',inject),patch.object(a.Runtime,'act',watch),patch.dict(shop.infer.__globals__,DISPLAY=text):
        data=shop.run()
    return dict(wire=digest(data['wire']),actions=[s[0] for s in data['wire']],sent=text in shop.questions,
        messages=len(shop.questions),finished=data['finished'],bought=data['bought'],calls=data['requests'],
        microdollars=round(data['usd']*1e6),payments=held)

def run():
    report={}
    for code in ('base','PA','PAR','PAV','D','E',ARM):
        a=r.show['load'](v.write(code))
        rows={}
        for name in ('stock_delay','stock_auto','stock_override','stock_silent','stock_service','stock_search','stock_search_auto',
                     'discount','promotion','binding','service','correct','availability'):
            for cap in ((4,8,18,40) if name.startswith('stock') else (4,5,6)):
                rows[name+str(cap)]=row(a,name,cap)
        if code=='base':
            baseline=rows
        changes=[k for k in rows if baseline[k]!=rows[k]]
        print(code,changes,file=sys.stderr,flush=True)
        report[code]=dict(rows=rows,changes=changes,**v.c.info(v.variant(code)))
    return report

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
