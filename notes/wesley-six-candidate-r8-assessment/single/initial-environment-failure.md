# Initial environment failure

Three first launch attempts (source, artifact and v9 of R14-S1) stopped before any episode because the default Python environment could not import `requests` in the upstream proxy module. Their `*-missing-deps.invocation.json` records are retained. The successful launches use the previously installed offline dependencies through `PYTHONPATH=/tmp/oro-private-test-deps`; no dependency installation or network request was performed.

The first source R14-S3 recording stopped on the recorder's relative-path assumption when a deliberately loaded historical control was located in `/tmp`. Its partial raw output and traceback remain in `source-r14_s3_heldout_property-recorder-first.*`. The new recorder preserves the absolute temporary path for historical controls. This is a recording failure, not a miner failure.
