#!/bin/bash
# usage: con.sh INV side [cut]
R=/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-historical
zcat $R/$2/$(printf %04d $1).stdout.gz | grep -v '^{"r17_replay_script"' | cut -c1-${3:-300}
