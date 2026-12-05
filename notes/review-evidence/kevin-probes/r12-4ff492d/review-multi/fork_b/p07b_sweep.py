"""p07b: TF6 with the team's declared-complete search (tests/r3_tf6_world shape) and the team adapter;
sweep max_steps for normal/stockout/red_oos, both agents; print stop reasons and step usage."""
import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/fork_b')
from tf6_public import PublicTF6, run
for agent in ('M0', 'M1'):
    for scenario in ('normal', 'stockout', 'red_oos'):
        for ms in (30, 16, 15, 14, 13, 12, 10, 9, 8, 7):
            w = PublicTF6(scenario, 'toy', public=False, max_steps=ms)
            r = run(agent, w)
            print(f"{agent} {scenario:8s} max_steps={ms:2d} -> {r['outcome']:16s} steps={r['steps']:2d} blocked={r['blocked'][-1:]} err={r['err']} acts={r['acts']}")
