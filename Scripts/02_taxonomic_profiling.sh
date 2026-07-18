#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/config.sh"
source "${SCRIPT_DIR}/lib/common.sh"

STEP_DIR="${RESULTS_DIR}/02_Taxonomic_profiling"
mkdir -p "$STEP_DIR"
LOG="${STEP_DIR}/step2.log"
: > "$LOG"
init_step "$STEP_DIR" "$LOG"
require_cmd kraken2
require_cmd bracken
require_cmd /usr/bin/time
[[ -s "${KRAKEN_DB}/hash.k2d" ]] || die "Kraken DB not found at ${KRAKEN_DB}; run 00_setup_databases.sh"
record_versions "${STEP_DIR}/tables/tool_versions.tsv" kraken2 bracken
printf 'parameter\tvalue\ndatabase\t%s\nconfidence\t%s\nbracken_levels\tG,S\nbracken_read_length\t%s\n' \
    "$KRAKEN_DB" "$KRAKEN_CONFIDENCE" "$BRACKEN_READ_LEN" > "${STEP_DIR}/tables/database_and_parameters.tsv"

while IFS=$'\t' read -r sample _r1 _r2 _subsample; do
    clean1="${RESULTS_DIR}/01_Quality_control/clean_reads/${sample}_R1.clean.fastq.gz"
    clean2="${RESULTS_DIR}/01_Quality_control/clean_reads/${sample}_R2.clean.fastq.gz"
    [[ -s "$clean1" && -s "$clean2" ]] || die "Clean reads missing for ${sample}; run step 01"
    report="${STEP_DIR}/tables/${sample}.kraken2.report.tsv"
    run_timed "${sample} Kraken2" "${STEP_DIR}/resources/${sample}_kraken2.time.txt" \
        kraken2 --db "$KRAKEN_DB" --threads "$THREADS" --paired --gzip-compressed \
        --confidence "$KRAKEN_CONFIDENCE" --minimum-hit-groups 2 \
        --report "$report" --report-zero-counts \
        --output "${STEP_DIR}/tables/${sample}.kraken2.classifications.tsv" \
        "$clean1" "$clean2"
    for level in G S; do
        run_timed "${sample} Bracken ${level}" "${STEP_DIR}/resources/${sample}_bracken_${level}.time.txt" \
            bracken -d "$KRAKEN_DB" -i "$report" \
            -o "${STEP_DIR}/tables/${sample}.bracken.${level}.tsv" \
            -w "${STEP_DIR}/tables/${sample}.bracken.${level}.report.tsv" \
            -r "$BRACKEN_READ_LEN" -l "$level" -t 10
    done
done < <(active_samples)

python3 "${SCRIPT_DIR}/helpers/summarize_taxonomy.py" "$STEP_DIR" "$SAMPLE_SHEET"
note "Taxonomic-profiling step complete"
