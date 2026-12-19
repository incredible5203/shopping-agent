"""Separate full catalogue grouping, payment-only classification and allocation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core20 import *

def variant(code,mode):
    def edit(x,y):
        nonlocal code
        assert code.count(x)==1,x
        code=code.replace(x,y)
    if mode in ('allfacts','contradiction','native'):
        point='                if same and (item.musts or item.told):'
        if mode=='allfacts':
            edit(point,'                if item.musts or item.told:')
        if mode=='contradiction':
            edit(point,"""                if not same and item.musts:
                    for need in item.musts:
                        k,sep,v = need.partition(':')
                        v = v.strip().casefold()
                        if sep and re.fullmatch('[a-z]{2,24}',v) and v not in STATED_LOOSE:
                            choices = [i for i in choices if all(v == str(y).casefold() for x,y in
                                (_fact_block(self.full.get(i) or {}) or {}).items() if _words(x) == _words(k))]
"""+point)
        if mode=='native':
            edit(point,"""                if not same and item.musts and all(
                        re.fullmatch('[a-z]+: [a-z]+',s) and s.split()[-1] not in STATED_LOOSE for s in item.musts):
                    choices = [i for i in choices if i not in self.full or self.states_needs(i,n)]
"""+point)
        return code
    if mode in ('rich','covered','payonly','local'):
        edit('def category_key(self)', 'def category_key(self, checkout=False)')
        edit("        memo = self.key_memo.get('category')","""        wanted = tuple(i.shelf for i in self.items)
        kind = 'cat',checkout,wanted
        memo = self.key_memo.get(kind)""")
        mark="        self.key_memo['category'] = (self.rows_rev, best[1] if best else None)"
        cond=dict(local="self.full if not checkout else wanted[0] and wanted[0].casefold() in self.request.casefold()",rich='self.full',covered="all(_fact_block(r) for r in self.rows.values())",payonly='checkout')[mode]
        edit(mark,"""        if best and (checkout or len(set(wanted)) > 1) and (COND) and _words(best[1]) in (
                'currency','currency code','seller','vendor','brand','availability','status','color','colour','country'):
            axes = [k for k in counts if _words(k) in FIELD_OWNERS]
            if len(axes) == 1:
                k = axes[0]
                if present[k] == total and len(counts[k]) > 1 and all(x and x in counts[k] for x in wanted):
                    best = None,k
        self.key_memo[kind] = (self.rows_rev, best[1] if best else None)""".replace('COND',cond))
        edit('        category = self.category_key()\n        labels = {i:_words(',
             '        category = self.category_key(len(self.items)==1)\n        labels = {i:_words(')
        return code
    assert mode in ('focus','guard','observe')
    edit('def category_key(self)', 'def category_key(self, checkout=False)')
    edit("        memo = self.key_memo.get('category')","""        kind = 'category',checkout,tuple(i.shelf for i in self.items)
        memo = self.key_memo.get(kind)""")
    point="        self.key_memo['category'] = (self.rows_rev, best[1] if best else None)"
    trigger=dict(focus='checkout or len(set(kind[2])) > 1',guard='checkout',observe='len(set(kind[2])) > 1')[mode]
    edit(point,f"""        if best and self.full and ({trigger}) and _words(best[1]) in (
                'currency','currency code','seller','vendor','brand','availability','status','color','colour','country'):
            axes = [k for k in counts if _words(k) in FIELD_OWNERS]
            if len(axes) == 1:
                k = axes[0]
                if present[k] == total and all(x and x in counts[k] for x in kind[2]):
                    best = None,k
        self.key_memo[kind] = (self.rows_rev, best[1] if best else None)""")
    if mode!='observe':
        edit('        category = self.category_key()\n        labels = {i:_words(',
             '        category = self.category_key(len(self.items)==1)\n        labels = {i:_words(')
    return code
