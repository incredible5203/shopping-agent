"""Observed record-route repair, with immutable semantic and effect contracts."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def edit(s,a,b):
    assert s.count(a)==1,(a[:80],s.count(a));return s.replace(a,b)

p=ROOT/'implementations/multi_optimizer/alternate.py';s=p.read_text()
s=edit(s,'    def call(self,action,concrete,terminal=False):', '''    def rebind_observed_records(self,action,raw,source):
        if action.get('role') not in ('search','detail','offer') or not isinstance(raw,dict) or raw.get('error') is not None:return action
        mapping=action.get('records')
        if not isinstance(mapping,dict) or not mapping:return action
        value=path_read(raw,mapping.get('rows',[]));rows=[value] if isinstance(value,dict) else value if isinstance(value,list) else []
        missing=[['rows']] if value is MISSING else []
        names=('id','sku','title','price','unit','stock','attributes')
        for field in names:
            if isinstance(mapping.get(field),list) and rows and any(isinstance(r,dict) and path_read(r,mapping[field]) is MISSING for r in rows):missing.append([field])
        variants=mapping.get('variants')
        if isinstance(variants,dict):
            records=[path_read(r,variants.get('rows'),[]) for r in rows if isinstance(r,dict)]
            child_rows=[c for group in records for c in group if isinstance(c,dict)] if all(isinstance(group,list) for group in records) else []
            for field in names:
                if isinstance(variants.get(field),list) and child_rows and any(path_read(r,variants[field]) is MISSING for r in child_rows):missing.append(['variants',field])
        if not missing:return action
        if not hasattr(self,'binding_attempts'):self.binding_attempts=set();self.bound_extractions={}
        identity=stable((action['tool'],action['role'],mapping,sorted(raw)))
        if identity in self.binding_attempts:return action
        self.binding_attempts.add(identity)
        def validate(output):
            proof=output.get('record_binding',{});proposed=proof.get('records')
            if proof.get('source')!=source or proof.get('tool')!=action['tool'] or proof.get('role')!=action['role'] or not isinstance(proposed,dict):raise ValueError('unbound observed record proposal')
            retained=deepcopy(proposed);changed=False
            for entry in missing:
                route=path_read(proposed,entry);prior=path_read(mapping,entry)
                if route is MISSING or not isinstance(route,list) or any(type(k) not in (str,int) for k in route):raise ValueError('unobserved record route')
                changed|=route!=prior;path_write(retained,entry,prior)
            if retained!=mapping or not changed:raise ValueError('record repair is not limited to missing paths')
            products=path_read(raw,proposed.get('rows',[]));products=[products] if isinstance(products,dict) else products
            if not isinstance(products,list) or not products or not all(isinstance(row,dict) for row in products):raise ValueError('record rows have no actual witness')
            for entry in missing:
                owner=proposed.get('variants') if entry[0]=='variants' else proposed
                actual=products
                if entry[0]=='variants':
                    groups=[path_read(r,owner.get('rows'),[]) for r in products]
                    if not all(isinstance(g,list) for g in groups):raise ValueError('variant rows are not observed')
                    actual=[r for g in groups for r in g if isinstance(r,dict)]
                if not actual:raise ValueError('empty record repair witness')
                field=entry[-1]
                if field=='rows':continue
                for row in actual:
                    v=path_read(row,owner[field])
                    good=v is not MISSING
                    if field in ('id','sku','title','unit'):good&=type(v) in (str,int) and v!=''
                    if field=='price':good&=type(v) is not bool and dec(v) is not None
                    if field=='stock':good&=type(v) is bool or dec(v) is not None and dec(v)>=0
                    if field=='attributes':good&=isinstance(v,dict)
                    if not good:raise ValueError('source record coordinate type mismatch')
            expected=path_read(action.get('args',{}),action.get('slots',{}).get('id'))
            if action['role'] in ('detail','offer') and expected is not MISSING and any(str(path_read(p,proposed.get('id')))!=str(expected) for p in products):raise ValueError('source record identity changed')
            return proposed
        try:
            output=self.infer('relate',{'source':source,'observation':raw,'items':self.state.items,'predicates':self.state.rules,'record_binding_request':{'tool':action['tool'],'role':action['role'],'records':mapping,'missing':missing}},validator=validate)
            accepted=validate(output)
        except (ValueError,TypeError,KeyError):
            if self.policy.pin or getattr(self,'route_stop',None) or set(self.policy.OPENROUTER_CONTROLS)<=self.policy.disabled:raise
            self.emit('record_routes_unresolved',source=source,role=action['role']);return action
        for native in self.state.actions:
            if native['role']==action['role'] and native['tool']==action['tool'] and native.get('records')==mapping:native['records']=deepcopy(accepted)
        self.bound_extractions[source]=output
        self.emit('record_routes_repaired',source=source,role=action['role'],paths=missing)
        return {**deepcopy(action),'records':deepcopy(accepted)}

    def call(self,action,concrete,terminal=False):''')
s=edit(s,"self.messages+=effect=='message';spec={**deepcopy(action),**concrete};seen=self.state.ingest(spec,accepted['observation'],self.step)", "self.messages+=effect=='message';spec=self.rebind_observed_records({**deepcopy(action),**concrete},accepted['observation'],str(self.step));seen=self.state.ingest(spec,accepted['observation'],self.step)")
s=edit(s,"        interpretation=self.infer('relate',", "        interpretation=self.infer('relate',") if "        interpretation=self.infer('relate'," in s else s
# The normal extraction call is kept native; an actual route-repair extraction
# can supply its current source proof without a second dispatch.
needle="        try:interpretation=self.infer('relate',{'source':offer['source'],'observation':offer['raw'],'items':self.state.items,'predicates':self.state.rules,'store_profile':self.state.profile()},validator=relation_object)"
s=edit(s,needle,"        try:interpretation=getattr(self,'bound_extractions',{}).pop(offer['source'],None) or self.infer('relate',{'source':offer['source'],'observation':offer['raw'],'items':self.state.items,'predicates':self.state.rules,'store_profile':self.state.profile()},validator=relation_object)")
s=edit(s,"    def read(self,key,item):\n        action=", "    def read(self,key,item):\n        if not hasattr(self,'record_reads'):self.record_reads={}\n        stamp=stable((key,self.state.epoch,self.state.offers[key]['stamp']))\n        if self.record_reads.get(stamp,0)>=2:\n            self.state.read_failures.add(key);self.emit('local_record_exhausted',id_hash=hashlib.sha256(stable(key).encode()).hexdigest());return False\n        self.record_reads[stamp]=self.record_reads.get(stamp,0)+1\n        action=")
s=edit(s,'RELATE = """Interpret an actually opened listing', 'RELATE = """Interpret an actually opened listing')
s=edit(s,"REPLY = \"\"\"Interpret only the fresh actual shopper reply", "RELATE += ''' If record_binding_request is present, include record_binding:{source:exact supplied source,tool:exact tool,role:exact role,records:the full original records mapping with only genuinely missing paths replaced from this observed payload}. Do not reinterpret a present false/null value as a missing path, invent record values, alter other mappings or change source/product/variant scope. Supply normal grounded meanings/values too.'''\n\nREPLY = \"\"\"Interpret only the fresh actual shopper reply")
p.write_text(s)
