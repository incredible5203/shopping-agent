#!/bin/bash
# R17 round 2: build every round-2 input in r2/ and copy the family adjudicators with round-2 paths.
# usage: r2_prepare.sh TESTS_RUN_NAME HIST_RUN_NAME   (e.g. release-tests-4 release-historical-2)
set -euo pipefail
R=/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication
ROOT=/work/_tensor/oro/private/oro
P=$ROOT/notes/six-candidate-r17-remediation/paired
T=$P/$1; H=$P/$2; D=$R/r2
mkdir -p $D
cd $ROOT
# current identities from the working tree (must equal the run's current commit; checked by the caller)
ids=$(python3 - <<'EOF'
import re
m = {}
for f in ['implementations/single_precision/agent.py', 'implementations/single_precision/alternate.py', 'implementations/multi_optimizer/agent.py',
          'implementations/multi_optimizer/alternate.py', 'implementations/mixed_adaptive/agent.py', 'implementations/mixed_adaptive/alternate.py']:
    m[f] = re.search(r"IMPLEMENTATION_ID = ['\"]([^'\"]+)['\"]", open(f).read()).group(1)
print(';'.join(f'{k}={v}' for k, v in m.items()))
EOF
)
echo "current identities: $ids"
# scanners with round-2 identities
python3 - "$ids" <<'EOF'
import re, sys
R = '/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication'
ids = dict(x.split('=') for x in sys.argv[1].split(';'))
s = open(R + '/scan17_tests.py').read()
for f, ident in ids.items():
    s = re.sub(r'"%s": "[^"]+"' % re.escape(f), '"%s": "%s"' % (f, ident), s)
open(R + '/r2/scan17_tests.py', 'w').write(s)
h = open(R + '/scan17_hist.py').read()
h = re.sub(r"CUR = \{[^}]*\}", 'CUR = {' + ', '.join(repr(v) for v in ids.values()) + '}', h, flags=re.S)
open(R + '/r2/scan17_hist.py', 'w').write(h)
EOF
cp $R/digest17.py $R/replaydiff17.py $R/hdigest17.py $R/hconsole17.py $R/markers17.py $R/verdict_capture17.py $D/
# round-2 inputs
nice python3 -I $D/digest17.py $T $D/digest-tests.jsonl
nice python3 -I $D/replaydiff17.py $T $D/replay-diffs.txt
if [ -f $H/comparison.json ]; then
nice python3 -I $D/hdigest17.py $H $D/hdigest.jsonl
nice python3 -I $D/hconsole17.py $H $D/hconsole.txt
nice python3 -I $D/markers17.py $H $D/markers-hist.json
fi
nice python3 -I $D/markers17.py $T $D/markers-tests.json
[ -f $H/comparison.json ] && python3 - $H $D/hist-family.json <<'EOF'
import json, re, sys
SEL = {'SINGLE': r"kevin-probes/r11-7a65782/S[01]/|kevin-probes/r1[2-7]-[0-9a-f]+/(review-single|rerun/r1[45]single_patched|forensics/single)/|wesley-probes/round[0-9]+-[0-9a-f]+/single/|wesley-probes/round2[01]-[0-9a-f]+/live/(single_|perturb_S|unit_relabel|sanctioned)|anthony-probes/r1[5-7]-[0-9a-f]+/(single|r15-rerun/single|r16-rerun/single)/|wesley-round4-2026-12-03/single|wesley-reply-2026-12-04/single|zero-score-analysis/single/|anthony-probes/r16-497a90f0/live/",
       'MULTI': r"kevin-probes/r11-7a65782/M[01]/|kevin-probes/r1[2-7]-[0-9a-f]+/(review-multi|forensics/multi)/|wesley-probes/round[0-9]+-[0-9a-f]+/multi/|wesley-probes/round2[01]-[0-9a-f]+/live/(multi_|perturb_M|ideal_multi|sanctioned)|anthony-probes/r1[5-7]-[0-9a-f]+/multi/|wesley-round2-2026-12-03/optimizer|wesley-reply-2026-12-04/multi|wesley-round4-2026-12-03/multi|zero-score-analysis/multi/",
       'MIXED': r"kevin-probes/r11-7a65782/X[01]/|kevin-probes/r1[2-7]-[0-9a-f]+/(review-mixed|forensics/mixed)/|wesley-probes/round[0-9]+-[0-9a-f]+/mixed/|wesley-probes/round2[01]-[0-9a-f]+/live/mixed_|anthony-probes/r1[5-7]-[0-9a-f]+/mixed/|wesley-round4-2026-12-03/mixed|zero-score-analysis/mixed/|r17_live_matrix",
       'RESERVE': r"anthony-probes/r17-reserve-verification/scripts/"}
def fam(s):
    if re.search(SEL['RESERVE'], s): return 'RESERVE'
    for f in ('SINGLE', 'MULTI', 'MIXED'):
        if re.search(SEL[f], s): return f
    return 'CROSS'
c = json.load(open(sys.argv[1] + '/comparison.json'))
json.dump({r['key']: fam(r['script']) for r in c['records']}, open(sys.argv[2], 'w'))
EOF
# family adjudicators with round-2 run paths (inputs/outputs relative to r2/)
for f in adjudicate_tests_single.py adjudicate_tests_multi.py adjudicate_tests_mixed.py adjudicate_tests3_assessment.py \
         adjudicate_hist_single.py adjudicate_hist_multi.py adjudicate_hist_MIXED.py adjudicate_hist_reserve.py; do
  sed -e "s#release-tests-2#$1#g" -e "s#release-tests-3#$1#g" -e "s#'/release-historical/'#'/$2/'#g" \
      -e "s#paired/release-historical\\b#paired/$2#g" -e "s#'/release-historical'#'/$2'#g" -e "s#paired/release-historical\"#paired/$2\"#g" \
      $R/$f > $D/$f
done
# round-1 current identities -> round-2 current identities inside the copied family adjudicators
python3 - "$ids" <<'PYEOF'
import glob, sys
D = '/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2'
ids = dict(x.split('=') for x in sys.argv[1].split(';'))
old = {'implementations/single_precision/agent.py': 'single_precision.verification_fsm.v22',
       'implementations/single_precision/alternate.py': 'single_precision.obligation_graph.v20',
       'implementations/multi_optimizer/agent.py': 'multi_optimizer.constraint_table.v21',
       'implementations/multi_optimizer/alternate.py': 'multi_optimizer.basket_frontier.v19',
       'implementations/mixed_adaptive/agent.py': 'mixed_adaptive.orchestrator.v21',
       'implementations/mixed_adaptive/alternate.py': 'mixed_adaptive.transaction_workflow.v19'}
for path in glob.glob(D + '/adjudicate_*.py'):
    s = open(path).read()
    for f, o in old.items():
        if ids[f] != o:
            s = s.replace("'" + o + "'", "'" + ids[f] + "'").replace('"' + o + '"', '"' + ids[f] + '"')
    open(path, 'w').write(s)
print({f: (old[f], ids[f]) for f in old if ids[f] != old[f]})
PYEOF
grep -n "release-tests-\|release-historical" $D/adjudicate_*.py | grep -v "^.*:.*#" | cut -c1-160 | head -30
for x in single-work mixed-work multi-work hist-single-work hist-mixed-work multi-hist-work reserve-work tests3-assess-work; do
  [ -d $R/$x ] && [ ! -e $D/$x ] && cp -r $R/$x $D/$x
done
echo prepared
