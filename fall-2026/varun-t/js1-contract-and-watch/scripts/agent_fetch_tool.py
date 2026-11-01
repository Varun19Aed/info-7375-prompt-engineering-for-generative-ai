#!/usr/bin/env python3
"""The single command the agent action surface may run: fetch ONE posting from the allow-listed Greenhouse host.

    python scripts/agent_fetch_tool.py fetch-posting --board gitlab --posting-id <id> --out posting.json

It has no host or URL option; see jobagent/action_surfaces.py. Set AGENT_TOOL_LOG to append an access log.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jobagent.action_surfaces import tool_main

if __name__ == "__main__":
    sys.exit(tool_main())
