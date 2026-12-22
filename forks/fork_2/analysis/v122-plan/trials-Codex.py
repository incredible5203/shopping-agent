"""Build isolated, reversible alternatives from the checked train source. Never write an agent into the fork."""
from pathlib import Path
from hashlib import sha256
import sys,ast,json
K=Path(__file__).resolve().parent
PIN='091ab1a6429f1547193fc89ce71410ae1324acb3e44bee43b8fde90cef96a4fd'
def sha(b):return sha256(b).hexdigest()
rules=[
('    def needs_now(',9,'{need for _,need in self.needs_now()}','self.live_set()','    def live_set(self):return {need for _,need in self.needs_now()}'),
('class _Hunt:',4,'[m for m in item.musts+item.told if m not in item.dropped]','item.active()','    def active(self):return [m for m in self.musts+self.told if m not in self.dropped]'),
('    def records_in(',9,'[i for i,_ in self.records_in(seen)]','self.seen_ids(seen)','    def seen_ids(self,seen):return [i for i,_ in self.records_in(seen)]'),
('    def records_in(',7,'self.records_in(self.read_calls.get(mark))','self.stored_rows(mark)','    def stored_rows(self,mark):return self.records_in(self.read_calls.get(mark))'),
('    def opening_block(',5,"' '.join(self.request.lower().split()).rstrip('.!')",'self.clean_request()', "    def clean_request(self):return ' '.join(self.request.lower().split()).rstrip('.!')")]
def share(source):
    s=source
    for where,count,old,new,method in rules:
        assert s.count(where)==1 and s.count(old)==count and new not in s
        s=s.replace(old,new).replace(where,method+'\n'+where)
    back=s
    for _,count,old,new,method in reversed(rules):
        back=back.replace(method+'\n','')
        assert back.count(new)==count
        back=back.replace(new,old)
    assert back==source and ast.dump(ast.parse(source))==ast.dump(ast.parse(back))
    return s
def restore(s):
    old="and not(brief.get('lookups')or brief.get('wishes')):"
    assert s.count(old)==1
    return s.replace(old,"and not brief.get('lookups'):")
def guard(s,read=False):
    key='        decision=self.ending_action(name,args)\n        if decision in'
    assert s.count(key)==1
    added="""        if name and name==self.role('cart')and _n(self.items)==1 and list(self.roles.values()).count(name)==1:
            for i,off in self.cart_moves(name,args):
                if not off and i not in self.cart_lines and i in self.full and any(m in self.request and _f(r'[a-z]+: [a-z]+',m,_i)and self.review_requirement(i,1,m,{},0)[STA]==CONFIRMED for m in self.items[0].active()):
                    self.edit_hold=CART_VETO
                    return
"""
    if read:
        added=added.replace('                if not off',"""                if not off and i not in self.cart_lines and i not in self.full and self.needs_now()and self.left()>3:
                    self.fill_facts([i],3)
                if not off""")
    return s.replace(key,added+key)
def build(base,out):
    assert sha(base.read_bytes())==PIN
    s=base.read_text()
    b=share(s)
    variants=dict(base=s,share=b,restore=restore(s),guard=guard(b),joined=guard(restore(b)),read=guard(restore(b),True))
    (out/'arms').mkdir(parents=True,exist_ok=True)
    records={}
    for name,v in variants.items():
        data=v.encode()
        compile(data,name,'exec')
        (out/'arms'/(name+'.py')).write_bytes(data)
        records[name]=dict(bytes=len(data),room=899999-len(data),sha256=sha(data))
        print(name,len(data))
    (out/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
