"""Diagnostic only. Redirect one fallback read before dispatch. Not a release candidate."""
NARROW="""        if (ranked and any(x in self.full for x in wanted) and not unread and self.left()>keep and not self.env.kept and not self.finished
                and not (self.pending_write or self.checkout_pending or self.checkout_quote_pending or self.failed_edits)
                and self.checkout_quote_start is None and not self.checkout_blocked and not self.refusal_stands()
                and not self.mandate and not getattr(self,'edit_rule','') and not getattr(self,'pay_term',None)
                and not self.bound and not self.process and not self.chosen and self.pick_mode=='any'
                and self.has_budget() and not self.per_item_budget() and not self.spending_limits
                and len(self.items)>1 and tool and target and self.facts_from.get(tool) is not False):
            held=self.held_cart()
            for at,i in enumerate(wanted):
                n=self.item_number(i)
                if (i not in self.full or not n or self.line_owners([i])[i]!=[n] or i in held
                    or self.item_pick(n)!='any' or self.proven_candidates(n) or (tool,i) in self.factless): continue
                if not any(self.review_requirement(i,n,need,held,False)['state']=='confirmed'
                    for k,need in self.needs_now() if k==n): continue
                qty=self.item(n).qty
                cap=self.price_cap(n)
                if any(self.price_of(x) is None for x in held): continue
                subtotal=sum(self.price_of(x)*q for x,q in held.items())
                pool=[x for x in self.named_ids(n) if x not in ids and x not in self.full and x not in self.opened
                    and x not in held and (tool,x) not in self.factless and self.line_owners([x])[x]==[n]
                    and self.review_available(x,qty) and self.checkout_stock_available(self.checkout_stock_value(self.rows[x]),qty)
                    and (p:=self.price_of(x)) is not None and p>0 and (cap is None or p<=cap)
                    and subtotal+qty*p<=self.budget and not (self.row_verdict(x,n) or (0,False))[1]]
                eligible=self.open_order(self.without_misfits(sorted(pool,key=self.price_rank),n),n,False)
                if eligible:
                    wanted[at]=eligible[0]
                    break
"""
BROAD="""        if ranked and wanted:
            n=self.item_number(wanted[0])
            rest=[x for x in self.named_ids(n) if x not in ids and x not in self.full] if n else []
            if rest: wanted[0]=rest[0]
"""


def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def change(text,mode='narrow'):
    assert mode in ('narrow','broad')
    source=once(text,'    def fill_facts(self, ids: list[str], keep: int)',
                '    def fill_facts(self, ids: list[str], keep: int, ranked=False)')
    anchor='        unread, wanted = self.compare_batches(wanted, keep, texts)\n'
    source=once(source,anchor,anchor+(NARROW if mode=='narrow' else BROAD))
    call="        read = self.fill_facts(ids[:room], self.finish_keep())\n"
    return once(source,call,call.replace('keep())','keep(),True)'))
