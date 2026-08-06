import os
import re

search_terms = ["TODO", "FIXME", "HACK", "XXX"]

findings = {}

def scan_dir(target_dir):
    for root, dirs, files in os.walk(target_dir):
        if "__pycache__" in root or "node_modules" in root or ".next" in root:
            continue
        for file in files:
            if file.endswith(".py") or file.endswith(".ts") or file.endswith(".tsx"):
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                        lines = f.readlines()
                    for idx, line in enumerate(lines):
                        for term in search_terms:
                            if term in line:
                                if filepath not in findings:
                                    findings[filepath] = []
                                findings[filepath].append((idx + 1, term, line.strip()))
                except Exception as e:
                    pass

scan_dir("src")
scan_dir("apps/web/src")

print(f"Total files with production markers: {len(findings)}")
for path, items in list(findings.items())[:20]:
    print(f"\nFile: {path}")
    for line_no, term, content in items[:5]:
        print(f"  Line {line_no} [{term}]: {content}")
