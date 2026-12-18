"""Inputs shared by the read-only post-v7 decision tests."""
import csv, json, sys, re
from collections import Counter
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe8 as o
sys.path[:0]=[str(o.HERE.parent/'v7'),str(o.HERE.parent/'v7-plan')]
import exercise7 as x, additional as add, panel7 as f, stores7 as z, boundaries7 as b, return7 as ret
from common7 import h,d,w,p,m,prior
def records(name):
    with (o.HERE/name).open() as stream:return list(csv.DictReader(stream))
