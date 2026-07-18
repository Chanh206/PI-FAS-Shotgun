#!/usr/bin/env bash
# Map cleaned reads back to assemblies and quantify coverage across AMR loci.
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/config.sh"
source "${SCRIPT_DIR}/lib/common.sh"

STEP_DIR="${RESULTS_DIR}/03b_AMR_read_support"
mkdir -p "$STEP_DIR"
LOG="${STEP_DIR}/step3b.log"
: > "$LOG"
init_step "$STEP_DIR" "$LOG"
require_cmd minimap2
require_cmd samtools
require_cmd /usr/bin/time
record_versions "${STEP_DIR}/tables/tool_versions.tsv" minimap2 samtools

found=0
while IFS=$'\t' read -r sample _r1 _r2 _subsample; do
    amr="${RESULTS_DIR}/03_AMR_gene_detection/tables/${sample}.amrfinder.tsv"
    assembly="${RESULTS_DIR}/03_AMR_gene_detection/assemblies/${sample}/final.contigs.fa"
    clean1="${RESULTS_DIR}/01_Quality_control/clean_reads/${sample}_R1.clean.fastq.gz"
    clean2="${RESULTS_DIR}/01_Quality_control/clean_reads/${sample}_R2.clean.fastq.gz"
    [[ -s "$amr" && -s "$assembly" && -s "$clean1" && -s "$clean2" ]] || continue
    if ! awk -F '\t' 'NR>1 && $10=="AMR" {found=1} END{exit !found}' "$amr"; then
        note "${sample}: no AMR rows; skipping read-back mapping"
        continue
    fi
    found=1
    bam="${STEP_DIR}/tables/${sample}.assembly_mapped.bam"
    run_timed "${sample} read-back mapping" "${STEP_DIR}/resources/${sample}_assembly_mapping.time.txt" \
        bash -o pipefail -c 'minimap2 -ax sr -t "$5" "$1" "$2" "$3" | samtools view -@ "$5" -b -F 2308 - | samtools sort -@ "$5" -o "$4" -' \
        _ "$assembly" "$clean1" "$clean2" "$bam" "$THREADS"
    samtools index -@ "$THREADS" "$bam"
    python3 "${SCRIPT_DIR}/helpers/summarize_amr_read_support.py" \
        "$sample" "$amr" "$bam" "${STEP_DIR}/tables/${sample}.amr_read_support.tsv" \
        "${STEP_DIR}/tables"
done < <(active_samples)

python3 "${SCRIPT_DIR}/helpers/combine_amr_read_support.py" "$STEP_DIR"
[[ "$found" -eq 1 ]] || note "No AMR loci found in active samples"
note "AMR read-support validation complete"
