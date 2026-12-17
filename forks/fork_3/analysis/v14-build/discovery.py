"""Preserve search scope and use bounded idle reads. Independent of quote and stock-duty changes."""

PAGES = r'''    def record_page(self,name,args,seen,replay):
        prior=self.__dict__.pop('catalog_progress',None)
        self.complete_offers=set()
        if replay or not isinstance(seen,dict) or _failed(seen) or len(self.items)!=1 or any(seen.get(k) for k in ('stale','partial','truncated')):
            return
        page,pages,count=(seen.get(k) for k in ('page','total_pages','total'))
        if not all(type(v) is int for v in (page,pages,count)) or not 1<=page<=pages<=count or seen.get('has_more') is not (page<pages):
            return
        keys=[k for k,v in args.items() if _words(k) in ('page','page number') and type(v) is int and v==page]
        if len(keys)!=1:
            return
        key=keys[0]
        fixed={k:v for k,v in args.items() if k!=key}
        tag=_dump([name,key,fixed,pages,count,{k:v for k,v in seen.items() if re.search('revision|snapshot|version',k,re.I)}])
        if page>1 and (not prior or prior[0]!=tag or prior[1]!=page-1):
            return
        old=set() if page==1 else prior[2]
        ids=[i for i,_ in self.records_in(seen)]
        if not ids or len(ids)!=len(set(ids)) or old.intersection(ids):
            return
        all_ids=old.union(ids)
        if len(all_ids)>count or (len(all_ids)==count)!=(page==pages):
            return
        self.catalog_progress=tag,page,all_ids,ids,(dict(args,**{key:page+1}) if page<pages else None)
        if page==pages:
            item=self.items[0]
            terms=[_roots(v) for v in (item.name,item.shelf) if v]
            doc=next((_words(t['function'].get('description','')) for t in self.tools if t['function']['name']==name),'')
            for k,v in list(fixed.items()):
                field=_words(k)
                if field in ('sort','sort by','order by') and isinstance(v,str) and re.fullmatch(r'[a-z ]+',v.lower()):
                    del fixed[k]
                elif v is True and field.startswith('include '):
                    doc,n=re.subn(r'\bwhen '+re.escape(field)+r' is false,? [a-z ]+? excluded from all results and totals true covers the entire store\b','',doc)
                    if n==1:
                        del fixed[k]
                elif v is False and field.endswith(' only'):
                    doc,n=re.subn(r'\bwhen '+re.escape(field)+r' is true return only [a-z ]+? matches(?: all counts refer to the current filter)?\b','',doc)
                    if n==1:
                        del fixed[k]
            extent=re.match(r'(?:list|browse|show|return|search|enumerate) (?:all|every) ([a-z ]+?)(?: by page| one based| page |$)',doc)
            if extent and _roots(extent[1]) in terms and not re.search(r'\b(?:only|match\w*|filter\w*|exclud\w*|sponsored|promoted|featured|limit\w*)\b',doc) and all(isinstance(v,str) and _roots(v) in terms for v in fixed.values()):
                self.complete_offers=all_ids

    def exhausted(self):
        ids=self.__dict__.get('complete_offers')
        if not ids or set(self.rows)!=ids or self.incidents:
            return False
        for i in ids:
            row=self.full.get(i) or {}
            key=self.stock_key if self.stock_key in row else 'stock'
            v=row.get(key)
            if row.get('stale') or row.get('partial') or not (v is False or type(v) in (float,int) and v==0 or isinstance(v,str) and re.fullmatch(STOCK_OUT,v.strip(),re.I)):
                return False
        return True

'''

READS = r'''    def exhausted_reads(self):
        return bool(self.rows and set(self.full)==set(self.rows) and all((self.full[i] or {}).get('stock')==0 for i in self.rows))

    def continue_catalog(self):
        if not self.__dict__.get('catalog_progress') or self.__dict__.get('resumed_search') or self.cart_touched or self.cart_ids() or self.veto() or self.incidents or self.msg_used or self.buys or self.gate_due('end') or self.gate_due('choose') or self.no_credit or self.broke or self.finished:
            return ''
        if self.brief.get('pick') in ('cheapest','least','most') or len(self.items)!=1 or re.search(r'(?i)\b(?:if|when) (?:you )?can(?:not|.t) (?:verify|confirm)',self.request):
            return ''
        search=self.roles.get('search')
        detail=self.roles.get('open')
        target=self.single_target(detail)
        tools={t['function']['name']:_words(t['function'].get('description','')) for t in self.tools}
        if not target or not search or search==detail or not self.roles.get('cart') or not self.roles.get('buy'):
            return ''
        if {search,detail}.intersection(self.roles.get(k) for k in ('ask','buy','cart','refuse','cart_view')):
            return ''
        for tool in (search,detail):
            doc=tools.get(tool,'')
            if not re.match(r'(list|read|browse|show|get|find|search|return|view|look up)\b',doc) or re.search(r'\b(?:add|place|purchase|order|pay|subscribe|save|reserve|write|charge|enroll|send|create|update|change|delete|modify|remove)\b',doc):
                return ''
        def matches(i):
            if i not in self.full or not self.buyable(i) or self.full[i].get('stock')==0:
                return False
            stock=self.full[i].get(self.stock_key)
            if type(stock) is int and stock<self.items[0].qty and 'individual units' in tools[detail]:
                return False
            for _,need in self.needs_now():
                prop,sep,value=need.partition(':')
                if not sep or _product_fact(self,i,prop.strip())!=_spelling(value.strip()):
                    return False
            return True
        due=self.read_due()
        keep=4+due+sum(1 for p in self.process if p['when']=='order' and not p['messages'])
        if due>self.msg_limit-self.msg_used or any(matches(i) for i in self.full):
            return ''
        self.resumed_search=True
        texts=[]
        pages=0
        for _ in range(4):
            progress=self.__dict__.get('catalog_progress')
            if not progress or self.finished or self.broke or self.rushed() or self.model_room()<15 or self.calls>=ALL_CALLS-2 or self.veto():
                break
            missing=[i for i in progress[3] if i in self.rows and i not in self.opened and i not in self.full]
            tool,args=(detail,{target:missing[0]}) if missing else (search,progress[4])
            pages+=int(tool==search)
            if pages>2:
                break
            need=1+int(tool==search)
            if args is None or self.left()<keep+need or self.left()<self.tail()+need+2:
                break
            if tool not in {t['function']['name'] for t in self.offered()} and (self.process or self.roles.get('cart_view') or self.msg_limit or self.items[0].qty!=1):
                break
            faults=[]
            shaped=_shape(args,self.schemas.get(tool),'args',faults)
            if faults or _dump(shaped)!=_dump(args) or self.call_mark(tool,args) in self.read_calls:
                break
            reply=self.act(tool,args)
            if not reply or self.finished or reply.get('replayed') or _failed(reply.get('observation')):
                break
            obs=reply.get('observation')
            self.observe(tool,obs)
            texts.append(tool+' '+_dump(args)+' returned '+self.show(obs))
            if tool==detail and (missing[0] not in self.full or matches(missing[0])):
                break
        return '\n'.join(texts)

'''


def apply(s, *, pages=True, reads=True):
    def edit(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    i=s.index("                if name==self.roles.get('search') and 'open' in self.request.lower():")
    j=s.index("                self.fresh_evidence(name, seen)",i)
    if pages:
        s=s[:i]+"""                if name==self.roles.get('search'):
                    self.record_page(name,args,seen,data.get('replayed'))
"""+s[j:]
        i=s.index("        if re.search(r'\\bleave (?:it|")
        j=s.index('        if not self.cart_ids()',i)
        s=s[:i]+r'''        condition=order+' '+text
        limited=re.search(r'\b(?:only (?:decline|close|end)|(?:decline|close|end)(?: (?:this|the|my) request)? only) (?:the request )?if [^.!?]*\bsold out\b',condition)
        if limited or re.search(r'\bleave (?:it|(?:the|this|my) request) open\b',condition):
            return bool(self.exhausted() and (limited or re.search(r'\bif all [\w ]+ are sold out, '+_CLOSE+r'(?=$|[.!;])',condition)))
'''+s[j:]
        edit('    def may_decline(self):',PAGES+'    def may_decline(self):')
    if reads:
        edit('    def turns(self, loop_cap, spend_cap):',READS+'    def turns(self, loop_cap, spend_cap):')
        edit('            if not calls:\n                idle += 1',r'''            if not calls and not idle:
                extra=self.continue_catalog()
                if extra:
                    if not self.may_decline() and (not self.__dict__.get('catalog_progress') or self.exhausted_reads()):
                        break
                    self.chat.append({'role':'user','content':extra+'\n'+self.status()})
            if not calls:
                idle += 1''')
    return s
