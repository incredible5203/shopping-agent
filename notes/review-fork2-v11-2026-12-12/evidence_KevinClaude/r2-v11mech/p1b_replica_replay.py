"""Part 1B: replay v8/v11 grounding offline on every real HEAR reading logged in fork_2's paid eval runs (calls.jsonl),
and check the offline v11 replay against the heard_ungrounded traces the agent itself recorded (events/*.json)."""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech')
import json, glob, re, collections, agents
EV='/work/_tensor/oro/private/oro/forks/fork_2/eval'
m8, m11 = agents.load('v8'), agents.load('v11')
HEAD = 'A shopping agent asked a shopper some qu'
QA = re.compile(r'^(\d+)\. \((about item (\d+)|about several items)(?:; the message asked about (\d+) things at once)?\) Q: (.*?)\nA: (.*?)(?=\n\d+\. \(|\Z)', re.S | re.M)
def parse_prompt(txt):
    items = re.findall(r'^item \d+: (.*)$', txt.split('ITEMS:', 1)[1].split('BUDGET NOW:', 1)[0], re.M)
    qa = txt.split('QUESTIONS AND ANSWERS:', 1)[1]
    sent, sizes = [], []
    for n, _, item, size, q, a in QA.findall(qa):
        sent.append((int(item) if item else 0, q.strip(), a.strip())); sizes.append(int(size) if size else 1)
    return items, sent, sizes
def content(c):
    try:
        t = c['response']['choices'][0]['message']['content']
        return json.loads(t[t.find('{'):t.rfind('}') + 1])
    except Exception:
        return None
tot = collections.Counter(); match = collections.Counter()
for run in sorted(glob.glob(EV + '/run*')):
    cf = run + '/calls.jsonl'
    if not glob.glob(cf): continue
    per_ep = collections.defaultdict(list)
    for line in open(cf):
        c = json.loads(line)
        msgs = c['request']['messages']; txt = msgs[-1]['content'] if isinstance(msgs[-1]['content'], str) else ''
        if not txt.startswith(HEAD): continue
        heard = content(c)
        if not isinstance(heard, dict): continue
        items, sent, sizes = parse_prompt(txt)
        if not sent: continue
        per_ep[c['episode']].append((items, sent, sizes, heard))
    if not per_ep: continue
    t = collections.Counter(); replay_drops = collections.defaultdict(list)
    for epi, calls in per_ep.items():
        for items, sent, sizes, heard in calls:
            nneeds = len([e for e in heard.get('needs') or [] if isinstance(e, dict)])
            t['readings'] += 1; t['needs'] += nneeds; t['free'] += len(heard.get('free') or []); t['drop'] += len(heard.get('drop') or [])
            e8 = agents.episode(m8, [(n, '', 1, []) for n in items]); e8.trace = []
            g8 = e8.grounded_needs(sent, json.loads(json.dumps(heard)))
            t['v8 needs dropped'] += nneeds - len(g8.get('needs') or [])
            e11 = agents.episode(m11, [(n, '', 1, []) for n in items]); e11.trace = []
            g11 = e11.grounded_needs(sent, json.loads(json.dumps(heard)), sizes=sizes)
            t['v11 needs dropped'] += nneeds - len(g11.get('needs') or [])
            t['v11 free dropped'] += len(heard.get('free') or []) - len(g11.get('free') or [])
            t['v11 drop dropped'] += len(heard.get('drop') or []) - len(g11.get('drop') or [])
            for x in e11.trace:
                if x.get('kind') == 'heard_ungrounded': replay_drops[epi] += x['dropped']
            for x in e8.trace:
                if x.get('kind') == 'heard_ungrounded': t['v8 trace fires'] += 1
            if nneeds - len(g11.get('needs') or []):
                kept = {e['need'] for e in g11.get('needs') or []}
                print('   v11 need drop', run.split('/')[-1], [e['need'] for e in heard['needs'] if e['need'] not in kept], '|', [s[2][:90] for s in sent])
    # compare with the run's own traces (only meaningful for v9+ runs, which ran this grounding)
    rec = collections.defaultdict(list)
    for f in glob.glob(run + '/events/*.json'):
        d = json.load(open(f))
        slot_task = f.split('/')[-1][:-5]
        for x in d if isinstance(d, list) else []:
            if isinstance(x, dict) and x.get('kind') == 'heard_ungrounded':
                rec[slot_task.replace('-t-', ':t-', 1)] += x['dropped']
    same = sum(1 for k in set(rec) | set(replay_drops) if sorted(rec.get(k, [])) == sorted(replay_drops.get(k, [])))
    print(run.split('/')[-1], dict(t), f'| episodes with recorded drops {len(rec)}, replay drops {len(replay_drops)}, identical drop lists {same}/{len(set(rec) | set(replay_drops))}')
