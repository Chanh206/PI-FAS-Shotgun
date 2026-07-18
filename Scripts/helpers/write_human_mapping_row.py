#!/usr/bin/env python3
import csv, sys
from pathlib import Path

path, sample = Path(sys.argv[1]), sys.argv[2]
total, mapped, mapq30, proper = map(int, sys.argv[3:7])
pct = lambda n: round(100 * n / total, 5) if total else 0
proper_pct = pct(proper)
if proper_pct >= 0.1:
    interpretation = "supported_human_DNA"
elif proper_pct >= 0.01:
    interpretation = "weak_human_signal"
else:
    interpretation = "not_supported_as_substantial_human_DNA"
row = [sample, total, mapped, pct(mapped), mapq30, pct(mapq30), proper, proper_pct, interpretation]
with path.open("a", newline="") as handle:
    csv.writer(handle, delimiter="\t").writerow(row)

