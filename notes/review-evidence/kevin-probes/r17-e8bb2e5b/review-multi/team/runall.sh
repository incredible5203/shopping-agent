#!/bin/sh
cd /work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-multi/team
for r in a_unit_complete_direct a_unit_plain_direct b_nounit_complete_direct b_nounit_plain_direct c_trolley_wesley_complete c_trolley_kevin_complete c_trolley_wesley_plain c_cart_wesley_complete f_false_complete_direct; do
  (timeout 3000 env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 teamlive.py $r > $r.out 2> $r.err) &
done
wait
echo done
