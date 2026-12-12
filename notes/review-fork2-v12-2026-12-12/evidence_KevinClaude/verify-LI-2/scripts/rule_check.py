# Per run65 episode: the agent's own trace (cost, guess, loop_room at plan_light) with the plan prompt size from the
# call log; recompute the v12 rule and the v0 (R-M1-era, pre P-cost) rule. Read only.
import json, glob, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import plan_calls as PC
CEIL = min(0.8 * cap / n - 0.0067 for cap, n in ((2.0, 30), (5.0, 90)))
print('SPEND_CEILING', round(CEIL, 6))
run = sys.argv[1] if len(sys.argv) > 1 else 'run65-f2v12-basket4-subject'
eps = PC.per_episode(run)
models_before = {}
for x in PC.rows(run):
    ep = x['episode']
    if ep not in models_before:
        models_before[ep] = []
    if PC.is_plan(x):
        models_before[ep].append('PLAN')
    elif 'PLAN' not in models_before[ep]:
        models_before[ep].append((x.get('model') or '').split('/')[-1])
for p in sorted(glob.glob(f'{PC.BASE}/{run}/events/*.json')):
    d = json.load(open(p))
    tr = [e for e in d if isinstance(e, dict) and e.get('kind') == 'plan_light']
    ep = 'X0:' + os.path.basename(p)[3:-5]
    plan = eps[ep]['plans'][0]
    chars = plan['chars']
    for t in tr:
        g12 = (chars * 1e-6 + 0.012) * 1.25
        g0 = chars * 1.8e-6 * 1.25
        left = round(t['loop_room'] / 0.00015)
        print(f"{ep[3:16]} chars {chars} trace cost {t['cost']} guess {t['guess']} room {t['loop_room']} (left~{left}) | v12 guess {g12:.4f} sum {t['cost']+g12+t['loop_room']:.4f} -> {'LIGHT' if t['cost']+g12+t['loop_room']>CEIL else 'HEAVY'} | v0 guess {g0:.4f} sum {t['cost']+g0+t['loop_room']:.4f} -> {'LIGHT' if t['cost']+g0+t['loop_room']>CEIL else 'HEAVY'} | no-room sum v12 {t['cost']+g12:.4f} | calls before plan: {sorted(set(m for m in models_before[ep][:models_before[ep].index('PLAN')]))}")
