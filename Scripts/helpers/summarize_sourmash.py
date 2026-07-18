#!/usr/bin/env python3
import csv, html, json, math, sys
from pathlib import Path

step, sheet = Path(sys.argv[1]), Path(sys.argv[2])
with sheet.open() as handle:
    samples = [r["sample_id"] for r in csv.DictReader(handle, delimiter="\t") if r["run"] == "1"]

top, phyla, taxa_by_rank, matched = [], [], [], []
for sample in samples:
    gather_path = step / "tables" / f"{sample}.gather.csv"
    gather = []
    if gather_path.exists() and gather_path.stat().st_size:
        with gather_path.open() as handle: gather = list(csv.DictReader(handle))
    unique = sum(float(r.get("f_unique_to_query", 0) or 0) for r in gather)
    weighted = sum(float(r.get("f_unique_weighted", 0) or 0) for r in gather)
    matched.append({"sample": sample, "genome_matches": len(gather),
                    "fraction_kmers_matched": round(unique, 6),
                    "weighted_fraction_matched": round(weighted, 6),
                    "fraction_unmatched": round(max(0, 1 - unique), 6)})

    tax_path = step / "tables" / f"{sample}.summarized.csv"
    if tax_path.exists():
        with tax_path.open() as handle: rows = list(csv.DictReader(handle))
        species = [r for r in rows if r.get("rank") == "species" and r.get("lineage") != "unclassified"]
        species.sort(key=lambda r: float(r.get("fraction", 0) or 0), reverse=True)
        for i, row in enumerate(species[:20], 1):
            top.append({"sample": sample, "rank": i, "lineage": row.get("lineage", ""),
                        "fraction_of_query": row.get("fraction", ""),
                        "abundance_weighted_fraction": row.get("f_weighted_at_rank", ""),
                        "containment_ani": row.get("query_ani_at_rank", "")})
        for taxonomic_level in ("phylum", "class", "order"):
            level_rows = [r for r in rows if r.get("rank") == taxonomic_level and r.get("lineage") != "unclassified"]
            assigned_at_level = sum(float(r.get("fraction", 0) or 0) for r in level_rows)
            level_rows.sort(key=lambda r: float(r.get("fraction", 0) or 0), reverse=True)
            for i, row in enumerate(level_rows, 1):
                raw_name = row.get("lineage", "").split(";")[-1]
                prefix = {"phylum": "p__", "class": "c__", "order": "o__"}[taxonomic_level]
                taxon = raw_name[len(prefix):] if raw_name.startswith(prefix) else raw_name
                fraction = float(row.get("fraction", 0) or 0)
                taxa_by_rank.append({
                    "sample": sample,
                    "taxonomic_level": taxonomic_level,
                    "rank": i,
                    "taxon_name": taxon,
                    "lineage": row.get("lineage", ""),
                    "fraction_of_query_pct": round(100 * fraction, 6),
                    "fraction_within_assigned_pct": round(100 * fraction / assigned_at_level, 4) if assigned_at_level else "NA",
                    "abundance_weighted_pct": round(100 * float(row.get("f_weighted_at_rank", 0) or 0), 6),
                    "containment_ani": row.get("query_ani_at_rank", ""),
                })

        phylum_rows = [r for r in rows if r.get("rank") == "phylum" and r.get("lineage") != "unclassified"]
        assigned = sum(float(r.get("fraction", 0) or 0) for r in phylum_rows)
        phylum_rows.sort(key=lambda r: float(r.get("fraction", 0) or 0), reverse=True)
        for i, row in enumerate(phylum_rows, 1):
            raw_name = row.get("lineage", "").split(";")[-1]
            phyla.append({"sample": sample, "rank": i,
                          "phylum": raw_name[3:] if raw_name.startswith("p__") else raw_name,
                          "fraction_of_query_pct": round(100 * float(row.get("fraction", 0) or 0), 6),
                          "fraction_within_assigned_pct": round(100 * float(row.get("fraction", 0) or 0) / assigned, 4) if assigned else "NA",
                          "containment_ani": row.get("query_ani_at_rank", "")})

for name, rows, fields in [
    ("match_summary.tsv", matched, ["sample", "genome_matches", "fraction_kmers_matched", "weighted_fraction_matched", "fraction_unmatched"]),
    ("top_phyla.tsv", phyla, ["sample", "rank", "phylum", "fraction_of_query_pct",
                               "fraction_within_assigned_pct", "containment_ani"]),
    ("taxonomy_by_rank.tsv", taxa_by_rank, ["sample", "taxonomic_level", "rank", "taxon_name", "lineage",
                                              "fraction_of_query_pct", "fraction_within_assigned_pct",
                                              "abundance_weighted_pct", "containment_ani"]),
    ("top_species.tsv", top, ["sample", "rank", "lineage", "fraction_of_query",
                               "abundance_weighted_fraction", "containment_ani"])]:
    with (step / "tables" / name).open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fields, delimiter="\t"); writer.writeheader(); writer.writerows(rows)

display_by_sample = {sample: [row for row in top if row["sample"] == sample and int(row["rank"]) <= 8]
                     for sample in samples}
match_by_sample = {r["sample"]: r for r in matched}
display = [row for rows in display_by_sample.values() for row in rows]
max_pct = max([100 * float(row["fraction_of_query"] or 0) for row in display] or [0.1])
axis_max = max(0.1, math.ceil(max_pct * 10) / 10)

width = 1320
panel_heights = {sample: 112 + 40 * max(1, len(display_by_sample[sample])) for sample in samples}
height = 110 + sum(panel_heights.values()) + 24 * max(0, len(samples) - 1) + 30
plot_x, plot_w, value_x, ani_x = 430, 600, 1050, 1170
colors = ["#7c3aed", "#0891b2", "#db2777", "#ca8a04"]
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
       '<title id="title">sourmash GTDB nearest-reference matches</title>',
       '<desc id="desc">Separate sample panels on a shared fraction-of-query scale, with containment ANI.</desc>',
       '''<style>
       text{font-family:Inter,"Segoe UI",Arial,sans-serif;fill:#172033}
       .title{font-size:25px;font-weight:700}.subtitle{font-size:13px;fill:#526174}
       .panel-title{font-size:18px;font-weight:700}.taxon{font-size:13px;font-style:italic}
       .value{font-size:13px;font-weight:600;font-variant-numeric:tabular-nums}
       .ani{font-size:12px;fill:#526174;font-variant-numeric:tabular-nums}.tick{font-size:11px;fill:#64748b}
       .grid{stroke:#dbe4ee;stroke-width:1}
       </style>''',
       '<rect width="100%" height="100%" fill="#ffffff"/>',
       '<text x="32" y="40" class="title">sourmash + GTDB RS226 — nearest-reference matches</text>',
       '<text x="32" y="66" class="subtitle">Shared x-axis = fraction of the complete query; species labels are nearest references, not confirmed species identifications.</text>']

y0 = 88
for panel_i, sample in enumerate(samples):
    rows = display_by_sample[sample]
    ph = panel_heights[sample]
    color = colors[panel_i % len(colors)]
    summary = match_by_sample.get(sample, {})
    matched_pct = 100 * float(summary.get("fraction_kmers_matched", 0) or 0)
    n_matches = summary.get("genome_matches", 0)
    svg += [f'<rect x="24" y="{y0}" width="1272" height="{ph}" rx="12" fill="#f8fafc" stroke="#dbe4ee"/>',
            f'<circle cx="48" cy="{y0+30}" r="6" fill="{color}"/>',
            f'<text x="63" y="{y0+36}" class="panel-title">{html.escape(sample)}</text>',
            f'<text x="150" y="{y0+34}" class="subtitle">{n_matches} matches  •  {matched_pct:.3f}% query assigned at ≥10 kbp overlap</text>']
    axis_y = y0 + 66
    for tick_i in range(5):
        tick = axis_max * tick_i / 4
        x = plot_x + plot_w * tick_i / 4
        svg += [f'<line x1="{x:.1f}" y1="{axis_y}" x2="{x:.1f}" y2="{y0+ph-28}" class="grid"/>',
                f'<text x="{x:.1f}" y="{axis_y-7}" text-anchor="middle" class="tick">{tick:.2f}%</text>']
    if rows:
        for i, row in enumerate(rows):
            y = y0 + 80 + i * 40
            pct = 100 * float(row["fraction_of_query"] or 0)
            bar_w = max(2.0, plot_w * pct / axis_max)
            raw_label = row["lineage"].split(";")[-1]
            label = html.escape(raw_label[3:] if raw_label.startswith("s__") else raw_label)
            ani = row.get("containment_ani", "")
            ani_label = f"ANI {float(ani):.3f}" if ani else "ANI NA"
            svg += [f'<text x="48" y="{y+17}" class="taxon">{label}</text>',
                    f'<rect x="{plot_x}" y="{y}" width="{bar_w:.1f}" height="23" rx="4" fill="{color}" opacity="0.88"><title>{label}: {pct:.4f}% query; {ani_label}</title></rect>',
                    f'<text x="{value_x}" y="{y+16}" class="value">{pct:.3f}%</text>',
                    f'<text x="{ani_x}" y="{y+16}" class="ani">{ani_label}</text>']
    else:
        svg.append(f'<text x="48" y="{y0+94}" class="subtitle">No GTDB match passed the 10 kbp reporting threshold.</text>')
    y0 += ph + 24

svg.append('</svg>')
(step / "plots" / "top_species.svg").write_text("\n".join(svg))

# Phylum-level figure is the primary, more defensible taxonomic summary.
phylum_by_sample = {sample: [row for row in phyla if row["sample"] == sample][:8] for sample in samples}
phylum_display = [row for rows in phylum_by_sample.values() for row in rows]
phylum_axis_max = max([float(row["fraction_of_query_pct"]) for row in phylum_display] or [0.1])
phylum_axis_max = max(0.1, math.ceil(phylum_axis_max * 2) / 2)
panel_heights = {sample: 112 + 40 * max(1, len(phylum_by_sample[sample])) for sample in samples}
phylum_height = 110 + sum(panel_heights.values()) + 24 * max(0, len(samples) - 1) + 30
psvg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="{phylum_height}" viewBox="0 0 1320 {phylum_height}" role="img" aria-labelledby="ptitle pdesc">',
        '<title id="ptitle">sourmash GTDB phylum-level profile</title>',
        '<desc id="pdesc">Phylum-level fractions of the complete query, with assigned-fraction percentages.</desc>',
        '''<style>
        text{font-family:Inter,"Segoe UI",Arial,sans-serif;fill:#172033}
        .title{font-size:25px;font-weight:700}.subtitle{font-size:13px;fill:#526174}
        .panel-title{font-size:18px;font-weight:700}.taxon{font-size:14px;font-style:italic}
        .value{font-size:13px;font-weight:600;font-variant-numeric:tabular-nums}
        .secondary{font-size:12px;fill:#526174}.tick{font-size:11px;fill:#64748b}
        .grid{stroke:#dbe4ee;stroke-width:1}
        </style>''',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="32" y="40" class="title">sourmash + GTDB RS226 — phylum-level profile</text>',
        '<text x="32" y="66" class="subtitle">Shared x-axis = fraction of the complete query. Percent within assigned is shown as context and is not normalized silently.</text>']
py = 88
for panel_i, sample in enumerate(samples):
    rows = phylum_by_sample[sample]
    ph = panel_heights[sample]
    color = colors[panel_i % len(colors)]
    summary = match_by_sample.get(sample, {})
    assigned_pct = 100 * float(summary.get("fraction_kmers_matched", 0) or 0)
    psvg += [f'<rect x="24" y="{py}" width="1272" height="{ph}" rx="12" fill="#f8fafc" stroke="#dbe4ee"/>',
             f'<circle cx="48" cy="{py+30}" r="6" fill="{color}"/>',
             f'<text x="63" y="{py+36}" class="panel-title">{html.escape(sample)}</text>',
             f'<text x="150" y="{py+34}" class="subtitle">Assigned at phylum level: {assigned_pct:.4f}% of query</text>']
    axis_y = py + 66
    for tick_i in range(5):
        tick = phylum_axis_max * tick_i / 4
        x = plot_x + plot_w * tick_i / 4
        psvg += [f'<line x1="{x:.1f}" y1="{axis_y}" x2="{x:.1f}" y2="{py+ph-28}" class="grid"/>',
                 f'<text x="{x:.1f}" y="{axis_y-7}" text-anchor="middle" class="tick">{tick:.4f}%</text>']
    if rows:
        for i, row in enumerate(rows):
            y = py + 80 + i * 40
            pct = float(row["fraction_of_query_pct"])
            bar_w = max(2.0, plot_w * pct / phylum_axis_max)
            label = html.escape(str(row["phylum"]))
            within = float(row["fraction_within_assigned_pct"])
            psvg += [f'<text x="48" y="{y+17}" class="taxon">{label}</text>',
                     f'<rect x="{plot_x}" y="{y}" width="{bar_w:.1f}" height="23" rx="4" fill="{color}" opacity="0.88"><title>{label}: {pct:.4f}% query; {within:.4f}% within assigned</title></rect>',
                     f'<text x="{value_x}" y="{y+16}" class="value">{pct:.4f}% query</text>',
                     f'<text x="{ani_x}" y="{y+16}" class="secondary">{within:.4f}% assigned</text>']
    else:
        psvg.append(f'<text x="48" y="{py+94}" class="subtitle">No phylum passed the 10 kbp reporting threshold.</text>')
    py += ph + 24
psvg.append('</svg>')
(step / "plots" / "top_phyla.svg").write_text("\n".join(psvg))

# Portable, offline interactive chart. It uses no CDN, so the report remains
# reproducible and works when opened directly from a cloned repository.
interactive_data = json.dumps(taxa_by_rank, ensure_ascii=False).replace("</", "<\\/")
interactive = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Interactive GTDB taxonomy profile</title>
<style>
:root{--brown:#704214;--gold:#c9963b;--ink:#172033;--muted:#617083;--line:#dce3ea}
*{box-sizing:border-box}body{margin:0;background:#fff;color:var(--ink);font:14px/1.45 Inter,"Segoe UI",Arial,sans-serif}
.card{padding:18px;border:1px solid var(--line);border-radius:12px;background:#fff}h2{margin:0 0 4px;color:var(--brown);font-size:21px}
.note{margin:0 0 14px;color:var(--muted)}.controls{display:flex;flex-wrap:wrap;gap:12px;margin-bottom:12px}
label{font-weight:700;color:#425466}select{margin-left:6px;padding:7px 28px 7px 9px;border:1px solid #cbd5e1;border-radius:7px;background:#fff;color:var(--ink)}
#chart{width:100%;min-height:310px}.tooltip{position:fixed;z-index:10;display:none;max-width:360px;padding:9px 11px;border-radius:8px;background:#172033;color:#fff;box-shadow:0 6px 20px #0004;pointer-events:none;font-size:12px}
.foot{margin:8px 0 0;color:var(--muted);font-size:12px}@media(max-width:650px){.card{padding:12px}.controls{display:grid}}
</style></head><body><section class="card">
<h2>GTDB RS226 taxonomic profile</h2><p class="note">Choose a sample and taxonomic rank. Hover over a bar for its full lineage and supporting metrics.</p>
<div class="controls"><label>Sample<select id="sample"></select></label><label>Taxonomic level<select id="level"><option value="phylum">Phylum</option><option value="class">Class</option><option value="order">Order</option></select></label><label>Scale<select id="metric"><option value="fraction_of_query_pct">Complete query (%)</option><option value="fraction_within_assigned_pct">Within GTDB-assigned (%)</option></select></label></div>
<div id="chart"></div><div id="tooltip" class="tooltip"></div>
<p class="foot">Species-level labels are intentionally omitted: nearest-reference ANI was too low for defensible species calls. “Complete query” retains unclassified sequence in the denominator.</p>
</section><script>
const DATA=__DATA__;
const sample=document.getElementById('sample'),level=document.getElementById('level'),metric=document.getElementById('metric'),chart=document.getElementById('chart'),tip=document.getElementById('tooltip');
[...new Set(DATA.map(d=>d.sample))].forEach(s=>sample.add(new Option(s,s)));
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function draw(){
 const rows=DATA.filter(d=>d.sample===sample.value&&d.taxonomic_level===level.value).slice(0,15);
 if(!rows.length){chart.innerHTML='<p>No match passed the reporting threshold at this level.</p>';return}
 const key=metric.value,max=Math.max(...rows.map(d=>Number(d[key])||0),0.0001),W=1060,left=285,right=105,rowH=35,top=48,H=top+rows.length*rowH+42,plotW=W-left-right;
 let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Interactive taxonomy bar chart" style="width:100%;height:auto">`;
 s+=`<text x="${left}" y="22" font-size="13" fill="#617083">${key==='fraction_of_query_pct'?'Fraction of complete query (%)':'Fraction within GTDB-assigned component (%)'}</text>`;
 for(let i=0;i<5;i++){const v=max*i/4,x=left+plotW*i/4;s+=`<line x1="${x}" y1="32" x2="${x}" y2="${H-28}" stroke="#e2e8f0"/><text x="${x}" y="43" text-anchor="middle" font-size="11" fill="#64748b">${v.toFixed(4)}</text>`}
 rows.forEach((d,i)=>{const y=top+i*rowH,v=Number(d[key])||0,w=Math.max(2,plotW*v/max),color=sample.selectedIndex%2?'#0f766e':'#b7791f';s+=`<text x="${left-12}" y="${y+18}" text-anchor="end" font-size="13" fill="#172033">${esc(d.taxon_name)}</text><rect class="bar" data-i="${i}" x="${left}" y="${y}" width="${w}" height="23" rx="4" fill="${color}" opacity=".88" tabindex="0"><title>${esc(d.taxon_name)}: ${v.toFixed(4)}%</title></rect><text x="${Math.min(left+w+8,W-90)}" y="${y+17}" font-size="12" font-weight="700" fill="#425466">${v.toFixed(4)}%</text>`});
 chart.innerHTML=s+'</svg>';chart.querySelectorAll('.bar').forEach(el=>{const show=e=>{const d=rows[+el.dataset.i];tip.innerHTML=`<strong>${esc(d.taxon_name)}</strong><br>${esc(d.lineage)}<br>Complete query: ${Number(d.fraction_of_query_pct).toFixed(4)}%<br>Within assigned: ${Number(d.fraction_within_assigned_pct).toFixed(4)}%<br>Abundance-weighted: ${Number(d.abundance_weighted_pct).toFixed(4)}%<br>Containment ANI: ${d.containment_ani?Number(d.containment_ani).toFixed(4):'NA'}`;tip.style.display='block';move(e)};const move=e=>{tip.style.left=((e.clientX||20)+14)+'px';tip.style.top=((e.clientY||20)+14)+'px'};el.onmouseenter=show;el.onmousemove=move;el.onmouseleave=()=>tip.style.display='none';el.onfocus=show;el.onblur=()=>tip.style.display='none'});
}
[sample,level,metric].forEach(x=>x.addEventListener('change',draw));draw();
</script></body></html>'''.replace("__DATA__", interactive_data)
(step / "plots" / "interactive_taxonomy.html").write_text(interactive)
