"""Compare cached, recomputed and newly constructed ownership for changing inventories."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
M=runpy.run_path(str(K.parent/'v111-plan/race61/measure-Codex.py'))
def evaluate(m):
    def make():
        s=M['shop'](m,'Buy one paper cutter and one safety shield.')
        s.items=[m.Item('paper cutter','Cutters',1,[]),m.Item('safety shield','Shields',1,[])]
        return s
    def load(s,labels):
        s.rows={str(i):dict(category=v,name='Variant '+str(i),price=10+i)for i,v in enumerate(labels)}
        s.full=s.rows.copy()
        s.seen_order=list(s.rows)
        s.rows_rev+=1
        assert s.category_key()=='category'
        s.adopt_labels()
    def snap(s,label):
        return dict(label=label,nearest=s.closest_item(label),owner=s.owner_of(label),adopted=dict(s.adopted),
                    count=len(s.items),rev=s.rows_rev,owns=[s.owns(x,label)for x in s.items],
                    ids=[s.item_ids(i)for i in s.item_numbers()],
                    question=[bool(s.rows_by_weight([(label,'finish',2,['dull','bright'])],n))for n in s.item_numbers()])
    out={}
    for name,left,right in [
        ('unchanged',['Cutters','Workshop'],['Cutters','Workshop']),
        ('repeat-after-growth',['Cutters','Workshop'],['Cutters','Workshop','Shields']),
        ('same-count-relabel',['Cutters','Workshop'],['Shields','Workshop']),
        ('unambiguous',['Cutters','Shields'],['Shields','Cutters'])]:
        s=make()
        load(s,left)
        before=snap(s,left[1])
        load(s,right)
        stale=snap(s,right[1])
        s.owners_seen.clear()
        partial=snap(s,right[1])
        s.adopted.clear()
        s.adopt_labels()
        refreshed=snap(s,right[1])
        other=make()
        load(other,right)
        fresh=snap(other,right[1])
        assert refreshed==dict(fresh,rev=refreshed['rev'])
        assert (stale!=refreshed)==(name in ('same-count-relabel','repeat-after-growth'))
        assert partial==stale
        out[name]=dict(first=before,retained=stale,memo_only=partial,recomputed=refreshed,fresh=fresh)
    for name in ('stable','reverse','shelf-swap','append'):
        s=make()
        load(s,['Cutters','Shields'])
        before=snap(s,'Cutters')
        if name=='reverse':s.items.reverse()
        if name=='shelf-swap':s.items[0].shelf,s.items[1].shelf='Shields','Cutters'
        if name=='append':s.items.append(m.Item('gloves','Gloves',1,[]))
        retained=snap(s,'Cutters')
        s.owners_seen.clear()
        corrected=snap(s,'Cutters')
        assert (retained!=corrected)==(name in ('reverse','shelf-swap'))
        out[name]=dict(first=before,retained=retained,recomputed=corrected)
    return out
def main(q,out):
    result={k:evaluate(M['load'](q,k))for k in ('base','selected')}
    assert result['base']==result['selected']
    (out/'ownership-Codex.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    print([(k,v['retained']['owner'],v['recomputed']['owner'])for k,v in result['base'].items()])
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
