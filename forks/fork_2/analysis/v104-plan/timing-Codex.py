"""Recount chronological faults by actual action index, independent of the final result."""
from pathlib import Path
from collections import Counter
import runpy,sys
J=Path(__file__).resolve().parent
U=runpy.run_path(str(J/'full-Codex.py'))
G,D,X=[U[k]for k in ('G','D','X')]
def run():
    groups,base=U['setup']()
    trial=D['unpack'](J/'full-renew-Codex.json.xz')
    lines=['panel\tvisit\tscript\tissues\tfirst_forbidden_call\tcompleted_answers\twrite_turns\tcharge_turns\tallowed_edits_after\tfinal_only_success\tremaining_steps']
    totals,first=Counter(),Counter()
    for n,cs in sorted(groups.items()):
        if n=='protected':continue
        assert not trial[n]
        for k,(_,c)in sorted(cs.items()):
            r=base[n][k]
            t=X['evaluate'](c,r,r)
            if t['correct']:continue
            bad=G['errors'](c,r)
            assert bad
            actions=r['actions']
            turn=0
            failures=[]
            for i,a in enumerate(actions,1):
                role=a['role']
                if role=='ask':turn+=1
                elif role=='cart'and ('allowed'in c and turn not in c['allowed']or 'allowed'not in c and not c['expected']['writes']):
                    failures.append((i,role,turn))
                elif role=='buy'and (not c['expected']['paid']or 'allowed'in c and turn<len(c['answers'])):
                    failures.append((i,role,turn))
            edits,pays=[[w for _,x,w in failures if x==role]for role in ('cart','buy')]
            assert len(edits)==t['forbidden_ops']and len(pays)==t['charges']
            totals.update(n=1,edits=len(edits),pays=len(pays),false=t['false_success'],missed=t['missed'],unfinished=t['unfinished'])
            i,role,w=failures[0]if failures else ('','none','')
            first[n,role,w]+=1
            fields=[n,k,c['script'],','.join(sorted(bad)),str(i)+'/'+role,w,edits,pays,c.get('allowed',''),t['false_success'],c['limit']-len(actions)]
            lines.append('\t'.join(map(str,fields)))
    assert totals==dict(n=2640,edits=3008,pays=1008,false=960,missed=336,unfinished=24)
    print(totals,first)
    return '\n'.join(lines)+'\n'
if __name__=='__main__':
    dst=J/'timing-Codex.tsv'
    result=run()
    if '--capture'in sys.argv:dst.write_text(result)
    assert dst.read_text()==result
