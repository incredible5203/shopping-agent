"""Local isolated model and store transports from the frozen review."""
from pathlib import Path
import json,csv,lzma,sys,io,re
from collections import Counter
from copy import deepcopy
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe9 as o
sys.path.insert(0,str(o.HERE.parent/'v8'))
import exercise8 as x
from base8 import p,h,d,m,prior,w
import stores8 as s,limits8 as l,boundaries8 as b,panel8 as f,notice8 as n,extra8 as ext
def records(name):
    with (o.HERE/name).open() as fp:return list(csv.DictReader(fp))
def packed(name):
    return lzma.decompress((o.HERE/name).read_bytes()).decode()
