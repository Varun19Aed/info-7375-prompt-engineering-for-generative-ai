#!/usr/bin/env python3
"""PreToolUse hook for the agent action surface: permits exactly one Bash command (the fetch tool) and blocks the rest.

Reads the hook event JSON on stdin; exit 0 = allowed, exit 2 = blocked (every error also blocks). See jobagent/action_surfaces.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jobagent.action_surfaces import guard_main

if __name__ == "__main__":
    sys.exit(guard_main())
