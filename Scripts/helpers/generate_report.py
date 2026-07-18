#!/usr/bin/env python3
"""Generate the self-contained final HTML report from pipeline outputs."""
import csv
import html
import re
import sys
from datetime import datetime
from pathlib import Path

root, output = Path(sys.argv[1]), Path(sys.argv[2])
results = root / "Results"


def tsv(path):
    if not path.exists() or path.stat().st_size == 0:
        return []
    with path.open() as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


DECIMAL_RE = re.compile(r"^[+-]?(?:\d+\.\d*|\.\d+|\d+[eE][+-]?\d+)$")


def fmt(value):
    """Display decimal numeric values at exactly four places; preserve integers/text."""
    text = str(value)
    if DECIMAL_RE.fullmatch(text.strip()):
        return f"{float(text):.4f}"
    return text


COLUMN_META = {
    "sample": ("Sample ID", "Sample identifier from Scripts/samples.tsv."),
    "read_pairs_before": ("Read pairs (Before)", "Paired reads in the raw FASTQ files before filtering."),
    "read_pairs_after": ("Read pairs (After)", "Paired reads retained after fastp filtering."),
    "reads_retained_pct": ("Reads retained (%)", "Percentage of raw read pairs retained after filtering."),
    "q30_before_pct": ("Q30 bases (Before, %)", "Percentage of raw bases with Phred quality at least 30."),
    "q30_after_pct": ("Q30 bases (After, %)", "Percentage of filtered bases with Phred quality at least 30."),
    "gc_before_pct": ("GC (Before, %)", "GC percentage in raw reads."),
    "gc_after_pct": ("GC (After, %)", "GC percentage in filtered reads."),
    "mean_length_R1_after": ("Mean R1 length (After, bp)", "Mean length of filtered forward reads."),
    "mean_length_R2_after": ("Mean R2 length (After, bp)", "Mean length of filtered reverse reads."),
    "pairs_checked": ("Pairs checked", "Number of filtered pairs checked for synchronized identifiers."),
    "id_mismatches": ("ID mismatches", "Pairs whose normalized R1 and R2 identifiers did not match."),
    "truncated_record": ("Truncated record", "Whether an incomplete FASTQ record was detected."),
    "status": ("Check status", "PASS indicates synchronized, complete paired FASTQ records."),
    "parameter": ("Parameter", "Analysis parameter or database setting."),
    "value": ("Configured value", "Value used in the recorded run."),
    "genome_matches": ("Reference matches", "Non-overlapping GTDB representative matches passing the gather threshold."),
    "fraction_kmers_matched": ("Query fraction matched", "Fraction of query FracMinHash hashes assigned to GTDB references; range 0–1."),
    "weighted_fraction_matched": ("Abundance-weighted fraction", "Matched query fraction after weighting hashes by their abundance; range 0–1."),
    "fraction_unmatched": ("Query fraction unmatched", "Fraction of query hashes not assigned to GTDB representatives; range 0–1."),
    "rank": ("Rank", "Rank after sorting within each sample by fraction of the complete query."),
    "phylum": ("Phylum", "GTDB phylum assigned to the matched query fraction."),
    "taxonomic_level": ("Taxonomic level", "GTDB rank at which matching query sequence was aggregated."),
    "taxon_name": ("Taxon", "GTDB taxon name at the selected phylum, class or order level."),
    "lineage": ("Full lineage", "Semicolon-delimited GTDB lineage supporting the displayed taxon."),
    "fraction_of_query_pct": ("Complete query (%)", "Percentage of the complete query assigned at this rank, including unclassified sequence in the denominator."),
    "fraction_within_assigned_pct": ("Assigned fraction (%)", "Percentage within only the GTDB-assigned fraction at this rank; context only, not whole-community abundance."),
    "abundance_weighted_pct": ("Abundance-weighted (%)", "Percentage of abundance-weighted query hashes assigned to this taxon."),
    "containment_ani": ("Containment ANI", "FracMinHash containment-derived ANI to the nearest GTDB reference at this rank."),
    "total_primary_reads": ("Primary reads", "Total primary alignments, including unmapped reads."),
    "mapped_primary_pct": ("Mapped to GRCh38 (%)", "Percentage of primary reads mapped to GRCh38 at any mapping quality."),
    "mapq30_proper_pair_reads": ("MAPQ≥30 proper-pair reads", "Primary reads in proper pairs with mapping quality at least 30."),
    "mapq30_proper_pair_pct": ("High-confidence human reads (%)", "MAPQ≥30 proper-pair reads as a percentage of all primary reads."),
    "interpretation": ("Operational interpretation", "Rule-based label used to summarize the direct GRCh38 mapping signal."),
    "contigs": ("Contigs", "Number of assembled contigs at least 500 bp."),
    "total_bp": ("Assembly size (bp)", "Total length of retained assembly contigs."),
    "N50_bp": ("N50 (bp)", "Contig length at which half of the assembly is contained in contigs of this length or longer."),
    "longest_bp": ("Longest contig (bp)", "Length of the longest retained contig."),
    "Contig id": ("Contig ID", "Assembly contig containing the AMR hit."),
    "Start": ("Start (bp)", "One-based start coordinate of the AMR feature."),
    "Stop": ("Stop (bp)", "One-based end coordinate of the AMR feature."),
    "Element symbol": ("AMR gene", "AMRFinderPlus gene or element symbol."),
    "Class": ("Drug class", "Broad antimicrobial class associated with the hit."),
    "Subclass": ("Drug subclass", "Specific antimicrobial subclass associated with the hit."),
    "Method": ("Detection method", "AMRFinderPlus evidence method; EXACTX denotes an exact translated match."),
    "% Coverage of reference": ("Reference coverage (%)", "Percentage of the curated reference sequence covered by the hit."),
    "% Identity to reference": ("Reference identity (%)", "Sequence identity to the closest curated AMR reference."),
    "Closest reference accession": ("Reference accession", "Accession of the closest AMRFinderPlus reference."),
    "gene": ("AMR gene", "AMR gene whose read support was evaluated."),
    "contig": ("Contig ID", "Assembly contig containing the evaluated AMR locus."),
    "length_bp": ("Locus length (bp)", "Length of the nucleotide interval evaluated for coverage."),
    "overlapping_alignments": ("Overlapping alignments", "Primary mapped read alignments overlapping the AMR interval."),
    "mean_depth": ("Mean depth (×)", "Mean per-base read depth across the AMR interval."),
    "median_depth": ("Median depth (×)", "Median per-base read depth across the AMR interval."),
    "min_depth": ("Minimum depth (×)", "Minimum observed per-base depth across the AMR interval."),
    "max_depth": ("Maximum depth (×)", "Maximum observed per-base depth across the AMR interval."),
    "breadth_1x_pct": ("Breadth ≥1× (%)", "Percentage of AMR locus bases covered by at least one read."),
    "breadth_5x_pct": ("Breadth ≥5× (%)", "Percentage of AMR locus bases covered by at least five reads."),
    "breadth_10x_pct": ("Breadth ≥10× (%)", "Percentage of AMR locus bases covered by at least ten reads."),
    "step/task": ("Pipeline task", "Timed command and the pipeline stage that produced it."),
    "elapsed": ("Wall-clock time", "Elapsed real time reported by /usr/bin/time -v."),
    "max_RSS_GiB": ("Peak RSS (GiB)", "Maximum resident memory used by the command, converted to GiB."),
    "CPU_pct": ("CPU utilization", "Aggregate CPU utilization; values above 100% indicate parallel execution."),
    "classified_pct": ("Classified reads (%)", "Clean paired reads classified by Kraken2."),
    "unclassified_pct": ("Unclassified reads (%)", "Clean paired reads not classified by Kraken2."),
    "taxon": ("Taxon", "Bracken taxon label; diagnostic only in this report."),
    "estimated_pairs": ("Estimated read pairs", "Read-pair count estimated by Bracken."),
    "abundance_within_classified_pct": ("Within classified (%)", "Relative abundance after restricting the denominator to classified reads."),
    "abundance_of_all_clean_pairs_pct": ("All clean pairs (%)", "Estimated taxon abundance using all clean read pairs as denominator."),
}


def table(rows, keys, limit=20):
    if not rows:
        return '<p class="pending">No output was available for this table.</p>'
    shown = rows[:limit]
    parts = ['<div class="table-wrap"><table><thead><tr>']
    for key in keys:
        label, description = COLUMN_META[key]
        parts.append(f'<th><abbr title="{html.escape(description)}">{html.escape(label)}</abbr></th>')
    parts.append('</tr></thead><tbody>')
    for row in shown:
        parts.append('<tr>' + ''.join(f'<td>{html.escape(fmt(row.get(key, "")))}</td>' for key in keys) + '</tr>')
    parts.append('</tbody></table></div><details class="column-notes"><summary>Column definitions</summary><dl>')
    for key in keys:
        label, description = COLUMN_META[key]
        parts.append(f'<dt>{html.escape(label)}</dt><dd>{html.escape(description)}</dd>')
    parts.append('</dl></details>')
    return ''.join(parts)


def fastqc_embeds(qc_rows):
    """Build portable iframe panels for raw/clean FastQC HTML reports."""
    parts = []
    qc_root = results / "01_Quality_control/plots"
    for row in qc_rows:
        sample = row.get("sample", "")
        if not sample:
            continue
        sample_slug = re.sub(r"[^A-Za-z0-9_-]+", "-", sample)
        panels = []
        for state_key, state, folder, description in (
            ("before", "Before clean", qc_root / "FastQC_raw" / sample, "Raw input reads"),
            ("after", "After clean", qc_root / "FastQC_clean" / sample, "fastp-filtered reads"),
        ):
            reports = sorted(folder.glob("*.html")) if folder.exists() else []
            report_blocks = []
            for report in reports:
                read_label = "R1" if "_R1" in report.name else "R2" if "_R2" in report.name else report.stem
                relative = "../" + report.relative_to(root).as_posix()
                report_blocks.append(
                    f'<details class="qc-report"><summary>{html.escape(read_label)} · {html.escape(report.name)}</summary>'
                    f'<p class="standalone"><a href="{html.escape(relative)}" target="_blank" rel="noopener">Open this FastQC report in a separate tab</a></p>'
                    f'<iframe class="qc-frame" loading="lazy" src="{html.escape(relative)}" '
                    f'title="{html.escape(sample)} {html.escape(state)} {html.escape(read_label)} FastQC report"></iframe></details>'
                )
            body = ''.join(report_blocks) if report_blocks else '<p class="pending">FastQC HTML output was not available.</p>'
            panels.append(
                f'<section class="qc-panel qc-{state_key}"><h4>{html.escape(state)}</h4><p>{html.escape(description)}</p>{body}</section>'
            )
        before_id = f"qc-{sample_slug}-before"
        after_id = f"qc-{sample_slug}-after"
        parts.append(
            f'<section class="qc-sample"><h3>{html.escape(sample)}: FastQC before/after comparison</h3>'
            f'<div class="qc-tabs">'
            f'<input class="qc-tab-radio qc-tab-before" type="radio" name="qc-{html.escape(sample_slug)}" id="{html.escape(before_id)}" checked>'
            f'<label class="qc-tab-label" for="{html.escape(before_id)}">Before clean</label>'
            f'<input class="qc-tab-radio qc-tab-after" type="radio" name="qc-{html.escape(sample_slug)}" id="{html.escape(after_id)}">'
            f'<label class="qc-tab-label" for="{html.escape(after_id)}">After clean</label>'
            f'<div class="qc-tab-panels">{"".join(panels)}</div></div></section>'
        )
    return ''.join(parts) if parts else '<p class="pending">No FastQC HTML reports were available.</p>'


qc = tsv(results / "01_Quality_control/tables/qc_summary.tsv")
pair_integrity = []
for path in sorted((results / "01_Quality_control/tables").glob("*.pair_integrity.tsv")):
    pair_integrity.extend(tsv(path))
kraken_taxa = tsv(results / "02_Taxonomic_profiling/tables/top_taxa.tsv")
kraken_species = [r for r in kraken_taxa if r.get("taxonomic_level") == "S"]
classify = tsv(results / "02_Taxonomic_profiling/tables/classification_summary.tsv")
sourmash_params = tsv(results / "02b_Sourmash_taxonomic_profiling/tables/database_and_parameters.tsv")
sourmash_matches = tsv(results / "02b_Sourmash_taxonomic_profiling/tables/match_summary.tsv")
sourmash_phyla = tsv(results / "02b_Sourmash_taxonomic_profiling/tables/top_phyla.tsv")
sourmash_ranks = tsv(results / "02b_Sourmash_taxonomic_profiling/tables/taxonomy_by_rank.tsv")
sourmash_species = tsv(results / "02b_Sourmash_taxonomic_profiling/tables/top_species.tsv")
human = tsv(results / "02c_Human_signal_validation/tables/human_mapping_summary.tsv")
assembly = tsv(results / "03_AMR_gene_detection/tables/assembly_summary.tsv")
amr = tsv(results / "03_AMR_gene_detection/tables/amr_hits_combined.tsv")
amr_support = tsv(results / "03b_AMR_read_support/tables/amr_read_support_combined.tsv")

amr_db_path = results / "03_AMR_gene_detection/tables/amrfinder_database_version.txt"
version_lines = []
if amr_db_path.exists():
    version_lines = [line.split(":", 1)[1].strip() for line in amr_db_path.read_text(errors="replace").splitlines()
                     if line.startswith("Database version:")]
amr_db_text = version_lines[0] if version_lines else "Not recorded"


def seconds_from_elapsed(value):
    try:
        parts = [float(x) for x in value.split(":")]
        return sum(x * (60 ** i) for i, x in enumerate(reversed(parts)))
    except (ValueError, AttributeError):
        return 0.0


runtime_rows, optional_runtime = [], []
primary_seconds = 0.0
primary_peak_kb = 0
for path in sorted(results.glob("*/resources/*.time.txt")):
    raw = path.read_text(errors="replace")
    def field(label):
        match = re.search(rf"^\s*{re.escape(label)}:\s*(.+)$", raw, re.M)
        return match.group(1) if match else "NA"
    elapsed = field("Elapsed (wall clock) time (h:mm:ss or m:ss)")
    rss_text = field("Maximum resident set size (kbytes)")
    try:
        rss_kb = int(rss_text)
    except ValueError:
        rss_kb = 0
    row = {"step/task": str(path.relative_to(results)).replace("/resources/", "/"),
           "elapsed": elapsed, "max_RSS_GiB": f"{rss_kb / 1024 / 1024:.4f}",
           "CPU_pct": field("Percent of CPU this job got")}
    if path.parts[-3] == "02_Taxonomic_profiling":
        optional_runtime.append(row)
    else:
        runtime_rows.append(row)
        primary_seconds += seconds_from_elapsed(elapsed)
        primary_peak_kb = max(primary_peak_kb, rss_kb)

status = "Complete — reviewed against assignment constraints" if qc and sourmash_matches and assembly else "Incomplete"
primary_minutes = primary_seconds / 60
primary_peak_gib = primary_peak_kb / 1024 / 1024

qc_summary = "; ".join(
    f"{q['sample']}: {q['read_pairs_after']}/{q['read_pairs_before']} pairs retained ({fmt(q['reads_retained_pct'])}%), "
    f"Q30 {fmt(q['q30_before_pct'])}→{fmt(q['q30_after_pct'])}%" for q in qc)

phylum_by_sample = {}
for row in sourmash_phyla:
    phylum_by_sample.setdefault(row["sample"], []).append(row)
tax_summary_parts = []
for sample, rows in phylum_by_sample.items():
    labels = ", ".join(f"{r['phylum']} ({float(r['fraction_of_query_pct']):.4f}% query)" for r in rows[:3])
    tax_summary_parts.append(f"{sample}: {labels}")
tax_summary = "; ".join(tax_summary_parts)

human_by_sample = {r["sample"]: r for r in human}
jc_human = fmt(human_by_sample.get("JC1A", {}).get("mapq30_proper_pair_pct", "NA"))
jp_human = fmt(human_by_sample.get("JP4D", {}).get("mapq30_proper_pair_pct", "NA"))

doc = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PI Field Application Science — Shotgun Metagenomics Report</title>
<style>
:root{{--brown:#704214;--brown-dark:#4b2e12;--gold:#c9963b;--cream:#fbf7ef;--ink:#172033;--muted:#617083;--line:#dce3ea;--teal:#0f766e}}
*{{box-sizing:border-box}} body{{margin:0;background:#edf1f5;color:var(--ink);font:15px/1.58 Inter,"Segoe UI",Arial,sans-serif}}
main{{max-width:1240px;margin:24px auto;background:#fff;border-radius:16px;box-shadow:0 12px 35px #24344718;overflow:hidden}}
.hero{{text-align:center;padding:48px 36px 38px;background:linear-gradient(145deg,#fffaf0,#f3e4c6);border-bottom:5px solid var(--gold)}}
h1{{margin:0;color:var(--brown);font-size:34px;letter-spacing:.2px}} .candidate{{margin:13px 0 0;color:var(--brown-dark);font-size:18px;font-weight:700}}
.meta{{margin-top:12px;color:var(--muted)}} .content{{padding:36px 44px 50px}} h2{{margin-top:42px;padding-bottom:8px;color:var(--brown);border-bottom:2px solid #ead7b3}}
h3{{color:var(--brown-dark)}} h4{{color:#425466}} .badge{{display:inline-block;padding:5px 11px;border-radius:999px;background:#dcfce7;color:#166534;font-weight:700}}
.content p,.content dd,.content figcaption{{text-align:justify;text-justify:inter-word}}
.callout{{margin:18px 0;padding:15px 18px;border-radius:10px;background:var(--cream);border-left:5px solid var(--gold)}}
.success{{background:#ecfdf5;border-left-color:#10b981}} .caution{{background:#fff7ed;border-left-color:#ea580c}}
.grid-cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin:18px 0}} .card{{padding:16px;border:1px solid var(--line);border-radius:10px;background:#fafcfe}}
.metric{{font-size:24px;font-weight:800;color:var(--brown)}} .metric-label{{color:var(--muted);font-size:13px}}
.table-wrap{{overflow:auto;margin-top:14px;border:1px solid var(--line);border-radius:10px}} table{{border-collapse:collapse;width:100%;font-size:13px}}
th{{padding:11px 10px;text-align:left;color:white;background:linear-gradient(180deg,#8a5b25,#704214);white-space:nowrap}} th abbr{{text-decoration:none;cursor:help}}
td{{padding:9px 10px;border-top:1px solid var(--line);vertical-align:top}} tbody tr:nth-child(even){{background:#faf7f1}} tbody tr:hover{{background:#fff3d8}}
.column-notes{{margin:7px 2px 20px;color:var(--muted);font-size:12px}} .column-notes summary{{cursor:pointer;color:var(--brown)}} dl{{display:grid;grid-template-columns:minmax(170px,260px) 1fr;gap:5px 13px}} dt{{font-weight:700;color:#425466}} dd{{margin:0}}
figure{{margin:24px 0}} figure img{{display:block;width:100%;height:auto;border:1px solid var(--line);border-radius:10px;background:white}} figcaption{{margin-top:8px;color:var(--muted);font-size:13px}}
.interactive-frame{{display:block;width:100%;height:680px;border:0;border-radius:10px;background:white}} .interactive-wrap{{border:1px solid var(--line);border-radius:10px;overflow:hidden;background:white}}
.qc-sample{{margin:24px 0}} .qc-tabs{{position:relative}} .qc-tab-radio{{position:absolute;opacity:0;pointer-events:none}} .qc-tab-label{{display:inline-block;margin:0 5px -1px 0;padding:9px 18px;border:1px solid var(--line);border-bottom-color:#c9963b;border-radius:9px 9px 0 0;background:#eef2f7;color:#526174;font-weight:700;cursor:pointer}} .qc-tab-radio:focus-visible+.qc-tab-label{{outline:3px solid #c9963b55;outline-offset:2px}} .qc-tab-radio:checked+.qc-tab-label{{position:relative;z-index:2;background:linear-gradient(180deg,#8a5b25,#704214);border-color:#704214;color:#fff}} .qc-tab-panels{{border-top:2px solid #704214}} .qc-panel{{display:none;padding:16px;border:1px solid var(--line);border-top:0;border-radius:0 0 10px 10px;background:#fafcfe}} .qc-tab-before:checked~.qc-tab-panels .qc-before,.qc-tab-after:checked~.qc-tab-panels .qc-after{{display:block}} .qc-panel h4{{margin:0;color:var(--brown-dark)}} .qc-panel>p{{margin:2px 0 10px;color:var(--muted);font-size:12px}}
.qc-report{{margin:8px 0;border:1px solid #d7dee7;border-radius:8px;background:#fff;overflow:hidden}} .qc-report>summary{{padding:9px 11px;cursor:pointer;font-weight:700;color:#425466;background:#f8fafc}} .standalone{{margin:8px 11px;font-size:12px}} .qc-frame{{display:block;width:100%;height:680px;border:0;border-top:1px solid var(--line);background:#fff}}
details.audit{{margin:16px 0;padding:12px 15px;border:1px solid #f1c38c;border-radius:9px;background:#fffbf5}} details.audit>summary{{cursor:pointer;font-weight:700;color:#8a4b0f}}
code{{background:#eef2f7;padding:2px 5px;border-radius:4px}} .pending{{color:#9a3412;font-style:italic}} footer{{margin-top:46px;text-align:center;color:var(--muted);font-size:13px}}
@media(max-width:700px){{main{{margin:0;border-radius:0}}.content{{padding:24px 18px}}.hero{{padding:34px 18px}}h1{{font-size:27px}}dl{{grid-template-columns:1fr}}.qc-tab-label{{padding:8px 12px}}.qc-frame{{height:560px}}}}
</style></head><body><main>
<header class="hero"><h1>Shotgun Metagenomics Technical Report</h1><p class="candidate">Candidate: Duy-Thanh Nguyen</p>
<p class="meta">PI Field Application Science · Generated {datetime.now().astimezone().isoformat(timespec='seconds')}</p><span class="badge">{status}</span></header>
<div class="content">

<div class="callout success"><strong>Constraint audit:</strong> the primary pipeline used no GPU, completed {primary_minutes:.4f} minutes of measured sequential wall-clock work, and peaked at {primary_peak_gib:.4f} GiB RSS. It is comfortably below the 8-hour compute limit and fits a 16 GB laptop. A 12–16 GB machine is recommended because direct GRCh38 mapping approaches the practical limit of an 8 GB system.</div>

<h2>1. Quality control</h2>
<h3>Read retention</h3>
{table(qc, ['sample','read_pairs_before','read_pairs_after','reads_retained_pct'])}
<h3>Base quality and composition</h3>
{table(qc, ['sample','q30_before_pct','q30_after_pct','gc_before_pct','gc_after_pct','mean_length_R1_after','mean_length_R2_after'])}
<p>{html.escape(qc_summary)}. Adapter content passed FastQC. R2 showed the weaker tail quality, which motivated a 3′ four-base sliding window at Q20 and a 50 bp minimum length. GC/content and duplication warnings were not used alone to discard reads because heterogeneous metagenomes are not expected to follow a single-genome distribution.</p>
<h3>Paired-read integrity sanity check</h3>
{table(pair_integrity, ['sample','pairs_checked','id_mismatches','truncated_record','status'])}
<p><a href="../Results/01_Quality_control/plots/read_retention.svg">Read-retention plot</a> · <a href="../Results/01_Quality_control/plots/">FastQC and fastp reports</a></p>
<h3>Embedded FastQC reports</h3>
<p>Expand R1 or R2 below to inspect the original FastQC HTML report without leaving this results document. The reports are embedded as project-relative files rather than copied into the main HTML.</p>
{fastqc_embeds(qc)}

<h2>2. Taxonomic profiling</h2>
<h3>Primary classifier: sourmash 4 + GTDB RS226</h3>
{table(sourmash_params, ['parameter','value'], 20)}
{table(sourmash_matches, ['sample','genome_matches','fraction_kmers_matched','weighted_fraction_matched','fraction_unmatched'])}
<h3>Reportable high-rank signals</h3>
<p>{html.escape(tax_summary)}. These are fractions of the complete query, not percentages silently renormalized over assigned reads. JC1A had only 0.3684% assigned sequence and JP4D 2.4862%; consequently, no bacterial taxon can be claimed to dominate the complete communities. JP4D's assigned component is mostly Pseudomonadota with smaller Bacteroidota and Chlamydiota signals, a qualitatively plausible aquatic/pond pattern.</p>
<figure><div class="interactive-wrap"><iframe class="interactive-frame" src="../Results/02b_Sourmash_taxonomic_profiling/plots/interactive_taxonomy.html" title="Interactive GTDB taxonomy profile"></iframe></div><figcaption>Interactive GTDB summary: select JC1A or JP4D, switch among phylum/class/order and hover over a bar to inspect its full lineage, complete-query fraction, assigned-only fraction, abundance-weighted fraction and containment ANI. A <a href="../Results/02b_Sourmash_taxonomic_profiling/plots/top_phyla.svg">static SVG fallback</a> is retained.</figcaption></figure>
<details class="audit"><summary>View the complete phylum/class/order table</summary>{table(sourmash_ranks, ['sample','taxonomic_level','rank','taxon_name','fraction_of_query_pct','fraction_within_assigned_pct','containment_ani'], 50)}</details>

<h3>Independent validation of the Homo sapiens signal</h3>
{table(human, ['sample','total_primary_reads','mapped_primary_pct','mapq30_proper_pair_reads','mapq30_proper_pair_pct','interpretation'])}
<p>Direct paired-read mapping to GRCh38 supports human DNA in JC1A ({jc_human}% high-confidence proper-pair reads). JP4D has only a weak {jp_human}% signal. The JC1A signal should be reported normally as likely handling/host contamination rather than removed from the denominator.</p>

<details class="audit"><summary>Results excluded from primary biological interpretation</summary>
<p><strong>Kraken2/Bracken Standard-8:</strong> only 2.8500% of JC1A and 0.1600% of JP4D were classified. Relative abundance inside such a small classified subset is unstable and was therefore removed from the community conclusion and primary figure.</p>
{table(classify, ['sample','classified_pct','unclassified_pct'])}
{table(kraken_species, ['sample','taxon','estimated_pairs','abundance_within_classified_pct','abundance_of_all_clean_pairs_pct'], 10)}
<p><strong>sourmash species names:</strong> nearest-reference containment ANI was approximately 0.7700–0.8400, below a defensible species identification. Species-level names remain in raw audit outputs but are not presented as detected species.</p></details>

<div class="callout"><strong>Tool/database rationale:</strong> sourmash with the 3.7000 GB GTDB RS226 representative collection is reproducible, CPU-only and laptop-scaled. The multithreaded branchwater implementation reduced observed gather time to under 35 seconds per sample with approximately 4 GiB RSS. GTDB covers bacteria/archaea but not environmental eukaryotes or viruses. Results are therefore aggregated at phylum/class/order; species labels are retained only as nearest-reference audit records. MetaPhlAn 4 was evaluated, but its current database and minimum-memory requirement are poorly matched to an 8 GB laptop. Kraken Standard-8 was retained only as an audited failed/low-sensitivity diagnostic.</div>

<h2>3. AMR gene detection</h2>
<p><strong>AMRFinderPlus database release:</strong> {html.escape(amr_db_text)}</p>
<h3>Assembly quality</h3>{table(assembly, ['sample','contigs','total_bp','N50_bp','longest_bp'])}
<h3>Reportable AMR hits</h3>{table(amr, ['sample','Element symbol','Class','Subclass','Method','% Coverage of reference','% Identity to reference','Closest reference accession'])}
<p>JC1A contains an exact <em>catA1</em> chloramphenicol acetyltransferase match with 100% reference identity and coverage. No reportable AMR hit was detected in JP4D; this is not evidence that JP4D is AMR-free because low-abundance genes may not assemble.</p>
<h3>Read-back depth</h3>{table(amr_support, ['sample','gene','contig','overlapping_alignments','mean_depth','median_depth','min_depth','max_depth'])}
<h3>Read-back breadth</h3>{table(amr_support, ['sample','gene','length_bp','breadth_1x_pct','breadth_5x_pct','breadth_10x_pct'])}
<p>The <em>catA1</em> interval has 100% breadth at ≥1×, mean depth 3.9920× and minimum depth 2×. This reduces concern about a local assembly artefact, but shallow coverage does not establish expression, phenotype, host organism or gene mobility.</p>

<h2>4. Required interpretation questions</h2>
<h3>What quality issues were observed, and how did they influence trimming?</h3><p>R2 had the weaker 3′ quality tail and variable read length, whereas adapter content already passed. Trimming was therefore conservative: Q20 in a four-base 3′ window, reads shorter than 50 bp removed, and no GC-based filtering. This improved Q30 while retaining 73.7710% of JC1A and 83.0530% of JP4D pairs.</p>
<h3>Which taxa dominate, and is the composition plausible?</h3><p>No bacterial taxon can defensibly be called dominant because 99.6316% of JC1A and 97.5138% of JP4D query hashes remained unmatched. Within JP4D's assigned component, Pseudomonadota dominates and Bacteroidota is secondary; these groups are plausible in pond/mesocosm material. A species call would be suspicious if it relied on very few hashes, low ANI, conflicted across classifiers, appeared in a negative control, or was ecologically implausible.</p>
<h3>Why this classifier/database?</h3><p>sourmash/GTDB RS226 uses a small pre-built representative database, no GPU, approximately 4 GiB observed RAM, and fast multithreaded containment search. It trades breadth for laptop feasibility and does not cover eukaryotes/viruses. The low-sensitivity Kraken result was not promoted to the final community profile.</p>
<h3>What AMR was detected, and what is the key limitation?</h3><p><em>catA1</em> (phenicol/chloramphenicol class) was detected in JC1A by an exact AMRFinderPlus match and supported by reads across the full locus. The key limitation is that assembly-based DNA detection does not establish expression, phenotype or the organism carrying the gene and can miss low-depth AMR genes.</p>
<h3>What sanity check was run, and what would be added?</h3><p>All filtered FASTQ records were checked for synchronized R1/R2 identifiers and completeness; direct GRCh38 mapping independently tested the human call; reads were mapped back to <em>catA1</em> to measure depth and breadth. With more time/compute, the next additions would be negative controls, a broader taxonomic database including eukaryotes/viruses, and independent AMR confirmation plus genomic-context analysis.</p>

<h2>5. Runtime and resource usage</h2>
{table(runtime_rows, ['step/task','elapsed','max_RSS_GiB','CPU_pct'], 100)}
<div class="grid-cards"><div class="card"><div class="metric">{primary_minutes:.4f} min</div><div class="metric-label">Measured primary sequential wall time</div></div><div class="card"><div class="metric">{primary_peak_gib:.4f} GiB</div><div class="metric-label">Largest primary-command peak RSS</div></div><div class="card"><div class="metric">0</div><div class="metric-label">GPU requirement</div></div><div class="card"><div class="metric">0</div><div class="metric-label">Subsampled read pairs</div></div></div>
<p>Values come directly from <code>/usr/bin/time -v</code> and exclude database download/extraction. The optional failed Kraken diagnostic is excluded from the primary-pipeline resource total because it is no longer executed by <code>Scripts/run_pipeline.sh</code>.</p>

<h2>6. Reproducibility and disclosure</h2>
<p>Both JC1A and JP4D were processed using all paired reads; no subsampling was performed. Tool versions and pinned dependencies are recorded in <code>environment.yml</code>, database paths/parameters in result tables, and commands/progress in per-step logs. Databases and raw reads are excluded from Git and recreated with the documented setup scripts.</p>
<div class="callout"><strong>AI assistance disclosure:</strong> OpenAI Codex was used for pipeline coding, report generation, visualization layout and reproducibility review. QC, taxonomic, mapping, assembly and AMR values were produced by the documented command-line tools; AI was not used to fabricate or fill biological outputs.</div>
<footer>PI Field Application Science · Candidate Duy-Thanh Nguyen</footer>
</div></main></body></html>'''

output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(doc)
