"""Session-wide registration of X2 in the R19 mixed-world set.

``tests/r19_x2_responders.py`` registers X2 (``implementations/mixed_adaptive/x2.py``) with its honest SCRIPTED
responders in ``r19_mixed_worlds.ENGINE_SLOTS`` when imported. Importing it here, before any test module is
collected, lets ``tests/test_six_candidate_r19_mixed_worlds.py`` parametrize X2 in every session and shard
without editing that frozen file.
"""
import r19_x2_responders  # noqa: F401  (registration at import)
