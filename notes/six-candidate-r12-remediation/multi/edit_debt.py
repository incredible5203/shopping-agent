from pathlib import Path
for name in ['agent','alternate']:
 p=Path('implementations/multi_optimizer')/(name+'.py');s=p.read_text();m=name=='agent'
 if m:
  old="    if query.count(quote)!=1 or len(operands)!=len(all_operands):return None"
  new="""    owned=[]
    normalized_query=monetary_source_form(query,unit,grouping=True)
    for row in contract.get('money_bounds',[]):
        if row.get('unit')==unit and verified_money_relation(row.get('quote'),unit):
            literal=monetary_source_form(row['quote'],unit,grouping=True)
            if normalized_query.count(literal)==1:
                start=normalized_query.index(literal);owned.append((start,start+len(literal)))
    unowned=[term for term in all_operands if not any(a<=term.start() and term.end()<=b for a,b in owned)]
    if query.count(quote)!=1 or len(operands)!=len(unowned):return None"""
  s=s.replace(old,new,1).replace("'single_operand':len(operands)==1 and len(all_operands)==1}","'single_operand':len(operands)==1 and len(unowned)==1}",1)
 else:
  s=s.replace("transport.issubset({'sent','questions_remaining','from'})", "transport.issubset({'sent','questions_remaining','from','error'})",1)
  s=s.replace("checks={'sent':lambda", "checks={'error':lambda x:x is None,'sent':lambda",1)
  old="                if self.request.count(literal)!=1 or count!=len(operands):raise ValueError('partial monetary source omits another operand')"
  new="""                request_spelling=monetary_spelling(self.request,currency,True)
                covered=[]
                for interval in self.money_bounds:
                    if interval['unit']==currency:
                        phrase=monetary_spelling(interval['quote'],currency,True)
                        if request_spelling.count(phrase)==1:
                            start=request_spelling.index(phrase);covered.append((start,start+len(phrase)))
                count=sum(not any(a<=term.start() and term.end()<=b for a,b in covered) for term in re.finditer(r'(?<![\\w.])([0-9]+(?:\\.[0-9]+)?)\\s+'+re.escape(currency)+r'(?!\\w)',request_spelling))
                if self.request.count(literal)!=1 or count!=len(operands):raise ValueError('partial monetary source omits another operand')"""
  s=s.replace(old,new,1)
  s=s.replace("self.state.read_failures.add(key);self.emit('local_record_exhausted'", "self.state.read_failures.add(key)\n            if not hasattr(self,'read_failure_versions'):self.read_failure_versions={}\n            self.read_failure_versions[key]=(record['stamp'],self.state.epoch,self.state.revision)\n            self.emit('local_record_exhausted'",1)
  # record is defined after this early limit guard in old read(); move its
  # existing local assignment up, keeping its own marker/state semantics.
  s=s.replace("        if incomplete and self.record_reads.get(stamp,0)>=2:","        if incomplete and self.record_reads.get(stamp,0)>=2:",1)
  needle="            current=(self.step,self.inferences,self.state.epoch)"
  extra="""            for failed,version in list(getattr(self,'read_failure_versions',{}).items()):
                record=self.state.offers.get(failed)
                if record and version!=(record['stamp'],self.state.epoch,self.state.revision):self.state.read_failures.discard(failed)
"""
  s=s.replace(needle,extra+needle,1)
 p.write_text(s)
