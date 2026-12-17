"""Transform the approval and inventory gates on the fork_3 v13 source."""


def apply(s: str) -> str:
    def replace(old, new):
        nonlocal s
        assert s.count(old) == 1, old
        s = s.replace(old, new)

    methods = r'''    def stock_steps(self):
        return [p['step'].lower() for p in self.process if p['when']=='order' and not p['messages'] and re.search(r'(?i)\b(stock|availability|available|inventory)\b',p['step'])]

    def read_stock(self,name,args,seen,replay):
        doc = next((str(t['function'].get('description','')) for t in self.tools if t['function']['name']==name),'')
        doc = _words(name+' '+doc.split('.')[0])
        if not re.search(r'\b(stock|inventory|available|availability)\b',doc):
            return
        stale = re.search(r'\b(no|not|never|cached|stale|historic\w*|preview|prior|sample|estimated)\b',doc)
        units = 'units' in doc and not re.search(r'\b(cases?|packs?|boxes|reserved|backorders?)\b',doc)
        rows = seen.get('lines') if isinstance(seen,dict) and set(seen)=={'lines'} else [seen]
        checks = self.__dict__.setdefault('inventory_reads',{})
        for i,n in self.cart_lines.items():
            batch = not args and 'cart' in doc
            if not batch and i not in args.values() and not (isinstance(seen,dict) and i in seen.values()):
                continue
            checks[i] = None
            if not batch and i not in args.values():
                continue
            if stale or replay or not isinstance(rows,list):
                continue
            variant = self.rows.get(i,{}).get('variant')
            valid = []
            for r in rows:
                if not isinstance(r,dict):
                    continue
                ids = [k for k in r if re.search(ID_FIELD,k,re.I) and r[k]==i]
                keys = [k for k in r if _words(k) in ('available','stock','in stock','units','units available')]
                if len(ids)!=1 or len(keys)!=1 or set(r)-set(ids+keys)-{'variant','quantity'} or _dump(r.get('variant'))!=_dump(variant):
                    continue
                if not batch and args!={k:v for k,v in r.items() if k in args and k in ids+['variant','quantity']}:
                    continue
                v = r[keys[0]]
                valid.append(type(r.get('quantity',n)) is int and r.get('quantity',n)==n and (v is True and n==1 or type(v) is int and v>=n and units))
            if valid==[True]:
                checks[i] = self.step,self.cart_at,self.version,self.terms(self.__dict__.get('proposed_order',{})),name,args,seen

    def stock_ready(self):
        for text in self.stock_steps():
            at = (self.__dict__.get('offer_proof') or (0,0))[1]
            phase = re.search(r'\b(before|after|prior to|following|once) (?:(?:you|my|the|i|me|have|for|your|explicit) ){0,4}(?:ask|approv|permission|consent|obtain|seek|receiv|confirm|authori|go ahead)',text)
            for i in self.cart_lines:
                record = self.__dict__.get('inventory_reads',{}).get(i)
                if not record or record[1:4]!=(self.cart_at,self.version,self.terms(self.proposed_order)):
                    return False
                if phase and (not at or not self.turn or self.turn[0]!=at or (record[0]<at)!=(phase[1] in ('before','prior to'))):
                    return False
        return True

'''
    replace("    def approval_matches(self,args):", methods + "    def approval_matches(self,args):")
    replace("            data = _store_call(self, _env, name, args)\n            if data is not None:",
            """            if ordering and not self.stock_ready():
                return
            data = _store_call(self, _env, name, args)
            if data is not None:
                raw = data['observation']""")
    replace("                self.fresh_evidence(name, seen)", """                self.fresh_evidence(name, seen)
                if self.cart_lines and self.stock_steps():
                    self.read_stock(name,args,raw,data.get('replayed'))""")
    replace("for k, p in enumerate(steps) if re.search(APPROVAL_STEP, p['step'], re.I)",
            "for k, p in enumerate(steps) if re.search(APPROVAL_STEP, p['step'], re.I) and p['step'].lower() not in self.stock_steps()")
    replace("                        self.approved_sig = self.offer_proof[2]",
            """                        self.approved_sig = self.offer_proof[2]
                    if stage=='order' and (proved or not self.approval_due()) and not self.stock_ready():
                        self.stock_hold = self.step,self.version
                        return False,''""")
    replace("        if not steps or self.finished or (not self.gate_due(stage)", """        if stage=='order' and not duty and self.__dict__.get('stock_hold')==(self.step,self.version):
            return False,''
        if not steps or self.finished or (not self.gate_due(stage)""")
    # Share the actual transcript check across the purchase and decline branches.
    # An incomplete duty report can withhold an order without proving no consent.
    start = s.index("        after = int(self.__dict__.get('hold_line')",s.index('    def approval_proof('))
    end = s.index('        return all((asks[-1] in ',start)
    tail = s.index('\n',end)
    decision = s[end:tail].replace('return all((asks[-1]', 'return bool(last) and all((last')
    s = (s[:start] + "        last = self.proposal_consent(proof)\n" + decision +
         "\n\n    def proposal_consent(self, proof):\n" + s[start:end] + '        return asks[-1]' + s[tail:])
    replace("                return not self.__dict__.get('approved_sig')",
            """                if self.stock_steps() and self.__dict__.get('offer_proof'):
                    return not self.proposal_consent({k for k,t in enumerate(self.done_steps,1) if t>self.cart_at})
                return not self.__dict__.get('approved_sig')""")
    return s
