"""Interleave frozen v8, source and distribution on the same simulated checkout workload."""
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns, process_time_ns
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolation as iso


def run():
    assert iso.CONTROL.read_bytes() == iso.v.base().encode()
    for path in iso.FILES.values():
        iso.builder.actual(path)
    paths = dict(base=iso.CONTROL, **iso.FILES)
    agents = {path: iso.d.f.load(path) for path in paths.values()}
    controls = iso.v.c.read(iso.builder.HERE/'out/isolation.json')['arms']
    samples = {key: {'elapsed': [], 'cpu': []} for key in iso.FILES}
    length = len(iso.PROBES) + len(iso.PROTECTED)
    order = list(paths)
    # Rotate the control and alternate direction. Exclude module loading and warm up each file.
    with patch.object(iso.d.f, 'load', agents.__getitem__):
        for turn in range(-1, 9):
            durations = {}
            start = turn % len(order)
            keys = order[start:] + order[:start]
            for label in (keys if turn%2 else reversed(keys)):
                wall, cpu = perf_counter_ns(), process_time_ns()
                rows = iso.observe(paths[label])
                durations[label] = dict(elapsed=perf_counter_ns()-wall, cpu=process_time_ns()-cpu)
                assert iso.d.digest(rows) == controls[label]['digest']
            if turn >= 0:
                for label in samples:
                    for metric, series in samples[label].items():
                        delta = durations[label][metric] - durations['base'][metric]
                        series.append(round(delta / length / 1e6, 4))
    medians = {k: {m: median(a) for m, a in row.items()} for k, row in samples.items()}
    return dict(cases_per_round=length, hashes={k: agents[p].source_digest for k,p in paths.items()}, paired_ms_per_case=samples, medians=medians,
                needs_review=any(row['elapsed']>20 or row['cpu']>20 for row in medians.values()))


if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True, indent=2))
