# Historical diagnostic replay policy

The immutable starting inventory protects every original probe and raw output.
The published Kevin/Wesley/review archive currently contains 808 Python files.
The new runner inventories each file and its SHA-256, separates executable
drivers from imported helpers, definitions and aggregate/restoration scripts,
and records every attempted invocation in an exclusive new directory.

The reviewer restoration scripts are parsed as data and never executed.
Private implementation Git objects are exported to temporary directories using
their canonical `agent.py` or `alternate.py` names. This matters because the
historical MULTI harness selects the actual M0/M1 response protocol by filename;
a renamed M1 control is not a valid historical comparison. Every control export
has its Git specification and content hash in the child trace.

Each inspected driver runs in a fresh interpreter with a bounded timeout.
Python audit guards prohibit writes outside its temporary scratch directory,
network use, winner-source imports and subprocesses other than narrowly scoped
read-only private-source Git exports. The guard deliberately blocks a driver
that tries to overwrite a historical result, restore sources, spawn an external
runner or import a downloaded winner. Raw stdout, stderr, exact arguments,
return code, elapsed time and hashes are retained for every attempted job.
This is an isolated diagnostic workflow for trusted published private probes,
not an operating-system sandbox for arbitrary hostile programs.

Process completion is never counted as a shopper success. Some old probes are
printers, use obsolete synthetic contracts, expect missing historical fixtures,
or test static version strings. Missing dependencies, blocked effects, argument
requirements, assertion failures and timeouts remain separate outcomes. They
must not be merged into a semantic pass percentage. The release gates are the
independent native transaction assertions, protected legacy behavioral tests,
frozen positive/adverse acceptance cases and the entire rebuilt-artifact suite.
Family records adjudicate the actual reviewed shopper failures with current
and immutable-control traces. Diagnostic limitations and any unresolved valid
case remain explicit in the final remediation record.
