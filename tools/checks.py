#!/usr/bin/env python3
"""Runs the project's own checks: the commands under "checks" in .github/team.json. Used on GitHub."""
import subprocess
import sys
from pathlib import Path

from work import settings

root = Path(__file__).resolve().parent.parent
commands = settings(root).get("checks", [])
if not commands:
    print("This project has no checks of its own yet. Add them to .github/team.json.")
for command in commands:
    print(f"Running: {' '.join(command)}", flush=True)
    if subprocess.run(command, cwd=root).returncode:
        sys.exit(f"FAILED: {' '.join(command)}")
