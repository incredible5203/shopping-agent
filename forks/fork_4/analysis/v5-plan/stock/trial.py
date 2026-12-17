"""Generate disposable duplicate-dispatch experiments from an unchanged working copy."""
from pathlib import Path

PATTERN = r'(?:(?:one of )?(?:the|your|this|that|one|both|all) (?:selected )?(?:items?|products?|listings?|pick|selection|choice) (?:is|has|are|have) (?:now |just )?(?:sold[ -]out|out of stock|run out|gone|unavailable))(?:[.,] (?:please )?(?:(?:choose|pick|select|find) (?:a replacement|another (?:item|one|product)|a (?:new|different) (?:item|one|product))|do not retry(?: this (?:order|purchase))?))?[.!]?'

def change(src,arm='next'):
    if arm=='v4':
        return src
    assert arm in ('next','sticky','broad','deny','surface')
    def insert(marker,extra):
        nonlocal src
        assert src.count(marker)==1
        src=src.replace(marker,marker+extra)
    insert('        self.sold_lines: Names = set()\n','        self.stale_order = None\n')
    insert('    def basket_ok(self):\n', '''        if self.stale_order and self.cart_lines==self.stale_order:
            return False
''')
    if arm!='sticky':
        insert('        self.env.safe_read = name in reads\n','        self.stale_order = None\n')
    pattern=PATTERN if arm!='deny' else PATTERN.split('(?:[.,]')[0]+'[.!]?'
    expr='re.fullmatch' if arm!='broad' else 're.search'
    plain="(o in (dict(ok=False,notice=t),dict(refusal=[t])) or any(o==dict(observation={k:True},refusal=[t]) for k in ('ok','fine','success','fine_flag','was_fine'))) and " if arm!='surface' else ''
    insert("                data['observation'] = self.unspelled(name, data.get('observation'))\n",f"""                if name==buy and order and not data.get('finished'):
                    o=data['observation']
                    t=self.spoken(o)
                    if {plain}{expr}(r'{pattern}',t.strip(),re.I):
                        self.stale_order = self.cart_lines.copy()
""")
    return src

if __name__=='__main__':
    import sys
    p=Path(sys.argv[1])
    raw=change(p.read_text())
    Path(sys.argv[2]).write_text(raw)
    print(len(raw.encode())-p.stat().st_size)
