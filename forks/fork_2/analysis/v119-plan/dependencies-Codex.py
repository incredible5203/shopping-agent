"""Close field and call dependencies in both directions for each affected feature, preserving original owners."""
from pathlib import Path
from collections import defaultdict
import csv,json,sys,lzma,re
K=Path(__file__).resolve().parent
P=K.parent/'v118-build'
D=K/'final'
groups={
    'brief':'Request.read_request Request.items_of_brief Request.read_items Request.merge_twins Request.promote_wishes Request.bind_fits Request.unmix Request.written_quantity Request.needs_now',
    'authority':'Request.request_scope Runtime.order_pattern Runtime.opening_block Interview.send Interview.note_reply Interview.spoken CartGate.order_question CartGate.approval_context CartGate.approval_hold CartGate.reply_holds CartGate.refusal_stands',
    'pricing':'Request.read_limits Request.read_budget Request.record_spending Request.spending_hold CartGate.purchase_duty_hold Ending.cap_stop Ending.purchase_hold',
    'identity':'CatalogRows.absorb CatalogRows.closest_item CatalogRows.owner_of Interview.adopt_labels CartLines.line_owners CartLines.cart_account',
    'evidence':'CartFit.need_holds CartFit.need_stated CartFit.prop_pairs CartFit.line_faults CartCheck.review_requirement CartCheck.review_facts CartCheck.active_review Ending.assignments_fit',
    'effects':'SearchDepth.run_cart Runtime.act CartLines.note_cart Ending.ending_action Ending.check_payment_scope Ending.checkout_observed Ending.refresh_checkout Ending.whole_cart Ending.purchase_hold Loom.turns'}
def table(path,key):
    with path.open()as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
        assert len(rows)==len({r[key]for r in rows})
        return {r[key]:r for r in rows}
def split(row,key):return set(row[key].split(', '))-{'-',''}
def collect(folder):
    f=table(folder/'functions-Codex.tsv','scope')
    state=table(folder/'state-Codex.tsv','key')
    result={}
    for group,names in groups.items():
        anchors=set(names.split())
        assert anchors<=f.keys(),anchors-f.keys()
        roots=anchors|{s for s in f if any(s.startswith(n+'.<locals>.')for n in anchors)}
        uses=defaultdict(set)
        for key in roots:
            for field in ('reads','writes'):
                for name in split(f[key],field):uses[name].add((field,key))
        for name,row in state.items():
            for kind,field in [('functions_writing','writes'),('functions_reading','reads')]:
                for key in split(row,kind)&roots:uses[name].add((field,key))
        assert uses.keys()<=state.keys(),uses.keys()-state.keys()
        result[group]=dict(roots=sorted(roots),fields={key:dict(local=sorted([list(x)for x in use]),
            writers=sorted(split(state[key],'functions_writing')),readers=sorted(split(state[key],'functions_reading')))
            for key,use in uses.items()},calls={key:{attr:sorted(split(f[key],attr))for attr in ('callers_or_references','callees_or_references')}for key in roots})
    return result
def main(write=False):
    a=collect(P)
    b=collect(D)
    # Thirteen module strings and one new branch move nested lambda labels. Match siblings by source position.
    def lambdas(folder,offset):
        rows=defaultdict(list)
        for key in table(folder/'functions-Codex.tsv','scope'):
            for line,col in re.findall(r'<lambda@(\d+),(\d+)>',key):
                rows[int(line)-offset-int(bool(offset)and int(line)>8268)].append(int(col))
        return {k:sorted(set(v))for k,v in rows.items()}
    old,new=lambdas(P,0),lambdas(D,13)
    assert {k:len(v)for k,v in old.items()}=={k:len(v)for k,v in new.items()}
    def remap(m):
        line,col=map(int,m.groups())
        x=line-13-int(line>8268)
        return f'<lambda@{x},{old[x][new[x].index(col)]}>'
    b=json.loads(re.sub(r'<lambda@(\d+),(\d+)>',remap,json.dumps(b)))
    assert a==b
    data=json.dumps(a,sort_keys=True,separators=(',',':')).encode()
    file=K/'dependencies-Codex.json.xz'
    if write:file.write_bytes(lzma.compress(data,preset=3))
    assert lzma.open(file).read()==data
    print({k:(len(t['roots']),len(t['fields']))for k,t in a.items()})
if __name__=='__main__':main('--write'in sys.argv)
