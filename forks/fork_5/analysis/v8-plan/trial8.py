"""Unique anchored in-memory experiments against frozen v7."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe8 as o

WIDE='SAPMETQ'
EARLY=WIDE+'C'
LATE=EARLY+'B'
FINAL=LATE+'N'
ARMS=('','S','A','P','SA','SAP','M','E','T','ME','MT','ET','MET','Q','MQ','METQ','C','R','B','SAPB',EARLY,WIDE,WIDE+'D','CN',LATE,FINAL,'X','Y','Z','U','F')

def trial(flags):
    src=o.SOURCE.decode()
    def change(a,b):
        nonlocal src
        assert src.count(a)==1,a
        src=src.replace(a,b)
    if 'S' in flags or 'R' in flags:
        start=src.index('        if self.field_terms:\n            for part in (view, *envelopes')
        stop=src.index('        for line in groups[0]:',start)
        change(src[start:stop],'''        if any(self.unreliable_cart(part) for part in (view, *envelopes, *groups[0])):
            issues.append('unconfirmed cart status')
''')
        change('if self.field_terms and node is not view:', 'if node is not view:')
        at='    def read_basket(self, view):'
        change(at,'''    def unreliable_cart(self, part):
        if not isinstance(part, dict):
            return False
        for key, value in part.items():
            label = _words(key)
            if label in ('partial','stale','error','errors','failure','unavailable','cancelled','canceled','pending',
                         'sold out','out of stock','expired','rejected','failed') and value:
                return True
            if label in ('ok','success','applied','available','complete','confirmed','in stock','orderable') and value is not True:
                return True
            if label in ('status','availability') and _words(value) in (
                    'partial','stale','failed','rejected','pending','cancelled','canceled','expired',
                    'out of stock','unavailable','sold out','incomplete','unconfirmed'):
                return True
        return False

'''+at)
        at='        if whole:\n            self.cart_lines = {i: c for i, c in lines if c and c > 0}'
        change(at,'''        if self.recent_cart is None and self.unreliable_cart(seen):
            self.cart_uncertain = True
            self.reserved_at = None
'''+at)
        if 'S' in flags:
            change('snapshot = self.read_basket(seen)', '''receipt = seen
            if (not self.field_terms and isinstance(seen,dict) and seen.get('applied') is False
                    and seen.get('ok') is False):
                receipt = {k:v for k,v in seen.items() if k not in ('ok','applied')}
            snapshot = self.read_basket(receipt)''')
    if 'A' in flags:
        at='        if (self.cart_uncertain and not removal and len(lines) == 1 and isinstance(seen, dict)'
        change(at,'''        if (self.recent_cart is None and not self.cart_uncertain and not removal and len(lines) == 1
                and isinstance(seen, dict) and self.id_key in seen):
            target = lines[0][0]
            counts = [v for k,v in seen.items() if _words(k) in ('qty','quantity','count','units')]
            if (seen[self.id_key] != target or len(counts) > 1 or
                    (counts and (type(counts[0]) is not int or counts[0] != self.cart_lines.get(target)))):
                self.cart_uncertain = True
                self.reserved_at = None
'''+at)
    if 'B' in flags:
        if 'S' not in flags:
            template=trial('S')
            at='    def read_basket(self, view):'
            change(at,template[template.index('    def unreliable_cart('):template.index(at)]+at)
        at='        if (self.cart_uncertain and not removal and len(lines) == 1 and isinstance(seen, dict)'
        change(at,'''        if (self.recent_cart is None and not self.cart_uncertain and not removal and len(lines) == 1
                and isinstance(seen,dict)):
            target = lines[0][0]
            sizes = [v for k,v in seen.items() if _words(k) in ('qty','quantity','count','units','pieces')]
            totals = [self.amount_of(v) for k,v in seen.items() if _words(k) in ('total','amount due','order total','cart total')]
            if ((sizes and (self.id_key not in seen or any(_words(k)=='pieces' for k in seen))
                    and (len(sizes) != 1 or type(sizes[0]) is not int or sizes[0] != self.cart_lines.get(target)))
                    or any(self.added_charge(_words(k),v) or self.unreliable_cart(v) for k,v in seen.items())
                    or (totals and (None in totals or set(totals) != {self.order_view()[2]}))):
                self.cart_uncertain = True
                self.reserved_at = None
'''+at)
    if 'P' in flags:
        at='            for k,value in line.items():\n                label = _words(k)\n                if k == self.price_key or label in (\'unit price\',\'price\'):'
        change(at,'''            unit_quotes = [self.amount_of(v) for k,v in line.items() if k == self.price_key or _words(k) in ('unit price','price')]
            if len(unit_quotes) > 1 and (None in unit_quotes or len(set(unit_quotes)) != 1):
                issues.append('conflicting unit prices')
'''+at)
    if 'M' in flags:
        change('or matched[0].musts or scope in self.suggested_edits','or scope in self.suggested_edits')
        at='        missing = not wants.keys() <= seen.keys()'
        change(at,'''        if matched[0].musts:
            for need in matched[0].musts + matched[0].told:
                name, sep, value = need.partition(':')
                if not sep or not value.strip() or wants.get(name.strip()) != value.strip().casefold():
                    return ''
'''+at)
    if 'E' in flags:
        change('        self.field_questions = set()','        self.field_questions = set()\n        self.blank_details = set()')
        at='        self.field_rows[ident] = record'
        change(at,'''        self.blank_details.discard(ident)
        if (owner and groups == [{}] and not fields and not _failed(node)
                and not any(node.get(k) for k in ('partial','stale','pending','error','errors','failure'))
                and all(node.get(k, True) is True for k in ('ok','success','complete'))
                and _words(node.get('status')) not in ('partial','stale','failed','pending','unavailable')):
            self.blank_details.add(ident)
'''+at)
        change('            if not _fact_block(self.rows[ident]):','            if ident not in self.blank_details and not _fact_block(self.rows[ident]):')
    if 'T' in flags:
        change('''        if len(options) > 1 and options[1][0] == best:
            return ''' + "''",r'''        tied = [i for cost,i in options if cost == best]
        if len(tied) > 1:
            if (len(tied) > 8 or not re.search(r'(?:^|[.!?]\s+)(?:please )?(?:buy|choose|get|select) (?:the )?cheapest\b', self.request, re.I)
                    or re.search(r'\b(?:ties|tie|prefer|favo[u]?rite|priority|break ties|second cheapest)\b', self.request, re.I)
                    or matched[0].told or any(len(str(i)) > 64 for i in tied)):
                return '''+"''")
        at="        return f'No step used. Named details {reason}. Recheck all requirements and price before choosing. Inspect ' + _dump(choice)"
        change(at,'''        if len(tied) > 1:
            return f'No step used. Named details {reason}. Equal observed prices. Check all terms and choose separately. Inspect ' + _dump(tied)
'''+at)
    if 'Q' in flags or 'F' in flags:
        at='    def next_question(self) -> tuple[int, list[str], bool, str] | None:\n'
        change(at,at+'''        if (len(self.field_questions) == 1 and not self.follow_up and not self.msg_used
                and not self.no_contact and not self.before_silent and not self.silent_order
                and not self.finished and not self.purchase_pending and not self.order_cancelled
                and not self.receipts and not self.order_paused and not self.gate_ok
                and not self.rushed() and self.msgs_free() > 0 and self.left() > self.limits.question_keep):
            scope, prop = next(iter(self.field_questions))
            owners = [n for n,item in enumerate(self.items, 1) if item.shelf == scope]
            if (len(owners) == 1 and self.field_terms.get((scope,prop)) is None
                    and (owners[0], _words(prop)) not in self.done_labels and not self.told_about(owners[0],prop)
                    and not re.search(r'[?!.\\n]|\\b(?:approve|confirm|checkout|payment|order)\\b', prop,re.I)):
                labels, text = self.compose(owners[0], [prop], False)
                if labels and text not in self.said_texts:
                    return owners[0], labels, False, text
''')
        if 'Q' in flags:
            begin=src.index('        if (len(self.field_questions) == 1',src.index(at))
            end=src.index('        for _ in range(LIST_SIZE):',begin)
            block=src[begin:end]
            change(block,'')
            anchor='                number, labels = self.lane_pick()\n                apart = False\n'
            block=block.replace('len(owners) == 1 and self.field_terms', '''len(owners) == 1
                    and not (number == owners[0] and labels and _words(labels[0]) == _words(prop))
                    and self.field_terms''').replace('labels, text = self.compose','fitted, text = self.compose').replace('if labels and text','if fitted and text').replace('owners[0], labels, False, text','owners[0], fitted, False, text')
            change(anchor,anchor+''.join('        '+line for line in block.splitlines(True)))
    if 'C' in flags or 'D' in flags:
        at='    def reconsider_edit(self, args):'
        change(at,'''    def more_listings(self):
        def pending(record):
            if isinstance(record,dict):
                for key,value in record.items():
                    if _words(key) in ('next','next page','next token','next cursor','next page token','further','continuation','continuation token','has more') and value:
                        return value
        if pending(self.view.get('opening')):
            return True
        for mark, (tool,args) in self.read_args.items():
            token = pending(self.read_calls.get(mark))
            if not token:
                continue
            if type(token) not in (int,str):
                return True
            used = False
            for other, (name,after) in self.read_args.items():
                if name != tool or mark == other:
                    continue
                for k,v in after.items():
                    if (type(v) == type(token) and v == token and set(_words(k).split()) & {'token','page','cursor','offset','continuation'}
                            and {a:b for a,b in args.items() if a != k} == {a:b for a,b in after.items() if a != k}):
                        used = True
            if not used:
                return True
        return False

'''+at)
        at='        self.suggested_edits.add(scope)'
        if 'D' in flags:
            change(at,"        if self.more_listings():\n            return ''\n"+at)
        else:
            change('        self.suggested_edits = set()', '        self.suggested_edits = set()\n        self.page_notices = set()')
            change(at,'''        if self.more_listings():
            if scope in self.page_notices:
                return ''
            self.page_notices.add(scope)
            self.recheck_due = True
            return 'No step used. Named details unverified. More results remain. Check remaining pages before choosing.'
'''+at)
    if 'N' in flags:
        assert 'C' in flags
        begin=src.index('    def reconsider_edit(')
        first=src.index('        if not options:',begin)
        last=src.index('        if self.more_listings():',begin)
        end=src.index('        self.suggested_edits.add(scope)',last)
        change(src[first:end],src[last:end]+src[first:last])
    if 'X' in flags:
        change('or matched[0].musts or scope in self.suggested_edits','or scope in self.suggested_edits')
    if 'Y' in flags:
        change('if not _fact_block(self.rows[ident]):','if not self.rows[ident]:')
    if 'Z' in flags:
        change('''        if len(options) > 1 and options[1][0] == best:
            return '''+"''\n",'')
    if 'U' in flags:
        change('        if self.field_terms:\n            for part in (view, *envelopes','        if False:\n            for part in (view, *envelopes')
    return src
