#!/usr/bin/env bash
# Orthogonal check of Kraken Homo calls by direct short-read alignment to GRCh38.
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/config.sh"
source "${SCRIPT_DIR}/lib/common.sh"

STEP_DIR="${RESULTS_DIR}/02c_Human_signal_validation"
mkdir -p "$STEP_DIR"
LOG="${STEP_DIR}/step2c.log"
: > "$LOG"
init_step "$STEP_DIR" "$LOG"
require_cmd minimap2
require_cmd samtools
require_cmd /usr/bin/time
[[ -s "$HUMAN_MMI" ]] || die "Human minimap2 index missing: $HUMAN_MMI"
record_versions "${STEP_DIR}/tables/tool_versions.tsv" minimap2 samtools
printf 'parameter\tvalue\nreference_build\tGRCh38/hg38\nreference_index_file\t%s\nreference_location\tlocal\nmapper_preset\tsr\nhigh_confidence_MAPQ\t30\nhigh_confidence_requirement\tproper_pair_and_primary\n' \
    "$(basename "$HUMAN_MMI")" > "${STEP_DIR}/tables/reference_and_parameters.tsv"
printf 'sample\ttotal_primary_reads\tmapped_primary_reads\tmapped_primary_pct\tmapq30_primary_reads\tmapq30_primary_pct\tmapq30_proper_pair_reads\tmapq30_proper_pair_pct\tinterpretation\n' \
    > "${STEP_DIR}/tables/human_mapping_summary.tsv"

while IFS=$'\t' read -r sample _r1 _r2 _subsample; do
    clean1="${RESULTS_DIR}/01_Quality_control/clean_reads/${sample}_R1.clean.fastq.gz"
    clean2="${RESULTS_DIR}/01_Quality_control/clean_reads/${sample}_R2.clean.fastq.gz"
    [[ -s "$clean1" && -s "$clean2" ]] || die "Clean reads missing for ${sample}"
    tmp_bam="/tmp/pi_fas_${sample}_human_${$}.bam"
    high_bam="${STEP_DIR}/tables/${sample}.GRCh38.mapq30.proper.bam"

    run_timed "${sample} GRCh38 mapping" "${STEP_DIR}/resources/${sample}_human_mapping.time.txt" \
        bash -o pipefail -c 'minimap2 -ax sr -t "$5" "$1" "$2" "$3" | samtools view -@ "$5" -b - | samtools sort -@ "$5" -o "$4" -' \
        _ "$HUMAN_MMI" "$clean1" "$clean2" "$tmp_bam" "$THREADS"

    total="$(samtools view -@ "$THREADS" -c -F 2304 "$tmp_bam")"
    mapped="$(samtools view -@ "$THREADS" -c -F 2308 "$tmp_bam")"
    mapq30="$(samtools view -@ "$THREADS" -c -q 30 -F 2308 "$tmp_bam")"
    proper="$(samtools view -@ "$THREADS" -c -q 30 -f 2 -F 2308 "$tmp_bam")"
    samtools view -@ "$THREADS" -b -q 30 -f 2 -F 2308 "$tmp_bam" -o "$high_bam"
    samtools index -@ "$THREADS" "$high_bam"
    python3 "${SCRIPT_DIR}/helpers/write_human_mapping_row.py" \
        "${STEP_DIR}/tables/human_mapping_summary.tsv" "$sample" "$total" "$mapped" "$mapq30" "$proper"
    rm -f "$tmp_bam"
done < <(active_samples)
note "Human-signal validation complete"
