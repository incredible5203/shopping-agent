# Compare my suite outputs v14 vs v15 check by check; also compare with the builder's recorded suite table.
import glob, os, sys, re, difflib
sys.dont_write_bytecode = True
S='/tmp/claude-1001/s/316611170844/scratchpad/v15wf/g1-code/suite/out/'
REC='/work/_tensor/oro/private/oro/forks/fork_2/analysis/v15-build/out/suite_v14_v15.txt'
rec={}
for line in open(REC):
    m=re.match(r'(\S+)\s+(identical|DIFFERENT)\s*\|', line)
    if m: rec[m.group(1)]=m.group(2)
names=sorted({os.path.basename(f).split('.',1)[1].rsplit('.out',1)[0] for f in glob.glob(S+'v1[45].*.out')})
def norm(t):
    t=re.sub(r'/work/_tensor/oro/private/oro/forks/fork_2/agent_v1[45]\.py','AGENT',t)
    t=re.sub(r'\b\d+\.\d+s\b','Ns',t)
    return t
same=diff=0
for n in names:
    a=S+f'v14.{n}.out'; b=S+f'v15.{n}.out'
    if not (os.path.exists(a) and os.path.exists(b)): print(f'{n:22s} MISSING'); continue
    ta=norm(open(a).read()); tb=norm(open(b).read())
    st='identical' if ta==tb else 'DIFFERENT'
    same+=st=='identical'; diff+=st!='identical'
    last=[l for l in tb.strip().splitlines() if l.strip()]
    tail=(last[-2] if len(last)>1 and last[-1].startswith('exit') else last[-1])[:90] if last else ''
    print(f'{n:22s} {st:9s} | recorded: {rec.get(n,"?"):9s} | v15: {tail} [{last[-1] if last else ""}]')
    if st=='DIFFERENT':
        for x in list(difflib.unified_diff(ta.splitlines(), tb.splitlines(), 'v14','v15', lineterm='', n=0))[:14]: print('      '+x[:230])
print('checks', len(names), 'identical', same, 'different', diff)
