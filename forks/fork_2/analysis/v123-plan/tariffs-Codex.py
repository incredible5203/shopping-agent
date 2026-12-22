"""Send all 192 agent-entry tasks through the ordinary accounting layer at both tariffs."""
from pathlib import Path
import runpy,sys
K=Path(__file__).resolve().parent
T=runpy.run_path(str(K/'trials-Codex.py'))
def main(q,out,*arms):
    a=(K/'entry-Codex.py').read_text()
    b=(K/'validation-Codex.py').read_text()
    def cases(s):return s[s.index('    answers='):s.index('    rows=')]
    setup=cases(a)+"""    cases={key+'/'+str(tariff):dict(c,tariff=tariff)for key,c in cases.items()for tariff in (0.00015,0.005)}
"""
    env=T['T']['adapt'](K/'validation-Codex.py',[(cases(b),setup),("out,'validation'","out,'tariffs'")])
    env['main'](q,out,*arms)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
