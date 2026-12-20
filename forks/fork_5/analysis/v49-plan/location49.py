"""Replay strict line traces and retain unmodified observations for both sources."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial49 import *
from routes47 import ex38
def run():
    data={}
    for k in ('paths36','paths37','paths38'):
        data[k]={}
        for a in ('B',FINAL):
            row=ex38.normalize(ex38.test(trial(a),k))
            data[k][a]=row
            print(k,a,ex38.digest(k,row),flush=True)
    return data
if __name__=='__main__':write('locations.json.xz',run())
