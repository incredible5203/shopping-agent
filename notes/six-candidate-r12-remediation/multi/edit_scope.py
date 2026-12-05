from pathlib import Path
for name in ['agent','alternate']:
 p=Path('implementations/multi_optimizer')/(name+'.py');s=p.read_text();m=name=='agent';fn='verified_money_relation' if m else 'declared_money_interval';rowsfn='verified_money_bounds' if m else 'native_price_intervals';num='number' if m else 'dec';qt='quoted' if m else 'in_source';canon='canonical' if m else 'stable'
 s=s.replace("surface=re.sub(r\"^(?:it\\s+)?(?:must|should)\\s+be\\s+\",'',surface,flags=re.I)","surface=re.sub(r\"^(?:it\\s+)?(?:must|should)\\s+be\\s+\",'',surface,flags=re.I)\n    surface=re.sub(r'^each\\s+[^.!?;]+?\\s+(?:must|should)\\s+cost\\s+', '', surface, flags=re.I)\n    surface=re.sub(r'^line total\\s+(?:must be\\s+)?', '', surface, flags=re.I)",1)
 a=s.index("        if scope=='item':",s.index('def '+rowsfn));b=s.index("        result.append({**row,**specified})",a)
 s=s[:a]+'''        basis=row.get('basis','unit_price' if scope=='item' else 'basket_payable')
        start=source.index(row['quote']);prefix=re.split(r'[.!?;\\n]|\\b(?:and|but)\\b',source[:start],flags=re.I)[-1]
        if re.search(r"\\b(?:nothing|not|no|never|anything)\\s*$",prefix,re.I):raise ValueError('money quote omitted enclosing comparison scope')
        if scope=='item':
            same=[key for key,other in items.items() if other['kind'].casefold()==items.get(item,{}).get('kind','').casefold()]
            if item not in items or row['quote'] not in items[item]['quote'] or len(same)>1 and (source.count(items[item]['quote'])!=1 or any(row['quote'] in items[k]['quote'] for k in same if k!=item)):raise ValueError('item interval lacks unique sourced referent')
            if basis not in {'unit_price','line_payable'} or basis=='line_payable' and not re.search(r'\\bline total\\b',row['quote'],re.I):raise ValueError('line payable differs from each unit price')
        elif scope!='basket' or basis!='basket_payable' or (len(items)>1 or any(i['quantity']>1 for i in items.values())) and not re.search(r'\\b(?:total|together|combined|basket|spend|pay)\\b',row['quote'],re.I):raise ValueError('total money interval lacks basket scope')
''' +s[b:]
 s=s.replace("result.append({**row,**specified})","result.append({**row,**specified,'basis':basis})",1)
 # Cross-record operand accounting is independent of model coverage labels.
 pos=s.index('\n\ndef '+('money_interval_result' if m else 'interval_vote'))
 helper='''

def MONEY_COVER(rows,source,plan):
    if not rows:return
    owners=[r['quote'] for r in rows]
    for key in ('budget','money_uncertainty','voucher'):
        row=plan.get(key)
        if isinstance(row,dict) and QUOTED(row.get('quote'),source):owners.append(row['quote'])
    owners.extend(row['quote'] for row in plan.get('predicates',[]) if QUOTED(row.get('quote'),source))
    for unit in {r['unit'] for r in rows}:
        for operand in re.finditer(r'(?<![\\w.])([0-9]+(?:\\.[0-9]+)?)\\s+'+re.escape(unit)+r'(?!\\w)',source):
            if not any(source.count(quote)==1 and source.index(quote)<=operand.start() and operand.end()<=source.index(quote)+len(quote) for quote in owners):raise ValueError('an independent monetary operand is unrepresented')
'''.replace('MONEY_COVER','verify_money_coverage' if m else 'price_interval_coverage').replace('QUOTED',qt)
 s=s[:pos]+helper+s[pos:]
 if m:
  s=s.replace("self.money_bounds=verified_money_bounds(c.get('money_bounds',[]),self.query,self.items)","self.money_bounds=verified_money_bounds(c.get('money_bounds',[]),self.query,self.items)\n        verify_money_coverage(self.money_bounds,self.query,c)",1)
  s=s.replace("money,denomination=self.payable(scoped)","money,denomination=(self.offers[(str(scoped[0]['id']),str(scoped[0].get('sku','')))].price,self.offers[(str(scoped[0]['id']),str(scoped[0].get('sku','')))].currency) if bound.get('basis')=='unit_price' else self.payable(scoped)",1)
  s=s.replace("{scope:basket|item,item:exact item key when item,unit:literal unit,quote:complete exact comparison,", "{scope:basket|item,basis:unit_price|line_payable|basket_payable,item:exact item key when item,unit:literal unit,quote:complete exact comparison,",1)
 else:
  s=s.replace("self.money_bounds=native_price_intervals(c.get('money_bounds',[]),self.request,self.items)","self.money_bounds=native_price_intervals(c.get('money_bounds',[]),self.request,self.items)\n        price_interval_coverage(self.money_bounds,self.request,c)",1)
  s=s.replace("payable,currency=self.price(group,step)","payable,currency=(self.offers[(str(group[0]['id']),str(group[0].get('sku','')))]['price'],self.offers[(str(group[0]['id']),str(group[0].get('sku','')))]['currency']) if interval.get('basis')=='unit_price' else self.price(group,step)",1)
  s=s.replace("'stock','max_steps','decline_scope'}","'stock','max_steps','decline_scope','money_bounds'}",1)
 p.write_text(s)
