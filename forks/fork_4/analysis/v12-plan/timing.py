"""Interleave frozen v11 and the disposable choice on the same simulated checkout controls."""
import json
from pathlib import Path
from statistics import median
import sys
import time
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'v10-plan'))
import probes as p
from anatomy12 import ARM, PIN, v

def run():
    assert (v.c.FORK/'agent_v11.py').read_bytes()==v.base().encode()
    agents={'v11':p.d.f.load(v.c.FORK/'agent_v11.py'),ARM:p.d.f.load(v.write(ARM))}
    assert agents['v11'].source_digest==v.PIN and agents[ARM].source_digest==PIN
    keys=[key for key in p.cases() if (key[0]=='missing' and key[2]=='standard' and key[3]==8)
          or (key[0]=='refresh' and key[2]=='standard' and key[-1]=='same')]
    assert len(keys)==21
    digests={}
    deltas={'elapsed':[],'cpu':[]}
    with patch.dict(p.d.OUTCOMES,p.RECEIPTS):
        for turn in range(-1,8):
            durations={}
            for arm in (list(agents) if turn%2 else list(reversed(agents))):
                tick,cpu=time.perf_counter_ns(),time.process_time_ns()
                rows=[p.observe(agents[arm],key) for key in keys]
                durations[arm]=dict(elapsed=time.perf_counter_ns()-tick,cpu=time.process_time_ns()-cpu)
                digest=p.d.digest(rows)
                assert digests.setdefault(arm,digest)==digest
            if turn>=0:
                for k,values in deltas.items():
                    values.append(round((durations[ARM][k]-durations['v11'][k])/1e6/len(keys),4))
    medians={k:round(median(series),4) for k,series in deltas.items()}
    return dict(paired_ms_per_case=deltas,medians=medians,cases=len(keys),digests=digests,
                sha256=PIN,baseline=v.PIN,needs_review=max(medians.values())>20)


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
