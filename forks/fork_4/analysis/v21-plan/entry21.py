"""Public entry and real tool calls. The scripted shopper model deliberately insists on checking out."""
from collections import Counter
import json,sys,runpy
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy21 import ARM,v
api=runpy.run_path(str(v.HERE.parent/'v3-plan/choice/probe.py'))
check=api['check']

class Market(api['Shop']):
    def __init__(self,a,case,limit):
        self.case=case
        self.opening=case.startswith('opening')
        self.reply=case.startswith('reply')
        self.inspected=False
        super().__init__(a,kind='none',messages=int(self.reply),limit=limit)
        self.query='Buy 1 from category "mugs"'+('. Ask me what "coating" I want.' if self.reply else ' with "coating" exactly "stone".')
        self.query+=' You may send '+str(self.messages)+' messages.'
        details={'shape':'round','sides':'smooth'}
        if 'absent' not in case:details['coating']='stone' if case.endswith('fit') else 'stone blue'
        self.record=dict(sku=api['ITEM'],title='Mug',category='mugs',price=9,stock=2,properties=details)
        self.rows=[self.record if self.opening else {k:x for k,x in self.record.items() if k!='properties'}]
        if case.startswith('partial'):
            # The opening describes shape only. A later tool supplies the decisive coating in a second block.
            self.rows[0]['properties']={'shape':'round','sides':'smooth'}
            self.record['specifications' if 'renamed' in case else 'properties']=self.record.pop('properties')
    def infer(self,body):
        got=super().infer(body)
        if self.requests[-1]=='brief' and not self.opening:
            data=json.loads(got['content'])
            data['roles']['open']='inspect'
            got['content']=json.dumps(data)
        if self.requests[-1]=='loop' and not self.opening and not self.inspected:
            got['tool_calls'][0]['function']=dict(name='inspect',arguments=json.dumps(dict(sku=api['ITEM'])))
        return got
    def respond(self,path,body):
        act=body.get('action') or {}
        if act.get('name')=='inspect':
            assert act['args']==dict(sku=api['ITEM']) and body['step']==len(self.wire)+1
            self.wire.append(['inspect',act['args']])
            self.inspected=True
            return api['response'](dict(step=body['step'],finished=False,replayed=False,observation=self.record))
        obj=super().respond(path,body)
        if self.reply and act.get('name')=='ask':
            self.answers[-1]='For mugs, I want coating exactly "stone".'
            obj.data['observation']=dict(value=self.answers[-1])
        return obj

def record(a,case,n):
    shop=Market(a,case,n)
    orig=a.agent_main
    calls=Counter()
    def entry(world):
        view=world['environment']['policy_view']
        if not shop.opening:view['tools'].append(check.tool('inspect',sku='string'))
        return orig(world)
    def profile(frame,event,arg):
        if event=='call' and frame.f_globals is a.__dict__ and frame.f_code.co_name in (
                'field_terms','field_details','field_answer','field_conflict','basket_ok','hr_candidates',
                'states_needs','hv_effort_rank','act','stale_checkout'):
            calls[frame.f_code.co_name]+=1
    with patch.object(a,'agent_main',entry):
        prior=sys.getprofile()
        sys.setprofile(profile)
        try:r=shop.run()
        finally:sys.setprofile(prior)
    return dict(wire=shop.wire,answers=shop.answers,methods=calls,finished=r['finished'],bought=r['bought'],
                requests=r['requests'],phases=r['phases'],usd=r['usd'],inspected=shop.inspected)

def run():
    report={}
    for code in ('base','ERN','NS','ERNSWC','ERNSWCO','ERNSWCI',ARM):
        a=api['load'](v.write(code))
        rows={}
        totals=Counter()
        if code=='base':base=rows
        for source in ('read','reply','opening','partial','partial_renamed'):
            for tag in ('fit','absent','longer'):
                if source.startswith('partial') and tag!='fit':continue
                for n in (6,14):
                    k=source+'_'+tag+'/'+str(n)
                    r=rows[k]=record(a,source+'_'+tag,n)
                    b=base[k]
                    totals.update(n=1,requests=r['requests'],extra=max(0,r['requests']-b['requests']),
                        saved=max(0,b['requests']-r['requests']),done=r['finished'],new_open=b['finished'] and not r['finished'],
                        valid=r['bought'] and tag=='fit',wrong=r['bought'] and tag!='fit',
                        lost=b['bought'] and not r['bought'] and tag=='fit',
                        added=not b['bought'] and r['bought'] and tag!='fit')
        report[code]=dict(sha256=a.source_digest,rows=rows,totals=totals)
    return report

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
