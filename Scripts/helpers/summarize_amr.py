#!/usr/bin/env python3
import csv, sys
from pathlib import Path

step, sheet = Path(sys.argv[1]), Path(sys.argv[2])
with sheet.open() as handle:
    samples = [r["sample_id"] for r in csv.DictReader(handle, delimiter="\t") if r["run"] == "1"]

def assembly_stats(path):
    lengths, n = [], 0
    for line in path.read_text().splitlines():
        if line.startswith(">"):
            if n: lengths.append(n)
            n = 0
        else: n += len(line.strip())
    if n: lengths.append(n)
    lengths.sort(reverse=True); total = sum(lengths); running = 0; n50 = 0
    for length in lengths:
        running += length
        if running >= total / 2: n50 = length; break
    return len(lengths), total, n50, max(lengths, default=0)

assemblies, hits, all_fields = [], [], []
for sample in samples:
    fasta = step / "assemblies" / sample / "final.contigs.fa"
    if fasta.exists():
        count, total, n50, longest = assembly_stats(fasta)
        assemblies.append({"sample": sample, "contigs": count, "total_bp": total, "N50_bp": n50, "longest_bp": longest})
    result = step / "tables" / f"{sample}.amrfinder.tsv"
    if result.exists() and result.stat().st_size:
        with result.open() as handle:
            reader = csv.DictReader(handle, delimiter="\t")
            for row in reader:
                element_type = row.get("Element type", "") or row.get("Type", "")
                if element_type.upper() == "AMR":
                    item = {"sample": sample, **row}; hits.append(item)
                    for key in item:
                        if key not in all_fields: all_fields.append(key)

with (step / "tables" / "assembly_summary.tsv").open("w", newline="") as handle:
    fields = ["sample", "contigs", "total_bp", "N50_bp", "longest_bp"]
    writer = csv.DictWriter(handle, fields, delimiter="\t"); writer.writeheader(); writer.writerows(assemblies)
with (step / "tables" / "amr_hits_combined.tsv").open("w", newline="") as handle:
    fields = all_fields or ["sample", "status"]
    writer = csv.DictWriter(handle, fields, delimiter="\t", extrasaction="ignore"); writer.writeheader(); writer.writerows(hits)
