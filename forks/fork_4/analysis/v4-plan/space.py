"""Factor live repeated expressions. No memoization, no configuration changes."""
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v3-plan'))
import views

# Each expression is re-evaluated in place. The proof uses the actual new bodies.
SPECS=[
    ('cheapest',"self.brief.get('pick') == 'cheapest'"),
    ('per_item',"self.brief.get('budget_scope') == 'each'"),
    ('active_lines',"[i for i in self.cart_ids() if not self.sold_out(i) and i not in self.dropped]"),
    ('open_tool',"self.roles.get('offer') or self.roles.get('open')"),
    ('live_needs',"{need for _, need in self.needs_now()}"),
    ('item_numbers',"list(range(1, len(self.items) + 1))"),
    ('cart_tool',"self.roles.get('cart')"),
    ('held_ids',"[i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]"),
    ('numbered',"enumerate(self.items, 1)"),
    ('_obs',"reply.get('observation')",'reply'),
    ('other_goal',"self.brief.get('pick') != 'cheapest'"),
    ('_requested',"[m for m in item.musts + item.told if m not in item.dropped]",'item'),
    ('_facts',"_fact_block(record) or {}",'record'),
    ('_paging_key',"(self.shapes.get(tool) or {}).get('next_arg') or self.page_args.get(tool)",'self, tool'),
    ('_detail',"_fact_block(self.full.get(ident) or {}) or {}",'self, ident'),
    ('one_mode',"self.store_mode == 'single'"),
    ('prior_edits',"getattr(self, 'hr_carted_ever', set())"),
    ('ordered_steps',"[p for p in self.process if p.get('when') == 'order']"),
    ('numeric_cap',"isinstance(self.budget, (int, float))"),
]


def factor(src, through, omit=()):
    props=helpers=''
    counts={}
    for name,expression,*args in SPECS[:through]:
        if name in omit:
            continue
        assert not re.search(r'\b(?:def |self\.)'+name+r'\b',src),name
        if args:
            helpers+=f'def {name}({args[0]}):\n    return {expression}\n\n'
            target=f'{name}({args[0]})'
        else:
            props+=f'\n    @property\n    def {name}(self):\n        return {expression}\n'
            target='self.'+name
        pattern=r'(?<![\w.])'+re.escape(expression)+(r'(?! or )' if name in ('open_tool','_paging_key','_facts','_detail') else '')
        src,counts[name]=re.subn(pattern,target,src)
        assert counts[name]>=4,name
    assert src.count('class Runtime:\n')==1
    return src.replace('class Runtime:\n',helpers+'class Runtime:\n'+props),counts


def prove(src, changed, counts):
    return views.prove(src,changed,counts)


if __name__=='__main__':
    src=Path(sys.argv[1]).read_text()
    for i,desc in enumerate(SPECS,1):
        variant,counts=factor(src,i)
        print(i,desc[0],len(variant.encode()),counts[desc[0]],flush=True)
    assert prove(src,variant,counts)
