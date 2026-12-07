"""Normalized console digests (adjudication aid only; never a success criterion).

Shared by run_paired.py and run_paired_historical.py. Strips the quarantine
header line, memory addresses, temporary paths and timing fields.
"""
from __future__ import annotations

import hashlib
import re

CONSOLE_RULES = [
    (re.compile(r'^\{"r1[56]_replay_script".*$', re.M), "<quarantine header>"),
    (re.compile(r"0x[0-9a-fA-F]{6,}"), "0x<addr>"),
    (re.compile(r"/tmp/\S+"), "<tmp>"),
    (re.compile(r"\bcpu=\d+(?:\.\d+)?s"), "cpu=<t>s"),
    (re.compile(r'("?(?:elapsed|seconds|duration|wall|took)[_a-z]*"?\s*[:=]\s*)-?\d+(?:\.\d+)?(?:e-?\d+)?'), r"\1<t>"),
    (re.compile(r"\b\d+\.\d+\s?(?:s|ms|sec)\b"), "<t>s"),
]


def console_digest(text: str) -> str:
    """Digest of stdout with process-specific noise removed (adjudication aid, never a success criterion)."""
    for pattern, replacement in CONSOLE_RULES:
        text = pattern.sub(replacement, text)
    return hashlib.sha256(text.encode()).hexdigest()
