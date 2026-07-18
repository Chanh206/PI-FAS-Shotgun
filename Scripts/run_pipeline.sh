#!/usr/bin/env bash
set -Eeuo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
start="$(date +%s)"
"${SCRIPT_DIR}/01_quality_control.sh"
"${SCRIPT_DIR}/02b_sourmash_taxonomic_profiling.sh"
"${SCRIPT_DIR}/02c_validate_human_signal.sh"
"${SCRIPT_DIR}/03_amr_gene_detection.sh"
"${SCRIPT_DIR}/03b_validate_amr_read_support.sh"
"${SCRIPT_DIR}/04_generate_report.sh"
end="$(date +%s)"
printf 'Pipeline wall time: %s seconds\n' "$((end-start))"
