"""Test persistence across catalog reads. Do not infer which item is unavailable."""
from candidate11 import once

METHOD = """  def unchanged_offer(self,data):
    if (not data or data.get('finished') is not False or type(data.get('step')) is not int
        or set(data)-{'step','observation','finished','replayed'} or data.get('replayed',False) is not False):return False
    o=data.get('observation')
    records=next(iter(o.values())) if isinstance(o,dict) and len(o)==1 else o
    records=records if isinstance(records,list) else [records]
    for row in records:
      if not isinstance(row,dict):return False
      sku=row.get(self.id_key)
      if not isinstance(sku,str) or sku not in self.cart_lines or sku not in self.rows:return False
      if self.price_key not in row or self.stock_key not in row:return False
      if any(k not in self.rows[sku] or _dump(v)!=_dump(self.rows[sku][k]) for k,v in row.items()):return False
    return bool(records)

"""


def apply(text,arm):
    if arm=='G':
        # Move the read check behind the normal store decoder. Permit nested single-key wrappers.
        text=apply(text,'S')
        start=text.index("      if getattr(self,'supply_hold',None) is not None:")
        end=text.index("      if getattr(self,'pending_lines',None) is not None:",start)
        check=text[start:end]
        text=once(text,check,'')
        anchor='      self.basket_effect(name, args, data)'
        text=once(text,anchor,check+anchor)
        return once(text,"    records=next(iter(o.values())) if isinstance(o,dict) and len(o)==1 else o",
            "    records=o\n    while isinstance(records,dict) and len(records)==1:records=next(iter(records.values()))")
    assert arm in ('B','U','S','H')
    # B retains the v10 stock veto across every read. H requires unchanged catalog data.
    # U additionally trusts the unnamed model flag. S also checks for replacement language.
    if arm!='B':
        anchor='  def note_seen(self, data, name, args):'
        text=once(text,anchor,METHOD+anchor)
    if arm in ('U','S'):
        anchor="    return self.reread_offers() if ids else ''"
        more='' if arm=='U' else r"""
        and any(re.search(r'\b(?:replacement|another (?:one|item)|a new (?:one|item))\b',s,re.I) for s in self.sold_lines)"""
        text=once(text,anchor,"""    if (len(ids)>1 and self.note_sold and not self.note_named and self.refused_at==self.step"""+more+"""):
      self.supply_hold=self.cart_lines.copy()
"""+anchor)
    marker='            self.stale_order = self.cart_lines.copy()\n      self.basket_effect(name, args, data)'
    text=once(text,marker,marker.replace('\n      self.basket_effect','\n            self.supply_hold=self.stale_order\n      self.basket_effect'))
    anchor="      if getattr(self,'pending_lines',None) is not None:"
    condition='name in reads'
    if arm!='B':
        condition+=" and name in (r.get('open'),r.get('offer'),r.get('compare')) and self.unchanged_offer(data)"
    return once(text,anchor,"""      if getattr(self,'supply_hold',None) is not None:
        if self.supply_hold==self.cart_lines and """+condition+""":
          self.stale_order=self.supply_hold
        else:self.supply_hold=None
"""+anchor)
