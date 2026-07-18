#!/usr/bin/env python3
import csv, html, sys
from pathlib import Path

step, sheet = Path(sys.argv[1]), Path(sys.argv[2])
with sheet.open() as handle:
    samples = [r["sample_id"] for r in csv.DictReader(handle, delimiter="\t") if r["run"] == "1"]
combined, rates = [], []
for sample in samples:
    total_pairs = 0
    report = step / "tables" / f"{sample}.kraken2.report.tsv"
    unclassified = None
    if report.exists():
        for line in report.read_text().splitlines():
            cols = line.split("\t")
            if len(cols) >= 4 and cols[3].strip() == "U":
                unclassified = float(cols[0].strip())
                total_pairs = int(cols[1].strip())
                break
    paths = sorted((step / "tables").glob(f"{sample}.bracken.*.tsv"))
    paths = [p for p in paths if ".report." not in p.name]
    for path in paths:
        level = path.name.split(".")[-2]
        with path.open() as handle:
            taxa = list(csv.DictReader(handle, delimiter="\t"))
        taxa.sort(key=lambda x: float(x.get("fraction_total_reads", 0)), reverse=True)
        for rank, taxon in enumerate(taxa[:10], 1):
            estimated = int(float(taxon.get("new_est_reads", 0)))
            combined.append({"sample": sample, "taxonomic_level": level, "rank": rank,
                             "taxon": taxon.get("name", ""),
                             "taxonomy_id": taxon.get("taxonomy_id", ""),
                             "estimated_pairs": estimated,
                             "abundance_within_classified_pct": round(100 * float(taxon.get("fraction_total_reads", 0)), 4),
                             "abundance_of_all_clean_pairs_pct": round(100 * estimated / total_pairs, 4) if total_pairs else "NA"})
    rates.append({"sample": sample, "classified_pct": round(100 - unclassified, 3) if unclassified is not None else "NA",
                  "unclassified_pct": unclassified if unclassified is not None else "NA"})

for filename, rows, fields in [
    ("top_taxa.tsv", combined, ["sample", "taxonomic_level", "rank", "taxon", "taxonomy_id", "estimated_pairs", "abundance_within_classified_pct", "abundance_of_all_clean_pairs_pct"]),
    ("classification_summary.tsv", rates, ["sample", "classified_pct", "unclassified_pct"])]:
    with (step / "tables" / filename).open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fields, delimiter="\t")
        writer.writeheader(); writer.writerows(rows)

species = [r for r in combined if r["taxonomic_level"] == "S"]
display_by_sample = {sample: [r for r in species if r["sample"] == sample][:8] for sample in samples}
if not any(display_by_sample.values()):
    display_by_sample = {sample: [r for r in combined if r["sample"] == sample][:8] for sample in samples}
rate_by_sample = {r["sample"]: r for r in rates}

width = 1280
panel_heights = {sample: 108 + 42 * max(1, len(display_by_sample[sample])) for sample in samples}
height = 105 + sum(panel_heights.values()) + 24 * max(0, len(samples) - 1) + 30
plot_x, plot_w, value_x = 350, 590, 960
colors = ["#2563eb", "#0f766e", "#7c3aed", "#c2410c"]
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
         '<title id="title">Top taxa from Kraken2 and Bracken</title>',
         '<desc id="desc">Separate sample panels showing abundance within classified reads and abundance among all clean read pairs.</desc>',
         '''<style>
         text{font-family:Inter,"Segoe UI",Arial,sans-serif;fill:#172033}
         .title{font-size:25px;font-weight:700}.subtitle{font-size:13px;fill:#526174}
         .panel-title{font-size:18px;font-weight:700}.taxon{font-size:14px;font-style:italic}
         .value{font-size:13px;font-variant-numeric:tabular-nums}.tick{font-size:11px;fill:#64748b}
         .grid{stroke:#dbe4ee;stroke-width:1}.axis{stroke:#94a3b8;stroke-width:1}
         </style>''',
         '<rect width="100%" height="100%" fill="#ffffff"/>',
         '<text x="32" y="40" class="title">Taxonomic screen — Bracken abundance</text>',
         '<text x="32" y="66" class="subtitle">Bars use abundance within the classified fraction; labels retain abundance among all clean pairs.</text>']

y0 = 88
for panel_i, sample in enumerate(samples):
    rows = display_by_sample[sample]
    ph = panel_heights[sample]
    color = colors[panel_i % len(colors)]
    rate = rate_by_sample.get(sample, {})
    classified = rate.get("classified_pct", "NA")
    unclassified = rate.get("unclassified_pct", "NA")
    parts += [f'<rect x="24" y="{y0}" width="1232" height="{ph}" rx="12" fill="#f8fafc" stroke="#dbe4ee"/>',
              f'<circle cx="48" cy="{y0+30}" r="6" fill="{color}"/>',
              f'<text x="63" y="{y0+36}" class="panel-title">{html.escape(sample)}</text>',
              f'<text x="150" y="{y0+34}" class="subtitle">Classified {classified}%  •  Unclassified {unclassified}%</text>']
    axis_y = y0 + 63
    for tick in range(0, 101, 25):
        x = plot_x + plot_w * tick / 100
        parts += [f'<line x1="{x:.1f}" y1="{axis_y}" x2="{x:.1f}" y2="{y0+ph-28}" class="grid"/>',
                  f'<text x="{x:.1f}" y="{axis_y-7}" text-anchor="middle" class="tick">{tick}%</text>']
    if rows:
        for i, row in enumerate(rows):
            y = y0 + 78 + i * 42
            abundance = float(row["abundance_within_classified_pct"])
            all_reads = row["abundance_of_all_clean_pairs_pct"]
            bar_w = max(2.0, plot_w * abundance / 100)
            name = html.escape(str(row["taxon"]))
            parts += [f'<text x="48" y="{y+18}" class="taxon">{name}</text>',
                      f'<rect x="{plot_x}" y="{y}" width="{bar_w:.1f}" height="24" rx="4" fill="{color}" opacity="0.9"><title>{name}: {abundance:.4f}% classified; {all_reads}% all clean pairs</title></rect>',
                      f'<text x="{value_x}" y="{y+17}" class="value">{abundance:.2f}% classified  •  {all_reads}% all reads</text>']
    else:
        parts.append(f'<text x="48" y="{y0+91}" class="subtitle">No Bracken species passed the reporting threshold.</text>')
    y0 += ph + 24

parts.append('</svg>')
(step / "plots" / "top_taxa.svg").write_text("\n".join(parts))
