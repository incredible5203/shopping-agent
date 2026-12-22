"""Generate disposable permission hypotheses. Never install, submit or charge."""
from pathlib import Path
import runpy,sys,json,ast,re
K=Path(__file__).resolve().parent
B=K.parent/'v112-build'
F=B.parents[1]
I=runpy.run_path(str(B/'implement-Codex.py'))
sha,read=I['sha'],I['read']
def patch(source,old,new):
    assert source.count(old)==1,old
    return source.replace(old,new)
def variants():
    s=(F/'agent_v112.py').read_text()
    assert sha(s.encode())==I['PIN']
    yield 'base110',(F/'agent_v110.py').read_text()
    yield 'base',s
    a=patch(s,'self.opening_block(True)and self.opening_block(False)','self.opening_block(True)')
    yield 'stop',a
    m="self.opening_block(True):\n            self.edit_hold='Shopping cancelled'"
    b=patch(a,m,m+"if self.opening_block(False)else 'Cart edits withheld'")
    yield 'pause',b
    start="if self.cart_touched and self.cart_seen_at<self.cart_at and self.role('cart_view')and self.left()>self.limits.cart_view_keep and not self.rushed():\n            faults=[]"
    check="self.opening_block(True)and not self.current_view()and list(self.roles.values()).count(self.role('cart_view'))==1"
    def view(t,extra,mark):
        return patch(t,start,start.replace('if self.cart_touched','if (self.cart_touched').replace(" and self.role('cart_view')"," or "+extra+")and self.role('cart_view')").replace('faults=[]',mark+'faults=[]'))
    yield 'read',view(b,check,'')
    bounded=view(b,"self.cart_at<0 and not _ga(self,'initial_read',0)and "+check+" and not self.opening_block(False)","self.initial_read=True;")
    yield 'bounded',bounded
    veto="and tp and ask and not(ev or self.process)and lim and fm(r'(?:please )?(?:use|select|choose|pick|switch to) the"
    def wait(t):return patch(t,veto,veto.replace('and lim and','and'))
    yield 'wait',wait(s)
    yield 'scope',patch(s,veto,veto.replace('and lim and',"and(lim or _ga(self,'swap_at',None))and"))
    yield 'both',wait(bounded)
    def compact(t):
        names={'UNPROVEN':'Conditional payment not verified','WITHHELD':'Payment withheld'}
        src=t
        for key,value in names.items():
            assert key not in src and src.count(repr(value))=={'UNPROVEN':5,'WITHHELD':9}[key]
            src=src.replace(repr(value),key).replace('return'+key,'return '+key).replace(key+'and',key+' and').replace(key+'or',key+' or')
        class Undo(ast.NodeTransformer):
            def visit_Name(self,n):
                return ast.Constant(names[n.id])if n.id in names else n
        assert ast.dump(Undo().visit(ast.parse(src)))==ast.dump(ast.parse(t))
        return patch(src,"REFRESH_VETO=",''.join(k+'='+repr(v)+';'for k,v in names.items())+"REFRESH_VETO=")
    yield 'compact',compact(s)
    def exact(t):
        old="        self.check_payment_scope(lines)\n        for ident,qty in lines.items():"
        return patch(t,old,"        if self.opening_block(True)and not(self.current_view()and self.quote_lines(self.role('cart_view'),self.cart_view,lines,False)):return REFRESH_VETO\n"+old)
    yield 'check',exact(s)
    yield 'selected',exact(compact(bounded))
def main(q):
    (q/'arms').mkdir(parents=True,exist_ok=True)
    table={}
    for arm,src in variants():
        data=src.encode()
        compile(src,'agent.py','exec')
        table[arm]=dict(sha256=sha(data),bytes=len(data),room=899999-len(data))
        print(arm,len(data),flush=True)
        (q/f'arms/{arm}.py').write_bytes(data)
    for name in ('stop','pause','read'):
        assert table[name]==read(K.parent/'v112-plan/authority-Codex.json')['programs']['selected-'+('only'if name=='stop'else name)]
    (q/'meta.json').write_text(json.dumps(table,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
