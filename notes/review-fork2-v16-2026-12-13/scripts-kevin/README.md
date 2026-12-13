# Assessment outputs (v16 reviews)

The race-52 replay inputs rebuilt from the public harvest with the current engine:

    bash forks/fork_2/analysis/e2-judge/replay/run_pipeline.sh 52 RAW52 WORK v12
    (in WORK) python3 -I -B forks/fork_2/analysis/v14-candidates/field_silent.py 52 v13
    (in WORK) python3 -I -B forks/fork_2/analysis/v14-candidates/field_silent.py 52 v14 v14=forks/fork_2/agent_v14.py

The outputs are `field_own52_v12.out` (E2-2), `field_silent52_v13.out` and `field_silent52_v14.out` (gate 3; v13 and
v14 identical).
