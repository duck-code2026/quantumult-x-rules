"""Refresh jsDelivr for changed lists and remote snippets."""
import os
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from pathlib import Path
import json
import re
import subprocess

base = os.environ.get("PREVIOUS", "HEAD^")
if base == "0"*40:
    base = "HEAD^"
names = subprocess.check_output(
    ["git","diff","--name-only",base,"HEAD","--","rules","rewrite"],text=True
).splitlines()
targets = []
for name in names:
    if re.fullmatch(r"(?:rules/[a-zA-Z]+\.list|rewrite/[a-zA-Z]+\.snippet)",name) and Path(name).is_file():
        targets.append("@main/"+name)
        if name in ("rules/Global.list","rules/China.list"):
            targets.append("/"+name)

def refresh(path):
    url = "https://purge.jsdelivr.net/gh/duck-code2026/quantumult-x-rules"+path
    try:
        with urlopen(url,timeout=18) as response:
            report = json.load(response)
        if report.get("status") not in ("finished","pending"):
            raise ValueError("unexpected CDN result")
        print("Refresh requested",path)
    except Exception as exc:
        print(f"::warning::CDN refresh failed for {path}: {type(exc).__name__}")

with ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(refresh,targets))
