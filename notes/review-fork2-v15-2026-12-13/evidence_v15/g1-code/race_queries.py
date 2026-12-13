# Collect unique race task requests (races 49-52) and flag end-stage / choose-stage procedure wording.
import gzip, json, glob, re, sys, collections
sys.dont_write_bytecode = True
H='/work/_tensor/oro/harvest/'
races={'49':'race49-2026-12-10/raw','50':'race50-2026-12-11/raw','51':'race51-2026-12-12/raw','52':'race52-2026-12-13/raw2'}
END=re.compile(r"(before (you )?(end|close|wrap|finish|stop|leave|walk away|give up|abandon)\w*|(if|when|should) (nothing|no (product|item|option|listing|match))[^.]{0,80}\b(tell|let me know|explain|message|inform|say|report|notify|send)|(end|close|leave)\w* without (a )?(buying|purchase|order)[^.]{0,80}\b(tell|let me know|explain|message|inform))", re.I)
CHOOSE=re.compile(r"(before (you )?(choos|pick|select|decid|add|put|cart)\w*|(show|tell|list|present|run through)[^.]{0,40}\b(options|what the shelf|what('s| is) (on the shelf|available)))", re.I)
out=collections.OrderedDict()
for r,p in races.items():
    seen={}
    for f in glob.glob(H+p+'/feedback/*/*.json.gz'):
        try: b=json.load(gzip.open(f)); b=b.get('body',b)
        except Exception: continue
        t=b.get('task_id'); q=b.get('query') or ''
        if t and t not in seen: seen[t]=q
    e=[t for t,q in seen.items() if END.search(q)]; c=[t for t,q in seen.items() if CHOOSE.search(q)]
    print(f'race {r}: tasks {len(seen)}; end-procedure wording {len(e)}; choose-procedure wording {len(c)}')
    for t in e: 
        m=END.search(seen[t]); s=max(0,m.start()-80)
        print('   END', t, '...'+seen[t][s:m.end()+80].replace('\n',' ')+'...')
    for t in c[:40]:
        m=CHOOSE.search(seen[t]); s=max(0,m.start()-60)
        print('   CHOOSE', t, '...'+seen[t][s:m.end()+60].replace('\n',' ')+'...')
