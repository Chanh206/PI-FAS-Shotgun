#!/usr/bin/env python3
"""Verify every record in paired gzip FASTQ files has the same normalized ID."""
import csv, gzip, sys
from itertools import zip_longest
from pathlib import Path

r1, r2, sample, output = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
count = 0; mismatches = 0; truncated = False
with gzip.open(r1, "rt") as a, gzip.open(r2, "rt") as b:
    while True:
        rec1 = [a.readline() for _ in range(4)]
        rec2 = [b.readline() for _ in range(4)]
        if not rec1[0] and not rec2[0]: break
        if not all(rec1) or not all(rec2): truncated = True; break
        id1 = rec1[0].split()[0].removesuffix("/1")
        id2 = rec2[0].split()[0].removesuffix("/2")
        mismatches += id1 != id2
        count += 1
status = "PASS" if not truncated and mismatches == 0 else "FAIL"
with output.open("w", newline="") as handle:
    fields = ["sample", "pairs_checked", "id_mismatches", "truncated_record", "status"]
    writer = csv.DictWriter(handle, fields, delimiter="\t"); writer.writeheader()
    writer.writerow({"sample": sample, "pairs_checked": count, "id_mismatches": mismatches,
                     "truncated_record": str(truncated).lower(), "status": status})
if status != "PASS": raise SystemExit(1)

