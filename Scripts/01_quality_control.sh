#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/config.sh"
source "${SCRIPT_DIR}/lib/common.sh"

STEP_DIR="${RESULTS_DIR}/01_Quality_control"
mkdir -p "$STEP_DIR"
LOG="${STEP_DIR}/step1.log"
: > "$LOG"
init_step "$STEP_DIR" "$LOG"
require_cmd fastp
require_cmd fastqc
require_cmd gzip
require_cmd /usr/bin/time
record_versions "${STEP_DIR}/tables/tool_versions.tsv" fastp fastqc

processed=0
while IFS=$'\t' read -r sample r1_name r2_name subsample_pairs; do
    processed=1
    r1="${RAW_DIR}/${r1_name}"
    r2="${RAW_DIR}/${r2_name}"
    validate_fastq_pair "$r1" "$r2"
    clean_dir="${STEP_DIR}/clean_reads"
    raw_qc="${STEP_DIR}/plots/FastQC_raw/${sample}"
    clean_qc="${STEP_DIR}/plots/FastQC_clean/${sample}"
    mkdir -p "$clean_dir" "$raw_qc" "$clean_qc"

    note "Processing ${sample}; subsample_pairs=${subsample_pairs} (0 means all pairs)"
    run_timed "${sample} raw FastQC" "${STEP_DIR}/resources/${sample}_raw_fastqc.time.txt" \
        fastqc --threads "$THREADS" --outdir "$raw_qc" "$r1" "$r2"

    fastp_args=(--in1 "$r1" --in2 "$r2"
        --out1 "${clean_dir}/${sample}_R1.clean.fastq.gz"
        --out2 "${clean_dir}/${sample}_R2.clean.fastq.gz"
        --json "${STEP_DIR}/tables/${sample}.fastp.json"
        --html "${STEP_DIR}/plots/${sample}.fastp.html"
        --thread "$THREADS" --detect_adapter_for_pe --correction
        --cut_right --cut_right_window_size "$WINDOW_SIZE"
        --cut_right_mean_quality "$QUAL_PHRED"
        --qualified_quality_phred "$QUAL_PHRED"
        --unqualified_percent_limit 40 --n_base_limit 5
        --length_required "$MIN_LENGTH")
    if [[ "$subsample_pairs" =~ ^[1-9][0-9]*$ ]]; then
        fastp_args+=(--reads_to_process "$subsample_pairs")
    fi
    run_timed "${sample} fastp" "${STEP_DIR}/resources/${sample}_fastp.time.txt" \
        fastp "${fastp_args[@]}"

    run_timed "${sample} clean FastQC" "${STEP_DIR}/resources/${sample}_clean_fastqc.time.txt" \
        fastqc --threads "$THREADS" --outdir "$clean_qc" \
        "${clean_dir}/${sample}_R1.clean.fastq.gz" \
        "${clean_dir}/${sample}_R2.clean.fastq.gz"
    python3 "${SCRIPT_DIR}/helpers/check_fastq_pairs.py" \
        "${clean_dir}/${sample}_R1.clean.fastq.gz" \
        "${clean_dir}/${sample}_R2.clean.fastq.gz" "$sample" \
        "${STEP_DIR}/tables/${sample}.pair_integrity.tsv"
done < <(active_samples)
[[ "$processed" -eq 1 ]] || die "No samples enabled in $SAMPLE_SHEET"

python3 "${SCRIPT_DIR}/helpers/summarize_qc.py" "$STEP_DIR" "$SAMPLE_SHEET"
note "Quality-control step complete"
