from pathlib import Path
for name in ['agent','alternate']:
 p=Path('implementations/multi_optimizer')/(name+'.py');s=p.read_text();m=name=='agent'
 if m:
  old="    content=message.get('content') if isinstance(message,dict) else None\n    if not isinstance(content,str):return body"
  new="""    if isinstance(choices,list) and choices and isinstance(choices[0],dict) and not isinstance(message,dict):
        projected=deepcopy(body);projected['choices'][0]['message']={'content':''}
        return projected
    content=message.get('content') if isinstance(message,dict) else None
    if not isinstance(content,str):return body"""
  s=s.replace(old,new,1)
  s=s.replace("metadata-{'sent','questions_remaining','from'}", "metadata-{'sent','questions_remaining','from','error'}",1)
  s=s.replace("    if 'sent' in value and value['sent'] is not True:return value", "    if 'error' in value and value['error'] is not None:return value\n    if 'sent' in value and value['sent'] is not True:return value",1)
  cls='CandidateTable';method='    def profile(self):'
  helper='''    def justified_purchase(self,action,concrete,lines):
        """Fill only an actual structured reason interface with viewed facts."""
        schema=self.tools[action['tool']].get('parameters',{});properties=schema.get('properties',{})
        reason=properties.get('justification')
        requested=bool(re.search(r'\\b(?:reason|explain|justif\\w*|rationale)\\b',self.query,re.I))
        required='justification' in schema.get('required',[])
        if not isinstance(reason,dict) or not (requested or required):return concrete
        claims=[];claim_schema=reason.get('properties',{}).get('claims',{}).get('items',{})
        allowed=claim_schema.get('properties',{}).get('field',{}).get('enum')
        for line in lines:
            offer=self.offers[(str(line['id']),str(line.get('sku','')))]
            if not offer.opened:return None
            for field,value in offer.values.items():
                if allowed is not None and field not in allowed:continue
                if type(value) not in (str,int,float,bool) or not quoted(str(value),offer.raw):continue
                claims.append({'field':field,'value':str(value),'evidence':str(value)})
        justification={'claims':claims}
        if not schema_valid(justification,reason):return None
        result=deepcopy(concrete) if concrete else {'tool':action['tool'],'args':deepcopy(action.get('args',{}))}
        result['args']['justification']=justification
        return result if self.valid_action(result) else None

'''
  s=s.replace(method,helper+method,1)
  s=s.replace("concrete=self.table.instantiate(purchase,lines=lines)\n                if not concrete:","concrete=self.table.instantiate(purchase,lines=lines)\n                if concrete:concrete=self.table.justified_purchase(purchase,concrete,lines)\n                if not concrete:",1)
 else:
  old="    content=msg.get('content') if isinstance(msg,dict) else None"
  new="""    if not isinstance(msg,dict):
        result=deepcopy(envelope);result['choices'][0]['message']={'content':''}
        return result
    content=msg.get('content')"""
  s=s.replace(old,new,1)
  # Native transport metadata field spelling.
  s=s.replace("extra-{'sent','questions_remaining','from'}", "extra-{'sent','questions_remaining','from','error'}",1)
  s=s.replace("    if 'sent' in raw and raw['sent'] is not True:return raw", "    if 'error' in raw and raw['error'] is not None:return raw\n    if 'sent' in raw and raw['sent'] is not True:return raw",1)
  method='    def signature(self,lines):'
  helper='''    def purchase_reason(self,action,selection,concrete):
        shape=self.tools[action['tool']].get('parameters',{});slot=shape.get('properties',{}).get('justification')
        needed='justification' in shape.get('required',[]) or re.search(r'\\b(?:reason|explain|justif\\w*|rationale)\\b',self.request,re.I)
        if not isinstance(slot,dict) or not needed:return concrete
        rows=[];entry=slot.get('properties',{}).get('claims',{}).get('items',{})
        fields=entry.get('properties',{}).get('field',{}).get('enum')
        for selected in selection:
            record=self.offers[(str(selected['id']),str(selected.get('sku','')))]
            if not record['ready']:return None
            for name,value in record['fields'].items():
                if fields is not None and name not in fields:continue
                if type(value) in (str,int,float,bool) and in_source(str(value),record['raw']):rows.append({'field':name,'value':str(value),'evidence':str(value)})
        value={'claims':rows}
        if not argument_ok(value,slot):return None
        bound=deepcopy(concrete) if concrete else {'tool':action['tool'],'args':deepcopy(action.get('args',{}))}
        bound['args']['justification']=value
        return bound if self.valid(bound) else None

'''
  s=s.replace(method,helper+method,1)
  s=s.replace("action=self.state.action('purchase');concrete=self.state.concrete(action,lines=lines)\n                context=", "action=self.state.action('purchase');concrete=self.state.concrete(action,lines=lines)\n                if concrete:concrete=self.state.purchase_reason(action,lines,concrete)\n                context=",1)
 p.write_text(s)
