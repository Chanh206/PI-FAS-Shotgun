#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/config.sh"
source "${SCRIPT_DIR}/lib/common.sh"

STEP_DIR="${RESULTS_DIR}/02b_Sourmash_taxonomic_profiling"
mkdir -p "$STEP_DIR"
LOG="${STEP_DIR}/step2b.log"
: > "$LOG"
init_step "$STEP_DIR" "$LOG"
require_cmd sourmash
require_cmd /usr/bin/time
sourmash scripts fastgather --help >/dev/null 2>&1 || die "sourmash branchwater plugin is required"
[[ -s "$SOURMASH_DB" ]] || die "sourmash DB missing: $SOURMASH_DB; run 00b_setup_sourmash_database.sh"
[[ -s "$SOURMASH_TAXONOMY" ]] || die "sourmash taxonomy missing: $SOURMASH_TAXONOMY"
record_versions "${STEP_DIR}/tables/tool_versions.tsv" sourmash
sourmash info -v >> "${STEP_DIR}/tables/tool_versions.tsv" 2>&1
printf 'parameter\tvalue\ndatabase_release\tGTDB RS226\ndatabase_file\t%s\ntaxonomy_file\t%s\ndatabase_location\tlocal (pre-existing or downloaded by setup script)\nksize\t31\nscaled\t1000\nabundance_tracking\ttrue\ngather_engine\tbranchwater_fastgather\ngather_threshold_bp\t10000\n' \
    "$(basename "$SOURMASH_DB")" "$(basename "$SOURMASH_TAXONOMY")" > "${STEP_DIR}/tables/database_and_parameters.tsv"

while IFS=$'\t' read -r sample _r1 _r2 _subsample; do
    clean1="${RESULTS_DIR}/01_Quality_control/clean_reads/${sample}_R1.clean.fastq.gz"
    clean2="${RESULTS_DIR}/01_Quality_control/clean_reads/${sample}_R2.clean.fastq.gz"
    [[ -s "$clean1" && -s "$clean2" ]] || die "Clean reads missing for ${sample}"
    # A single-signature gzip file is replaced on reruns; zip collections append.
    sig="${STEP_DIR}/tables/${sample}.k31.sig.gz"
    gather="${STEP_DIR}/tables/${sample}.gather.csv"

    run_timed "${sample} sourmash sketch" "${STEP_DIR}/resources/${sample}_sketch.time.txt" \
        sourmash sketch dna -f -p k=31,scaled=1000,abund --merge "$sample" \
        -o "$sig" "$clean1" "$clean2"
    run_timed "${sample} sourmash fastgather" "${STEP_DIR}/resources/${sample}_gather.time.txt" \
        sourmash scripts fastgather "$sig" "$SOURMASH_DB" -k 31 -t 10000 \
        -c "$THREADS" -o "$gather"
    if [[ "$(wc -l < "$gather")" -gt 1 ]]; then
        run_timed "${sample} sourmash tax metagenome" "${STEP_DIR}/resources/${sample}_tax.time.txt" \
            sourmash tax metagenome -g "$gather" -t "$SOURMASH_TAXONOMY" \
            --use-abundances -F csv_summary kreport -o "$sample" --output-dir "${STEP_DIR}/tables"
    else
        note "${sample}: no GTDB match at 10 kbp threshold"
        printf 'query_name,rank,fraction,lineage\n' > "${STEP_DIR}/tables/${sample}.summarized.csv"
    fi
done < <(active_samples)

python3 "${SCRIPT_DIR}/helpers/summarize_sourmash.py" "$STEP_DIR" "$SAMPLE_SHEET"
note "sourmash profiling complete"
