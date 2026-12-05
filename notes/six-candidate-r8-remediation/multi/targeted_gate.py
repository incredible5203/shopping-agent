"""Focused unchanged specialist-parity and recorded-TF6 source gates."""
from pathlib import Path
import sys
import family_gate as F

if __name__=='__main__':
    if sys.argv[1]=='parity':F.run('source-parity',['tests/test_specialist_candidate_parity.py','-k','multi_optimizer'])
    elif sys.argv[1]=='tf6':F.run('source-tf6',['tests/test_r3_recorded_tf6.py','-k','multi_optimizer'])
    else:raise ValueError('unknown gate')
