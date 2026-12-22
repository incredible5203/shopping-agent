"""Build reversible local interventions from the selected train v125 bytes."""
from pathlib import Path
import runpy,sys
K=Path(__file__).resolve().parent
A=K.parent
P=A/'v125-plan'
V=runpy.run_path(str(P/'evidence-Codex.py'))
T=runpy.run_path(str(P/'trials-Codex.py'))
PIN=V['chosen']
once=T['once']
shared={k:'self.'+s+'()' for k,s in zip('bag auth askn each nums need keepn deny'.split(),
        'cart_ids approval_context order_approval_steps per_item_budget numbered needs_now finish_keep refusal_stands'.split(),strict=True)}
def compact(s):
    v=s
    h=''
    for (key,expr),count in zip(shared.items(),(86,21,18,18,42,36,25,17),strict=True):
        assert 'self.'+key+'('not in s and 'def '+key+'('not in s and s.count(expr)==count
        v=v.replace(expr,'self.'+key+'()')
        h+=f'    def {key}(self):return {expr}\n'
    anchor='    def at_limit(self)'
    v=once(v,anchor,h+anchor)
    original=once(v,h,'')
    for key,expr in shared.items():original=original.replace('self.'+key+'()',expr)
    assert original==s
    return v
helper=r"""    def grows(self,name,args):
        i,q=args.get('item_id'),args.get('quantity')
        if not(_b(i,str)and type(q)is int and q>0 and _n(args)==2 and i in self.rows and self.cart_seen_at>=0 and self.current_view()and _b(self.cart_view,dict)):return
        p=self.tool_fields(name)
        if p.keys()!={'item_id','quantity'}or not _b(p['quantity'],dict)or p['quantity'].get(MIN)!=0 or not self.cart_sets(name):return
        v=self.cart_view
        x=v.get('lines')
        if v.keys()-{'lines','fee','total'}or not _l(x)or _n(x)>1:return
        if x:
            r=x[0]
            if not(_b(r,dict)and not r.keys()-{'item_id','quantity','price'}and r.get('item_id')==i and type(r.get('quantity'))is int and 0<r['quantity']<q and self.cart_lines=={i:r['quantity']}):return
        elif self.cart_lines:return
        for t in self.tools:
            f=t[FUNC]
            if f['name']==name:return _f(r'set (the )?(exact |absolute |new )?quantity( of pieces)?( for (one|an|the) item)?[.]?',str(f.get(DESC)).strip(),_i)
"""
def change(s,arm):
    line,=[v for v in s.splitlines()if ' and any(args.get(k)==\'add\''in v]
    head,tail=line[:-1].split(' and any(args.get(k)')
    predicate="any(args.get(k)"+tail
    if arm in ('case','combined'):
        predicate=predicate.replace("args.get(k)=='add'","args.get(k)in('add','ADD','Add')").replace("==['add','remove']","in(['add','remove'],['ADD','REMOVE'],['Add','Remove'])and args[k]in p['enum']")
    if arm in ('growth','combined','stock'):
        s=once(s,'    def act(self,name:str,args:_D,preview=False)',helper+'    def act(self,name:str,args:_D,preview=False)')
        predicate+='or self.grows(name,args)'
    if arm=='blind':predicate+='or self.cart_sets(name)'
    if arm=='empty':predicate+="or self.cart_sets(name)and self.current_view()and _b(self.cart_view,dict)and self.cart_view.get('lines')==[]"
    s=once(s,line,head+' and ('+predicate+'):')
    if arm=='stock':
        s=once(s,'if not off and (a:=self.observed_attrs.get(i))','if not off and self.record(i).get(self.stock_key)is False:self.edit_hold=CART_VETO;return\n                if not off and (a:=self.observed_attrs.get(i))')
    return s
def build(path,q):
    b=path.read_bytes()
    assert V['sha'](b)==PIN
    base=b.decode()
    share=compact(base)
    return T['write'](q,dict(base=base,share=share,**{k:change(share,k)for k in ('blind','empty','stock','growth','case','combined')}))
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
