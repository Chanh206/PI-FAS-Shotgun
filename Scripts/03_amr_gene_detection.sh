#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/config.sh"
source "${SCRIPT_DIR}/lib/common.sh"

STEP_DIR="${RESULTS_DIR}/03_AMR_gene_detection"
mkdir -p "$STEP_DIR"
LOG="${STEP_DIR}/step3.log"
: > "$LOG"
init_step "$STEP_DIR" "$LOG"
require_cmd megahit
require_cmd amrfinder
require_cmd /usr/bin/time
record_versions "${STEP_DIR}/tables/tool_versions.tsv" megahit amrfinder
[[ -d "$AMRFINDER_DB" ]] || die "AMRFinderPlus DB not found at ${AMRFINDER_DB}; run 00_setup_databases.sh"
AMRFINDER_ACTIVE_DB="${AMRFINDER_DB}/latest"
[[ -d "$AMRFINDER_ACTIVE_DB" ]] || die "AMRFinderPlus active DB missing: ${AMRFINDER_ACTIVE_DB}"
amrfinder --database "$AMRFINDER_ACTIVE_DB" --database_version > "${STEP_DIR}/tables/amrfinder_database_version.txt" 2>&1

while IFS=$'\t' read -r sample _r1 _r2 _subsample; do
    clean1="${RESULTS_DIR}/01_Quality_control/clean_reads/${sample}_R1.clean.fastq.gz"
    clean2="${RESULTS_DIR}/01_Quality_control/clean_reads/${sample}_R2.clean.fastq.gz"
    [[ -s "$clean1" && -s "$clean2" ]] || die "Clean reads missing for ${sample}; run step 01"
    assembly_dir="${STEP_DIR}/assemblies/${sample}"
    mkdir -p "${STEP_DIR}/assemblies"
    if [[ ! -s "${assembly_dir}/final.contigs.fa" ]]; then
        run_timed "${sample} MEGAHIT" "${STEP_DIR}/resources/${sample}_megahit.time.txt" \
            megahit -1 "$clean1" -2 "$clean2" -o "$assembly_dir" \
            --min-contig-len 500 --memory 0.8 --num-cpu-threads "$THREADS"
    else
        note "Reusing existing assembly: ${assembly_dir}/final.contigs.fa"
    fi
    run_timed "${sample} AMRFinderPlus" "${STEP_DIR}/resources/${sample}_amrfinder.time.txt" \
        amrfinder -n "${assembly_dir}/final.contigs.fa" --plus --threads "$THREADS" \
        --database "$AMRFINDER_ACTIVE_DB" \
        -o "${STEP_DIR}/tables/${sample}.amrfinder.tsv"
done < <(active_samples)

python3 "${SCRIPT_DIR}/helpers/summarize_amr.py" "$STEP_DIR" "$SAMPLE_SHEET"
note "AMR-detection step complete"
