"""Disposable quantity and edit-authority interventions. No installation."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json,ast,symtable
J=Path(__file__).resolve().parent
H=J.parent/'v96-build'
F=H.parent.parent
I=runpy.run_path(str(H/'implement-Codex.py'))
R=runpy.run_path(str(J.parent/'v96-plan/decision-Codex.py'))
R=dict(R,Q=R,doc=I['read'](J.parent/'v96-plan/decision-Codex.json'))
sha,read=I['sha'],I['read']
def meta(s):
    raw=s.encode()
    return dict(bytes=len(raw),room=899999-len(raw),sha256=sha(raw))
def once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
@lru_cache(None)
def original():
    raw=(F/'agent_v96.py').read_bytes()
    assert sha(raw)==I['PIN']
    return raw.decode()
def compact(base):
    assert '_ga' not in set(n.id for n in ast.walk(ast.parse(base))if isinstance(n,ast.Name))
    scopes=[symtable.symtable(base,'frozen.py','exec')]
    for scope in scopes:
        scopes.extend(scope.get_children())
        for name in ('getattr','_ga'):
            if name in scope.get_identifiers():
                symbol=scope.lookup(name)
                assert name=='getattr' and symbol.is_global() and not symbol.is_assigned() and not symbol.is_imported()
    mark='_ia=isinstance\n'
    s=once(base.replace('getattr(','_ga('),mark,mark+'_ga=getattr\n')
    assert s.replace('_ga=getattr\n','').replace('_ga(','getattr(')==base
    t=ast.parse(s)
    t.body.remove(next(n for n in t.body if isinstance(n,ast.Assign)and ast.unparse(n)=='_ga = getattr'))
    hits=0
    for n in ast.walk(t):
        if isinstance(n,ast.Name) and n.id=='_ga':
            assert isinstance(n.ctx,ast.Load)
            n.id='getattr'
            hits+=1
    assert hits==98 and ast.dump(t)==ast.dump(ast.parse(base))
    return s
@lru_cache(None)
def small():return compact(original())
arms=('base96','compact','ledger','clear','unverified','separate','skip','guarded')
def source(arm):
    assert arm in arms
    if arm=='base96':return original()
    s=small()
    if arm=='compact':return s
    if arm in ('guarded','skip'):
        field="self.pending_write" if arm=='skip'else "_ga(self,'count_lock',0)"
        spot='if whole and len(self.cart_ids())>=2 and not('
        s=once(s,spot,spot+field+' and self.checkout_quote_pending and not(self.checkout_pending or self.process or self.order_events or self.choice_due()))and not(')
        if arm=='skip':return s
    if arm=='unverified':
        spot='            if result is None:\n                if held and(write or session'
        return once(s,spot,"""            if result is None:
                if not write and self.pending_write:
                    self.cart_lines=held.copy()
                    self.pending_write=False
                if held and(write or session""")
    # Keep quote_lines pure. Only a fresh full read may return evidence without an amount.
    s=once(s,'def quote_lines(self,name,body,held,write):','def quote_lines(self,name,body,held,write,observe=False):')
    s=once(s,"            if not ids:\n                ids=[self.ident(line,True)]","            if not ids:\n                observe=False\n                ids=[self.ident(line,True)]")
    s=once(s,"            elif self.unit_counts(line)!=[held[ident]]:\n                return","            elif self.unit_counts(line)!=[held[ident]]:\n                return\n            else:observe=False")
    s=once(s,'        if total is None:return\n        return records,total,context',
      '        if total is None:return False if observe and self.cart_charges(body)else None\n        return records,total,context')
    spot='            result=self.quote_lines(tool,body,held,write)\n            session=self.checkout_quote_start is not None'
    field="" if arm=='ledger'else "                    self.pending_write=False\n"
    if arm in ('separate','guarded'):
        field+="                    self.count_lock=True\n"
        s=once(s,"if name==self.role('cart')and self.pending_write:","if name==self.role('cart')and(self.pending_write or _ga(self,'count_lock',0)):")
        s=once(s,'            if self.pending_write and exact_quote:',"            if exact_quote:self.count_lock=False\n            if self.pending_write and exact_quote:")
    s=once(s,spot,"""            session=self.checkout_quote_start is not None
            result=self.quote_lines(tool,body,held,write,session and not write and self.pending_write and self.step>self.cart_at==self.checkout_quote_start[0])
            if result is False:
                if all(type(n)is int and n>0 for n in held.values()):
                    self.cart_lines=held.copy()
"""+field+"""                result=None""")
    compile(s,'scratch.py','exec')
    return s
def prepare(q):
    folder=q/'arms'
    folder.mkdir(exist_ok=True,parents=True)
    records={}
    for arm in arms:
        s=source(arm)
        (folder/(arm+'.py')).write_text(s)
        records[arm]=meta(s)
        print(arm,records[arm],flush=True)
    return records
if __name__=='__main__':
    records=prepare(Path(sys.argv[1]))
    (J/'programs-Codex.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
