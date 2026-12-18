"""Disposable source transformations. Never writes an agent or distribution."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe7 as o

FINAL='GWHJR'
ARMS=('','W','H','R','WH','WR','HR','WHR','J','WJ','HJ','WHJ','JR','WJR','HJR','WHJR','G','GW','GR',FINAL,'U','UR','B','WV','WL','WHRZ')

def trial(flags):
    src=o.SOURCE.decode()
    def change(a,b):
        nonlocal src
        assert src.count(a)==1,a
        src=src.replace(a,b)
    def state(text):
        at='        self.read_block_at = None\n'
        change(at,at+text+'\n')
    if 'G' in flags:
        at='        bag, costs, issues = {}, {}, []\n        for line in groups[0]:'
        change(at,'''        bag, costs, issues = {}, {}, []
        if self.field_terms:
            for part in [view] + groups[0]:
                if not isinstance(part,dict):
                    continue
                for field,value in part.items():
                    label = _words(field)
                    if ((label in ('partial','stale','error','errors','failure','unavailable','cancelled','canceled','pending') and value)
                            or (label in ('ok','success','applied','available','complete','confirmed') and value is not True)
                            or (label == 'status' and _words(value) in ('partial','stale','failed','rejected','pending','cancelled','canceled','expired'))):
                        issues.append('unconfirmed cart status')
        for line in groups[0]:''')
    if 'B' in flags:
        change('if name in views:\n            self.collect_fields(observation)',
               "if name in views and name != self.roles.get('offer'):\n            self.collect_fields(observation)")
    if 'R' in flags:
        state('        self.quote_check = None')
        change('            result = self.act(tool, args)\n            if not result or self.finished or self.broke or not self.offer_matches',
'''            self.quote_check = (ident, count, prices[ident], unit)
            try:
                result = self.act(tool, args)
            finally:
                self.quote_check = None
            if not result or self.finished or self.broke or not self.offer_matches''')
        at='    def unspelled(self, name: str, observation: Any) -> Any:'
        change(at,'''    def same_projection(self, name, obs):
        if not self.quote_check or not self.field_terms or name != self.roles.get('offer'):
            return False
        ident, count, price, unit = self.quote_check
        owner, fields = self.field_rows.get(ident, (None, {}))
        row = self.rows.get(ident) or {}
        if not owner or not fields or not unit or not self.offer_matches(obs, ident, count, price, unit):
            return False
        if not self.id_key:
            return False
        fixed = {self.id_key, self.price_key or 'price', self.stock_key or 'stock', 'currency', 'title', 'category'}
        if (set(fields) & set(obs) or not fixed <= obs.keys() or set(obs) - fixed - {'available_quantity','orderable'}):
            return False
        return (obs['category'] == owner and bool(obs['title']) and all(row.get(k) == obs[k] for k in fixed)
                and all(isinstance(v, (str, int, float)) for v in obs.values()))

'''+at)
        change('if name in views:\n            self.collect_fields(observation)',
               'if name in views and not self.same_projection(name, observation):\n            self.collect_fields(observation)')
    if 'U' in flags:
        at='        if whole:\n            self.cart_lines = {i: c for i, c in lines if c and c > 0}'
        change(at,'''        if isinstance(seen, dict) and self.id_key in seen and 'qty' in seen:
            self.cart_uncertain = False
'''+at)
    if 'W' in flags:
        state('        self.echo_at = None')
        change("        if name == self.roles.get('cart') and data is None:",
               "        if name == self.roles.get('cart'):\n            self.echo_at = None\n        if name == self.roles.get('cart') and data is None:")
        at='            self.count_line(ident, removal, spec, count, sets)\n\n    def count_line'
        change(at,'''            self.count_line(ident, removal, spec, count, sets)
        if (self.cart_uncertain and not removal and len(lines) == 1 and isinstance(seen, dict)
                and set(seen) == {self.id_key, self.units_key} and seen[self.id_key] == lines[0][0]
                and _words(self.units_key) in ('qty','quantity','units','count')
                and type(seen[self.units_key]) is int and seen[self.units_key] > 0
                and seen[self.units_key] == self.cart_lines.get(lines[0][0])):
            self.echo_at = self.cart_at

    def count_line''')
        at='    @_part\n    def gate(self, stage: str) -> tuple[bool, str]:\n        steps = self.duties(stage)'
        change(at,'''    def verify_echo(self, steps):
        if (not self.cart_uncertain or not self.field_terms or self.echo_at != self.cart_at
                or self.cart_seen_at >= self.cart_at or self.recent_cart is not None
                or self.finished or self.broke or self.purchase_pending or self.order_cancelled
                or self.order_paused or self.read_block_at == self.cart_at or self.rushed()
                or self.gate_ok or self.receipts or self.field_issue(self.cart_lines)):
            return
        need = sum(max(1, s['messages']) for s in steps)
        if self.left() < 2 + need + (len(self.cart_lines) if self.current_offer_tool() else 0):
            return
        if steps and (self.no_contact or self.before_silent or self.silent_order or self.msg_used + need > self.msg_limit):
            return
        tool = self.roles.get('cart_view')
        if not tool or tool in self.unassigned_end or any(v == tool and k != 'cart_view' for k,v in self.roles.items()):
            return
        schema = self.schemas.get(tool) or {}
        if schema != {'type':'object','properties':{},'required':[],'additionalProperties':False}:
            return
        labels = [t['function'].get('description') for t in self.tools if t['function']['name'] == tool]
        if (len(labels) != 1 or not re.fullmatch(r'(?:(?:get|view|show|read) )?(?:(?:the|your|current) )?(?:bag|cart|basket|trolley)(?: contents)?[.]?', str(labels[0]), re.I)
                or not re.fullmatch(r'(?:(?:get|read|view|show) )?(?:bag|cart|basket|trolley)(?: contents)?', _words(tool))):
            return
        view = self.order_view()
        if view[-1] != ['unconfirmed cart'] or self.basket_issue((*view[:-1], [])):
            return
        self.echo_at = None
        result = self.act(tool, {})
        data = result.get('observation') if result else None
        if not isinstance(data, dict) or len(data) != 2 or self.finished or self.broke:
            return
        lines = [v for k,v in data.items() if isinstance(v,list) and re.fullmatch(r'(?:cart|bag|basket|items|lines)(?: lines)?', _words(k))]
        totals = [v for k,v in data.items() if type(v) in (float,int) and _words(k) in ('total','grand total','grand total cost','amount due')]
        if len(lines) != 1 or totals != [view[2]] or not lines[0]:
            return
        for line in lines[0]:
            if not isinstance(line, dict) or set(line) - {self.id_key,self.units_key,self.price_key or 'price','name'}:
                return
            ident = line.get(self.id_key)
            if (not isinstance(ident,str) or ident not in self.cart_lines or type(line.get(self.units_key)) is not int
                    or type(line.get(self.price_key or 'price')) not in (int,float)
                    or ('name' in line and line['name'] != self.rows[ident].get('name'))):
                return
        parsed = self.read_basket(data)
        if parsed and parsed[:3] == view[:3] and not any(parsed[3:]):
            self.cart_view, self.cart_seen_at = data, self.step

'''+at+'''
        if stage == 'order':
            self.verify_echo(steps)''')
    if set(flags) & set('HJVL'):
        state('        self.suggested_edits = set()')
        at='    def carry_out(self, job: _Pending) -> str:\n        name, args, roles = (job.name, job.args, self.roles)'
        change(at,'''    def reconsider_edit(self, args):
        if (not self.field_terms or self.order_cancelled or self.finished or self.purchase_pending or self.broke
                or self.rushed() or self.no_credit or self.left() < self.tail() + len(self.items) + 1
                or self.brief.get('budget_scope') != 'total' or not self.budget
                or len(args) != 3 or self.receipts or self.gate_ok):
            return ''
        props = (self.schemas.get(self.roles['cart']) or {}).get('properties') or {}
        if set(args) != set(props) or not all(isinstance(v,dict) for v in props.values()):
            return ''
        ids = [v for k,v in args.items() if isinstance(v,str) and v in self.rows and not props.get(k,{}).get('enum')]
        counts = [v for k,v in args.items() if type(v) is int and v > 0 and props.get(k,{}).get('type') == 'integer']
        ops = [v for k,v in args.items() if v in ('plus','add') and props[k].get('enum') in ([v,'discard'], [v,'remove'])]
        if len(ids) != 1 or len(counts) != 1 or len(ops) != 1 or ids[0] in self.cart_lines:
            return ''
        ident, qty = ids[0], counts[0]
        scope, seen = self.field_rows.get(ident, (None, {}))
        wants = {k:v for (s,k),v in self.field_terms.items() if s == scope}
        matched = [item for item in self.items if item.shelf == scope]
        if (not wants or not all(wants.values()) or not wants.keys() <= seen.keys()
                or not any(seen[k] != v for k,v in wants.items()) or len(matched) != 1
                or matched[0].qty != qty or matched[0].musts or scope in self.suggested_edits
                or any(self.field_rows.get(i, (None,{}))[0] in (None,scope) for i in self.cart_lines)):
            return ''
        options = []
        for other,(owner, fields) in self.field_rows.items():
            row = self.rows.get(other) or {}
            if owner != scope or other == ident or not all(fields.get(k) == v for k,v in wants.items()):
                continue
            stock = row.get(self.stock_key or 'stock')
            if stock is not True and not (type(stock) is int and stock >= qty):
                continue
            cost = self.listed_price(other)
            if (cost is None or not math.isfinite(cost) or cost < 0 or other in self.gone or other in self.dropped
                    or not self.buyable(other) or row.get('currency', self.brief.get('budget_unit')) != self.brief.get('budget_unit')):
                continue
            options.append((cost, other))
        if not options:
            return ''
        options.sort()
        best, choice = options[0]
        if len(options) > 1 and options[1][0] == best:
            return ''
        prices = [self.listed_price(i) for i in self.cart_lines]
        if None in prices or sum(p*q for p,q in zip(prices, self.cart_lines.values())) + best*qty > self.budget:
            return ''
        self.suggested_edits.add(scope)
        return 'No step used. Named details conflict. Recheck all requirements and price before choosing. Inspect ' + _dump(choice)

'''+at+'''
        if name == roles.get('cart'):
            note = self.reconsider_edit(args)
            if note:
                return note''')
        if 'V' in flags:
            change(" Inspect ' + _dump(choice)", "'")
        if 'L' in flags:
            change("or not all(fields.get(k) == v for k,v in wants.items()):",":")
        if 'J' in flags:
            change('or not wants.keys() <= seen.keys()\n                or not any(seen[k] != v for k,v in wants.items())', '''or not (
                    (not wants.keys() <= seen.keys() and _fact_block(self.rows.get(ident) or {}))
                    or (wants.keys() <= seen.keys() and any(seen[k] != v for k,v in wants.items()) and ENABLED))'''.replace('ENABLED', str('H' in flags)))
            change("        return 'No step used. Named details conflict. Recheck",'''        if not wants.keys() <= seen.keys():
            return 'No step used. Named details unverified. Recheck all requirements and price before choosing. Inspect ' + _dump(choice)
        return 'No step used. Named details conflict. Recheck''')
    if 'Z' not in flags and set('WHJVL') & set(flags):
        state('        self.recheck_due = False')
        if 'W' in flags:
            change('        if parsed and parsed[:3] == view[:3] and not any(parsed[3:]):',
                   '''        if parsed and parsed[:3] == view[:3] and not any(parsed[3:]) and not self.rushed():
            self.recheck_due = True''')
        if set('HJVL') & set(flags):
            change('        self.suggested_edits.add(scope)','        self.suggested_edits.add(scope)\n        self.recheck_due = True')
        change("        if issues or not bag or self.rushed() or self.left() <= len(bag):",
               '''        if self.recheck_due and (self.rushed() or self.left() <= len(bag)):
            return 'unverified current offer'
        if issues or not bag or self.rushed() or self.left() <= len(bag):''')
    return src
