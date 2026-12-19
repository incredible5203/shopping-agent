"""Isolate detail precedence and late evidence after a payment hold."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial24 import *
import pages23 as p

def facts(a):
    kept=[]
    original=a.Loom.unspelled
    def capture(self,name,seen):
        kept.append(self)
        return original(self,name,seen)
    with patch.object(a.Loom,'unspelled',capture):
        cases24.page(a,'facts','answer/0/one')
    state=kept[-1]
    result={}
    ident='V-893'
    for mode in ('match','detail','detail-first','last','first','repeat','empty','missing','other','two','stale','literal','declined'):
        state.field_terms={('Mats','finish'):'brushed'}
        state.field_questions={('Mats','finish')} if mode!='literal' else set()
        state.field_rows={}
        state.cart_lines={}
        state.full={}
        state.opened=set()
        state.id_key='sku'
        row=dict(sku=ident,title='Floor mat',category='Mats',price=3,stock=4,attributes={'finish':'brushed'})
        other=dict(row,attributes={'finish':'rough'})
        state.rows={ident:row}
        if mode in ('detail','detail-first'):
            state.full[ident]=other
            if mode=='detail':state.opened.add(ident)
            state.collect_fields(other)
        if mode=='empty':row['attributes']={}
        if mode=='missing':row.pop('category')
        if mode=='other':row['category']='Covers'
        if mode=='two':row['department']='Covers'
        if mode=='stale':row['stale']=True
        rows={'first':[row,other],'last':[other,row],'repeat':[row,row]}.get(mode,[row])
        response=dict(results=rows,total=len(rows))
        if mode=='declined':response['error']='No access.'
        state.unspelled(state.roles['search'],response)
        result[mode]=dict(record=state.field_rows.get(ident),issue=state.field_issue({ident:1}),response=response)
    return normalize(result)

class Revision(p.Store):
    def __init__(self,a,delay,idx):
        super().__init__(a,cases24.PAIRS[idx],'unknown',False,False)
        self.waits=0
        self.delay=delay
        self.recheck=False
        self.expected=self.choose(self.groups[0],True)
    def route(self,path,body):
        proposal=super().route(path,body)
        if body.get('tools') and self.actual and 1 in self.pages:
            self.waits+=1
            if not self.recheck and self.waits>self.delay:
                self.recheck=True
                return p.read10.d.call('find_products',dict(query='latest editions'))
            return p.read10.d.call('submit_order',{})
        return proposal
    def env(self,body):
        # The competing offers expire after the initial comparison in all arms.
        if body['step']>=7:
            for row in self.groups[1]:row['stock']=0
        out=super().env(body)
        if body['action']['args'].get('query')=='latest editions':
            rows=deepcopy(sum(self.groups,[]))
            obs=dict(results=rows,total=len(rows),next_cursor=None,sort_by='relevance')
            self.visible.update((row['sku'],row) for row in rows)
            self.received[-1]=obs
            return p.read10.d.p.result(dict(step=body['step'],finished=False,observation=obs))
        return out

def revisions(a):
    out={}
    for delay in (1,3,7,13):
        for idx in (0,1):
            o=Revision(a,delay,idx)
            row=p.outcome(a,o,'unknown')
            assert o.choose(sum(o.groups,[]),True)==o.expected and row['paid']<=48855
            out[f'{delay}/{idx}']=dict(**row,waits=o.waits,recheck=o.recheck)
    return out

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    for arm in ('v23','O','a','f','K',FINAL):
        a=fresh(variant(arm))
        for mode,fn in [('precedence',facts),('revisions',revisions)]:
            if arm not in ('v23',FINAL) and ((mode=='precedence')==(arm=='K')):continue
            data=fn(a)
            check('data/'+arm+'/'+mode+'.json.xz',data,'--record' in sys.argv)
            print(arm,mode,[k for k,v in data.items() if not v.get('issue') and v.get('correct',True)],flush=True)
