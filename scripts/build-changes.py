#!/usr/bin/env python3
"""Write a bounded, local summary of commits included in this exact build."""
from pathlib import Path
import subprocess
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: build-changes.py NEW_OUTPUT_FILE")
subjects = subprocess.check_output(
    ["git", "log", "--no-merges", "-3", "--format=%s", "HEAD"], text=True
).splitlines()
with Path(sys.argv[1]).open("x", encoding="ascii") as output:
    for subject in subjects:
        clean = "".join(c if 32 <= ord(c) <= 126 else "?" for c in subject)
        output.write(clean[:180] + "\n")
