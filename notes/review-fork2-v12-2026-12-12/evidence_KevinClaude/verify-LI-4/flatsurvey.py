import sys, json, collections, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-4')
import loadr, fullcount_lib as F
IDRE = F.IDRE
for race in ('r49', 'r50', 'r51'):
    for who in ('train', 'sasu_v8'):
        vid = dict(loadr.agents(race)).get(who)
        if not vid: continue
        keysets = collections.defaultdict(collections.Counter)
        nested = collections.Counter()
        for val, b in loadr.episodes(race, vid):
            for s in b.get('interaction') or []:
                for c in s.get('calls') or []:
                    def walk(x, depth=0):
                        if depth > 6: return
                        if isinstance(x, dict):
                            if any(isinstance(v, str) and IDRE.match(v.strip()) for v in x.values()):
                                has_nested = any(isinstance(v, dict) and len(F.scalars(v)) >= 2 for v in x.values())
                                keysets[(val[:8], c.get('tool_name'))][(tuple(sorted(x.keys())), has_nested)] += 1
                            for v in x.values(): walk(v, depth + 1)
                        elif isinstance(x, list):
                            for v in x: walk(v, depth + 1)
                        elif isinstance(x, str):
                            got = F.parse_str(x)
                            if got:
                                ident, fields = got
                                keysets[(val[:8], c.get('tool_name'))][(tuple(sorted(fields.keys())), 'str')] += 1
                    walk(c.get('observation'))
        print('==', race, who)
        for k, cnt in sorted(keysets.items()):
            (keys, flag), n = cnt.most_common(1)[0]
            print('  ', k, n, flag, len(keys), keys[:14])
