"""Add an opt-in complete quote for a no-edit opening. Reject explicit pagination and account for unpriced lines."""
from pathlib import Path
import runpy,sys,json,ast
K=Path(__file__).resolve().parent
T=runpy.run_path(str(K/'trials-Codex.py'))
A=runpy.run_path(str(K/'partial-Codex.py'))
sha,patch=T['sha'],T['patch']
def compact(s):
    names={'NOPAY':'Payment refused','HALT':'Shopping cancelled'}
    src=s
    for key,value in names.items():
        assert key not in src
        src=src.replace(repr(value),key).replace(key+'or',key+' or').replace(key+'if',key+' if')
    class Undo(ast.NodeTransformer):
        def visit_Name(self,n):
            return ast.Constant(names[n.id])if n.id in names else n
    assert ast.dump(Undo().visit(ast.parse(src)))==ast.dump(ast.parse(s))
    return patch(src,'REFRESH_VETO=', ''.join(k+'='+repr(v)+';'for k,v in names.items())+'REFRESH_VETO=')
def full(s):
    src=compact(s)
    src=patch(src,"self.cart_view,lines,False)):return REFRESH_VETO","self.cart_view,lines,False,priced=True)):return REFRESH_VETO")
    src=patch(src,'def quote_lines(self,name,body,held,write,observe=False):','def quote_lines(self,name,body,held,write,observe=False,priced=False):')
    src=patch(src,'if not held or not _b(body,dict)or _cart_refused(body):','if not held or not _b(body,dict)or _cart_refused(body)or priced and body.get("has_more"):')
    pos='            price,unit=self.transaction_price(line,context,description)'
    src=patch(src,pos,pos+'\n            if priced and price is None and unit!="!":price,unit=self.line_payment(ident,held,False)')
    src=patch(src,"if unit=='!'or(price is None and write):return","if unit=='!'or(price is None and(write or priced)):return")
    return src
def main(q,d):
    meta=json.loads((q/'meta.json').read_bytes())
    (d/'arms').mkdir(parents=True,exist_ok=True)
    data={}
    for name in ('base110','base','compact','bounded','selected'):
        src=(q/f'arms/{name}.py').read_text()
        assert sha(src.encode())==meta[name]['sha256']
        data[name if name!='selected'else 'loose']=src
    data['compact']=compact(data['compact'])
    data['strict']=patch(data['loose'],"self.cart_view,lines,False)):return REFRESH_VETO","self.cart_view,lines,True)):return REFRESH_VETO")
    data['mapped']=full(data['loose'])
    data['selected']=patch(data['mapped'],'price,unit=self.line_payment(ident,held,False)','price,unit=self.transaction_price(self.row(ident),context)')
    result={}
    for name,src in data.items():
        b=src.encode()
        compile(src,'agent.py','exec')
        result[name]=dict(bytes=len(b),room=899999-len(b),sha256=sha(b))
        print(name,len(b),flush=True)
        (d/f'arms/{name}.py').write_bytes(b)
    (d/'meta.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
