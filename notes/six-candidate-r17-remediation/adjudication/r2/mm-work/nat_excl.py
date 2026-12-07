import json, re
exec(open('neg_report.py').read().split("keys={(n,i)")[0])
for (run,side,n,i),v in sorted(res.items()):
    if ('test_natural_exclusion_and_one_of' in n or 'test_mislabelled_positive_claim' in n or 'test_one_of_members' in n) and 'alternate' in n and run=='release-tests-4':
        print(side, n.split('::')[1], i, ids(v[0]), v[2], v[3], v[1][:2])
