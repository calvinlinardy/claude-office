#!/usr/bin/env python3
"""Receptionist helper: paste ListAgents 'Remote Control' rows on stdin -> data/remote.json.
Row format:  <name> [<ref>]  ·  Remote Control  ·  <status>"""
import json, re, sys, time, os
rows = []
for line in sys.stdin:
    m = re.match(r'\s*(.+?) \[([0-9a-f]+)\]\s+·\s+Remote Control\s+·\s+(\w+)', line)
    if m: rows.append({"name": m.group(1), "ref": m.group(2), "status": m.group(3)})
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "remote.json")
json.dump({"updatedAt": int(time.time() * 1000), "source": "receptionist via ListAgents", "sessions": rows}, open(out, "w"), indent=2)
print(f"{len(rows)} remote sessions, {sum(r['status'] != 'offline' for r in rows)} active")
