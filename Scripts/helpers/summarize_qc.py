#!/usr/bin/env python3
"""Create compact QC TSV and an SVG without third-party Python packages."""
import csv, json, sys
from pathlib import Path

step = Path(sys.argv[1])
sheet = Path(sys.argv[2])
rows = []
with sheet.open() as handle:
    samples = [r["sample_id"] for r in csv.DictReader(handle, delimiter="\t") if r["run"] == "1"]
for sample in samples:
    path = step / "tables" / f"{sample}.fastp.json"
    if not path.exists():
        continue
    data = json.loads(path.read_text())
    before, after = data["summary"]["before_filtering"], data["summary"]["after_filtering"]
    filtering = data.get("filtering_result", {})
    reads_before, reads_after = before["total_reads"], after["total_reads"]
    rows.append({
        "sample": sample, "read_pairs_before": reads_before // 2,
        "read_pairs_after": reads_after // 2,
        "reads_before": reads_before, "reads_after": reads_after,
        "reads_retained_pct": round(100 * reads_after / reads_before, 3) if reads_before else 0,
        "bases_before": before["total_bases"], "bases_after": after["total_bases"],
        "q20_before_pct": round(100 * before["q20_rate"], 3),
        "q20_after_pct": round(100 * after["q20_rate"], 3),
        "q30_before_pct": round(100 * before["q30_rate"], 3),
        "q30_after_pct": round(100 * after["q30_rate"], 3),
        "gc_before_pct": round(100 * before["gc_content"], 3),
        "gc_after_pct": round(100 * after["gc_content"], 3),
        "mean_length_R1_before": before.get("read1_mean_length", "NA"),
        "mean_length_R2_before": before.get("read2_mean_length", "NA"),
        "mean_length_R1_after": after.get("read1_mean_length", "NA"),
        "mean_length_R2_after": after.get("read2_mean_length", "NA"),
        "duplication_rate_pct": round(100 * data.get("duplication", {}).get("rate", 0), 3),
        "insert_size_peak": data.get("insert_size", {}).get("peak", "NA"),
        "adapter_trimmed_reads": data.get("adapter_cutting", {}).get("adapter_trimmed_reads", 0),
        "low_quality_reads": filtering.get("low_quality_reads", 0),
        "too_many_N_reads": filtering.get("too_many_N_reads", 0),
        "too_short_reads": filtering.get("too_short_reads", 0),
    })

fields = list(rows[0]) if rows else ["sample", "status"]
with (step / "tables" / "qc_summary.tsv").open("w", newline="") as handle:
    writer = csv.DictWriter(handle, fields, delimiter="\t")
    writer.writeheader()
    writer.writerows(rows)

width, height = 760, max(260, 110 + len(rows) * 80)
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
         '<style>text{font:14px sans-serif}.title{font:bold 18px sans-serif}.before{fill:#94a3b8}.after{fill:#0f766e}</style>',
         '<rect width="100%" height="100%" fill="white"/><text x="20" y="30" class="title">Read retention after QC</text>',
         '<rect x="500" y="16" width="14" height="14" class="before"/><text x="520" y="29">before</text>',
         '<rect x="600" y="16" width="14" height="14" class="after"/><text x="620" y="29">after</text>']
for i, row in enumerate(rows):
    y = 70 + i * 80
    max_reads = max(row["reads_before"], 1)
    b, a = 600, 600 * row["reads_after"] / max_reads
    parts += [f'<text x="20" y="{y+17}">{row["sample"]}</text>',
              f'<rect x="120" y="{y}" width="{b:.1f}" height="22" class="before"/>',
              f'<rect x="120" y="{y+27}" width="{a:.1f}" height="22" class="after"/>',
              f'<text x="125" y="{y+17}" fill="white">{row["reads_before"]:,}</text>',
              f'<text x="125" y="{y+44}" fill="white">{row["reads_after"]:,} ({row["reads_retained_pct"]:.1f}%)</text>']
parts.append('</svg>')
(step / "plots" / "read_retention.svg").write_text("\n".join(parts))

# Preserve FastQC module PASS/WARN/FAIL calls in a machine-readable table.
import zipfile
fastqc_rows = []
for stage in ("raw", "clean"):
    for archive in sorted((step / "plots" / f"FastQC_{stage}").glob("*/*_fastqc.zip")):
        with zipfile.ZipFile(archive) as zf:
            summary_name = next(n for n in zf.namelist() if n.endswith("/summary.txt"))
            for line in zf.read(summary_name).decode().splitlines():
                status, module, filename = line.split("\t")
                fastqc_rows.append({"stage": stage, "file": filename, "module": module, "status": status})
with (step / "tables" / "fastqc_module_status.tsv").open("w", newline="") as handle:
    fields = ["stage", "file", "module", "status"]
    writer = csv.DictWriter(handle, fields, delimiter="\t"); writer.writeheader(); writer.writerows(fastqc_rows)
