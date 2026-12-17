"""Temporary source transformations for the coverage diagnostic, with the control kept separate."""
ANCHOR = """            pool = self.proven_candidates(number, 0.0)
            if not pool: return None
"""
RECOVER = """            pool = self.proven_candidates(number, 0.0)
            if not pool:
                cart = self.held_cart()
                if (not 2<=len(self.items)<=6 or len(self.rows)>96 or len(cart)!=len(self.items)-1
                    or set(owned.values())!=set(self.item_numbers())-{number} or set(cart)!=set(owned)
                    or self.process or self.bound or self.chosen or self.mandate or getattr(self,'edit_rule','')
                    or getattr(self,'pay_term',None) or self.pick_mode!='any' or self.pending_write
                    or self.checkout_pending or self.checkout_quote_start is not None or self.checkout_blocked
                    or self.failed_edits or self.refusal_stands() or self.listing_rules() or self.per_item_budget()
                    or not self.has_budget() or self.left()<=self.end_keep() or not item.shelf):
                    return None
                noun = _words(item.name)
                clauses = []
                for n,owner in self.numbered():
                    needs = [need for k,need in self.needs_now() if k==n]
                    if len(needs)!=1 or not re.fullmatch('[a-zA-Z ]+: *[a-zA-Z]+',needs[0]): return None
                    qty = '(?:one|an?|1)' if owner.qty==1 else str(owner.qty)
                    clauses.append(qty+' '+re.escape(needs[0].split(':')[1].strip().lower()+' '+owner.name.lower())+('s' if owner.qty>1 else ''))
                if not noun or not re.fullmatch('(?:please )?(?:buy|order) '+' and '.join(clauses)+
                        ' for at most '+re.escape(str(self.budget).removesuffix('.0'))+' in total[.!]?',self.request.lower().strip()):
                    return None
                for i in self.item_ids(number):
                    if timeout(): return None
                    label = self.row_text(i,self.category_key())
                    if (i not in cart and not self.names_item(number,label)
                        and _words(label).endswith((' '+noun,' '+noun+'s'))
                        and not self.named_label(number,label) and not self.fuller_label(number,label)
                        and _words(self.row_text(i,self.title_key()))==noun and self.review_listing(i,number,item.qty)):
                        pool.append(i)
                if len(pool)!=1: return None
                picks = {**cart,pool[0]:item.qty}
                for i,n in {**owned,pool[0]:number}.items():
                    if timeout(): return None
                    price = self.price_of(i)
                    cap = self.price_cap(n)
                    if any(self.review_requirement(i,n,need,picks,False)['state']!='refuted'
                        for k,need in self.needs_now() if k==n): return None
                    if (picks[i]!=self.item(n).qty or self.line_owners([i])[i]!=[n]
                        or not self.review_listing(i,n,picks[i]) or price is None or not price>0
                        or cap is not None and price>cap or i in cart and i not in self.proven_candidates(n)):
                        return None
                if not self.assignments_fit(picks) or self.plan_holds(picks) or timeout(): return None
                rescue = picks
"""


def once(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


def change(text):
    """Preserve the normal path and expose only a single additional complete plan."""
    text = once(text, ANCHOR, RECOVER)
    text = once(text, "        owned = self.line_items()\n        width = 5", "        rescue = None\n        owned = self.line_items()\n        width = 5")
    return once(text, "        apart = bool(re.search(r'\\b(?:different|another|other|separate|distinct)",
                "        if rescue is not None:\n            return allowed(held) if rescue==dict(zip(held,(x.qty for x in self.items))) and not timeout() else None\n        apart = bool(re.search(r'\\b(?:different|another|other|separate|distinct)")


def broad(text):
    """Deliberately wrong control. Widen every proven pool, including existing successes."""
    return once(text, "        for i in self.named_ids(number):\n            price = self.price_of(i)",
                "        for i in self.item_ids(number):\n            price = self.price_of(i)")
