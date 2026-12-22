"""Factor the growth decision, current product evidence and available read allowance.
The fixture declares a single item, validated request, detail namespaces and exact cart schema.
No policy function is given the private seller basket or a success label.
"""
from pathlib import Path
import runpy,sys,inspect,json
from collections import Counter
K=Path(__file__).resolve().parent
S=runpy.run_path(str(K/'sellers-Codex.py'))
E=S['E']
def effect(s,call,record,mode,budget):
    item=call['item_id']
    s.edit_hold=''
    if mode=='direct':return s.act(s.role('cart'),call)
    def read(role,args):
        nonlocal budget
        if not budget or s.left()<3:return None
        budget-=1
        return (s.act(s.role(role),args)or{}).get('observation')
    def increasing():
        if call.get('operation')=='add':return True
        if 'operation'in call or not s.cart_sets(s.role('cart')):return None
        view=s.cart_view if s.current_view()else None
        if view is None and mode!='product':view=read('cart_view',{})
        if not view or not isinstance(view.get('lines'),list):return None
        lines=[r['quantity']for r in view['lines']if r['item_id']==item]
        if len(lines)>1:return None
        return call['quantity']>(lines or [0])[0]
    def fresh(rec):
        if not rec or rec.get('item_id')!=item:return None
        if rec.get('in_stock')is False:return False
        for owner,need in s.needs_now():
            if owner!=1 or ': 'not in need:return None
            field,want=need.split(': ',1)
            values={rec[k][field]for k in ('attributes','facets')if field in rec.get(k,{})}
            if len(values)!=1:return None
            if values!={want}:return False
        return True
    positive=increasing()
    if positive is False or (positive is None and mode=='product'):
        return s.act(s.role('cart'),call)
    if positive is None:return
    if mode=='cart':
        good=not any(s.review_requirement(item,n,v,{item:1},False)['state']=='confirmed'for n,v in s.needs_now())
    else:
        good=fresh(record)
        if good is None:good=fresh(read('open',dict(item_id=item)))
    if good is True:return s.act(s.role('cart'),call)
def main(q,out):
    text=inspect.getsource(S['run'])
    a=text.index('    if restricted and')
    b=text.index('    did=any',a)
    text=text[:a]+"    effect(s,args,rec,*restricted)\n"+text[b:]
    text=text.replace("('correct','shipping','new-good')","('correct','shipping','new-good','sparse-good')")
    text=text.replace("if source=='sparse':","if source.startswith('sparse'):")
    text=text.replace('    s.absorb(m._restore(rec))',"""    if source=='stock-out':rec['attributes']['material']='steel';rec['in_stock']=False
    if source=='conflict':rec['facets']={'material':'steel'}
    if source in ('stock-out','conflict'):shop.items[i]=deepcopy(rec)
    s.absorb(m._restore(rec))""")
    env=dict(S,effect=effect)
    exec(text,env)
    inputs=[(op,src,1)for op in ('reduction','confirmed','empty','replace','increase')for src in
            ('correct','wrong','shipping','new-good','new-bad','sparse','sparse-good','stock-out','conflict')]
    rows={};summary={}
    old=E['raw'](out/'sellers-Codex.json.xz')['local_explicit_pause']['cases']
    for mode,max_reads in [('direct',0),('cart',2),('product',2),('both',0),('both',1),('both',2)]:
        pair=S['A']['FIX']['load'](str(q/'arms/selected.py'))
        name=mode+str(max_reads)
        data={};counts={}
        for c in inputs:
            k='/'.join(c[:2])
            r=data[k]=env['run'](pair,c,(mode,max_reads))
            previous=rows.get('direct0',data)[k]
            if mode=='direct'and k in old:assert json.loads(E['pack'](r))==old[k]
            def reads(v):return sum(a['role']!='cart'for a in v['actions'])
            extra=reads(r)-reads(previous)
            assert 0<=extra<=max_reads
            for group in ('all','original'if k in old else'additional',c[0],c[1]):
                counts.setdefault(group,Counter()).update(n=1,correct=int(r['correct']),lost=int(previous['correct']and not r['correct']),
                   gain=int(not previous['correct']and r['correct']),wrong=int(r['dispatched']and not r['expected']),
                   blocked=int(not r['dispatched']and r['expected']),reads=extra,extra_steps=int(len(r['actions'])>len(previous['actions'])))
        rows[name]=data
        summary[name]=counts
        print(name,counts['original'],counts['additional'])
    E['save'](out,'increase',dict(rows=rows),dict(by=summary))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
