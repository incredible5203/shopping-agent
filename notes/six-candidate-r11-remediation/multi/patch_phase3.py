"""Observed record-route repair, with immutable semantic and effect contracts."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def edit(s,a,b):
    assert s.count(a)==1,(a[:80],s.count(a));return s.replace(a,b)

p=ROOT/'implementations/multi_optimizer/agent.py';s=p.read_text()
s=edit(s,'    def call(self,action_spec,concrete,terminal=False):', '''    def repair_record_routes(self,spec,observation,source):
        """Repair missing paths from this actual read, never a valid false value."""
        if spec.get('role') not in {'search','detail','offer'} or not isinstance(observation,dict) or observation.get('error') is not None:return spec
        original=spec.get('records')
        if not isinstance(original,dict) or not original:return spec
        root=at(observation,original.get('rows',[]))
        roots=[root] if isinstance(root,dict) else root if isinstance(root,list) else []
        holes=[]
        if root is ABSENT:holes.append(('rows',))
        coordinates={'id','sku','title','price','unit','stock','attributes'}
        for field in coordinates:
            path=original.get(field)
            if isinstance(path,list) and roots and any(isinstance(row,dict) and at(row,path) is ABSENT for row in roots):holes.append((field,))
        nested=original.get('variants')
        if isinstance(nested,dict):
            children=[child for row in roots if isinstance(row,dict) for child in at(row,nested.get('rows'),[]) if isinstance(child,dict)] if roots and all(isinstance(at(row,nested.get('rows'),[]),list) for row in roots if isinstance(row,dict)) else []
            for field in coordinates:
                path=nested.get(field)
                if isinstance(path,list) and children and any(at(row,path) is ABSENT for row in children):holes.append(('variants',field))
        if not holes:return spec
        identity=canonical((spec['tool'],spec['role'],original,sorted(observation)))
        if not hasattr(self,'record_repairs'):self.record_repairs=set();self.record_extractions={}
        if identity in self.record_repairs:return spec
        self.record_repairs.add(identity)
        def verify(response):
            binding=response.get('record_binding',{})
            if binding.get('source')!=source or binding.get('tool')!=spec['tool'] or binding.get('role')!=spec['role']:raise ValueError('record binding source/operation mismatch')
            proposed=binding.get('records')
            if not isinstance(proposed,dict):raise ValueError('record binding requires actual paths')
            stripped=deepcopy(proposed);baseline=deepcopy(original)
            changed=False
            for route in holes:
                new=at(proposed,list(route));old=at(original,list(route))
                if new is ABSENT:raise ValueError('a record route was dropped')
                if new!=old:
                    if not isinstance(new,list) or any(type(x) not in (str,int) for x in new):raise ValueError('invalid observed record route')
                    changed=True
                put(stripped,list(route),old)
            if stripped!=baseline or not changed:raise ValueError('binding repair changed an independent schema coordinate')
            rows=at(observation,proposed.get('rows',[]));rows=[rows] if isinstance(rows,dict) else rows
            if not isinstance(rows,list) or not rows or not all(isinstance(row,dict) for row in rows):raise ValueError('repaired rows are not observed records')
            for route in holes:
                owner=at(proposed,list(route[:-1])) if len(route)>1 else proposed
                actual_rows=rows
                if route[0]=='variants':actual_rows=[c for row in rows for c in at(row,owner.get('rows'),[]) if isinstance(c,dict)]
                if not actual_rows:raise ValueError('no source records support this route')
                if route[-1]=='rows':continue
                for row in actual_rows:
                    value=at(row,owner[route[-1]])
                    field=route[-1]
                    if value is ABSENT or field in {'id','sku','title','unit'} and (type(value) not in (str,int) or value=='') or field=='price' and (number(value) is None or type(value) is bool) or field=='stock' and not (type(value) is bool or number(value) is not None and number(value)>=0) or field=='attributes' and not isinstance(value,dict):raise ValueError('observed coordinate has incompatible type')
            requested=at(spec.get('args',{}),spec.get('slots',{}).get('id'))
            if spec['role'] in {'detail','offer'} and requested is not ABSENT and any(str(at(row,proposed.get('id')))!=str(requested) for row in rows):raise ValueError('record binding changed the requested product identity')
            return proposed
        try:
            response=self.infer('relate',{'source':source,'observation':observation,'items':self.table.items,'predicates':self.table.predicates,'store_profile':self.table.profile(),'record_binding_request':{'tool':spec['tool'],'role':spec['role'],'records':original,'missing':[list(p) for p in holes]}},validator=verify)
            records=verify(response)
        except (ValueError,TypeError,KeyError):
            if self.model.pin or getattr(self,'terminal_cause',None) or set(self.model.OPENROUTER_CONTROLS)<=self.model.global_disabled:raise
            self.emit('record_binding_unresolved',role=spec['role'],source=source);return spec
        revised={**deepcopy(spec),'records':deepcopy(records)}
        for action in self.table.actions:
            if action['tool']==spec['tool'] and action['role']==spec['role'] and action.get('records')==original:action['records']=deepcopy(records)
        self.record_extractions[source]=response
        self.emit('record_binding_repaired',source=source,role=spec['role'],paths=[list(p) for p in holes])
        return revised

    def call(self,action_spec,concrete,terminal=False):''')
s=edit(s,"        seen=self.table.ingest({**action_spec,**concrete},result['observation'],str(self.step),self.step)", "        spec=self.repair_record_routes({**action_spec,**concrete},result['observation'],str(self.step))\n        action_spec={**action_spec,'records':spec.get('records',action_spec.get('records',{}))}\n        seen=self.table.ingest(spec,result['observation'],str(self.step),self.step)")
s=edit(s,"                interpreted=self.infer('relate',{'source':source,'observation':result['observation'],'items':self.table.items,'predicates':self.table.predicates,'store_profile':self.table.profile()})", "                interpreted=getattr(self,'record_extractions',{}).pop(source,None) or self.infer('relate',{'source':source,'observation':result['observation'],'items':self.table.items,'predicates':self.table.predicates,'store_profile':self.table.profile()})")
s=edit(s,"    def available_detail(self,key,item):\n        offer=self.table.offers[key]", "    def available_detail(self,key,item):\n        offer=self.table.offers[key]\n        if not hasattr(self,'detail_reads'):self.detail_reads={}\n        stamp=canonical((key,self.table.request_revision,self.table.offer_signature(offer)))\n        if self.detail_reads.get(stamp,0)>=2:\n            self.failed_details.add(key);self.emit('local_record_exhausted',role='detail');return False\n        self.detail_reads[stamp]=self.detail_reads.get(stamp,0)+1")
s=edit(s,'_RELATE += """ Optional availability:', '_RELATE += """ If record_binding_request is supplied, repair only its missing routes using the exact current observation. Include record_binding:{source:the supplied source,tool:the exact tool,role:the exact role,records:the entire original records map with only missing routes replaced}. Preserve every existing coordinate and semantic obligation; unknown data is not a missing path and cannot be filled. Include ordinary sourced listing meanings/values as usual. Optional availability:')
p.write_text(s)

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
needle="            interpretation=self.infer('relate',{'source':offer['source'],'observation':offer['raw'],'items':self.state.items,'predicates':self.state.rules,'store_profile':self.state.profile()})"
if needle in s:
    s=edit(s,needle,"            interpretation=getattr(self,'bound_extractions',{}).pop(offer['source'],None) or self.infer('relate',{'source':offer['source'],'observation':offer['raw'],'items':self.state.items,'predicates':self.state.rules,'store_profile':self.state.profile()})")
else:
    # Assert a stable explicit fallback rather than silently altering a new site.
    needle="            interpretation=self.infer('relate',{'source':offer['source'],'observation':offer['raw'],'items':self.state.items,'predicates':self.state.rules})"
    s=edit(s,needle,"            interpretation=getattr(self,'bound_extractions',{}).pop(offer['source'],None) or self.infer('relate',{'source':offer['source'],'observation':offer['raw'],'items':self.state.items,'predicates':self.state.rules})")
s=edit(s,"    def read(self,key,item):\n        action=", "    def read(self,key,item):\n        if not hasattr(self,'record_reads'):self.record_reads={}\n        stamp=stable((key,self.state.epoch,self.state.offers[key]['stamp']))\n        if self.record_reads.get(stamp,0)>=2:\n            self.state.read_failures.add(key);self.emit('local_record_exhausted',id_hash=hashlib.sha256(stable(key).encode()).hexdigest());return False\n        self.record_reads[stamp]=self.record_reads.get(stamp,0)+1\n        action=")
s=edit(s,'RELATE = """Interpret an actually opened listing', 'RELATE = """Interpret an actually opened listing')
s=edit(s,"REPLY = \"\"\"Interpret only the fresh actual shopper reply", "RELATE += ''' If record_binding_request is present, include record_binding:{source:exact supplied source,tool:exact tool,role:exact role,records:the full original records mapping with only genuinely missing paths replaced from this observed payload}. Do not reinterpret a present false/null value as a missing path, invent record values, alter other mappings or change source/product/variant scope. Supply normal grounded meanings/values too.'''\n\nREPLY = \"\"\"Interpret only the fresh actual shopper reply")
p.write_text(s)
