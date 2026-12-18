"""Shared read-only sources for the offline review."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe7 as o
sys.path[:0]=[str(o.HERE.parent/'v6'),str(o.HERE.parent/'v6-plan')]
import exercise6 as x, additions6 as add, matrix6 as m, paid6 as p, stress6 as s
from paid6 import h,d,w,prior
