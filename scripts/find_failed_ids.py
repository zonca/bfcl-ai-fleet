#!/usr/bin/env python3
"""Scan BFCL result files for one or more models and write
test_case_ids_to_generate.json with the entries whose generation failed
("Error during inference"), so they can be regenerated with
`bfcl generate --run-ids --allow-overwrite`.

Usage: find_failed_ids.py <BFCL_PROJECT_ROOT> <model>[,model2,...]
Exit code 0 if there is anything to regenerate, 1 otherwise.
"""
import json
import sys
from pathlib import Path

root = Path(sys.argv[1]).expanduser()
models = sys.argv[2].split(",")
failed = {}
for model in models:
    mdir = root / "result" / model.replace("/", "_")
    if not mdir.is_dir():
        continue
    for f in mdir.rglob("*_result.json"):
        if "prereq" in f.name:
            continue
        category = f.name.removeprefix("BFCL_v4_").removesuffix("_result.json")
        for line in open(f):
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "Error during inference" in str(entry.get("result", "")):
                failed.setdefault(category, []).append(entry["id"])

failed = {k: sorted(set(v)) for k, v in failed.items()}
out = root / "test_case_ids_to_generate.json"
if failed:
    out.write_text(json.dumps(failed, indent=2))
    total = sum(len(v) for v in failed.values())
    print(
        f"{total} failed entries to regenerate: "
        + json.dumps({k: len(v) for k, v in failed.items()})
    )
    sys.exit(0)
print("no failed entries")
sys.exit(1)
