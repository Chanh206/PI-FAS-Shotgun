#!/usr/bin/env python3
import csv, statistics, subprocess, sys
from pathlib import Path

sample, amr_path, bam_path, output, table_dir = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5])
fields = ["sample", "gene", "class", "subclass", "contig", "start", "stop", "length_bp",
          "overlapping_alignments", "mean_depth", "median_depth", "min_depth", "max_depth",
          "breadth_1x_pct", "breadth_5x_pct", "breadth_10x_pct"]
rows = []
with amr_path.open() as handle:
    hits = [r for r in csv.DictReader(handle, delimiter="\t") if (r.get("Type") or r.get("Element type")) == "AMR"]
for hit in hits:
    contig, start, stop = hit["Contig id"], int(hit["Start"]), int(hit["Stop"])
    lo, hi = sorted((start, stop)); region = f"{contig}:{lo}-{hi}"
    proc = subprocess.run(["samtools", "depth", "-aa", "-r", region, str(bam_path)], check=True, text=True, capture_output=True)
    depths = [int(line.split("\t")[2]) for line in proc.stdout.splitlines()]
    length = hi - lo + 1
    if len(depths) < length: depths += [0] * (length - len(depths))
    depth_file = table_dir / f"{sample}.{hit['Element symbol']}.{contig}.{lo}-{hi}.depth.tsv"
    depth_file.write_text("position\tdepth\n" + "\n".join(f"{lo+i}\t{d}" for i, d in enumerate(depths)) + "\n")
    alignments = int(subprocess.check_output(["samtools", "view", "-c", str(bam_path), region], text=True).strip())
    breadth = lambda n: round(100 * sum(d >= n for d in depths) / length, 3) if length else 0
    rows.append({"sample": sample, "gene": hit["Element symbol"], "class": hit.get("Class", ""),
                 "subclass": hit.get("Subclass", ""), "contig": contig, "start": lo, "stop": hi,
                 "length_bp": length, "overlapping_alignments": alignments,
                 "mean_depth": round(sum(depths)/length, 3), "median_depth": statistics.median(depths),
                 "min_depth": min(depths, default=0), "max_depth": max(depths, default=0),
                 "breadth_1x_pct": breadth(1), "breadth_5x_pct": breadth(5), "breadth_10x_pct": breadth(10)})
with output.open("w", newline="") as handle:
    writer = csv.DictWriter(handle, fields, delimiter="\t"); writer.writeheader(); writer.writerows(rows)

