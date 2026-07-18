#!/usr/bin/env bash
# Central configuration. Every path is derived from this file, so scripts may
# be launched from any working directory.
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd -- "${SCRIPT_DIR}/.." && pwd)"
RAW_DIR="${PROJECT_DIR}/raw_data"
RESULTS_DIR="${PROJECT_DIR}/Results"
REPORT_DIR="${PROJECT_DIR}/Report"
DATABASE_DIR="${DATABASE_DIR:-${PROJECT_DIR}/Databases}"

SAMPLE_SHEET="${SCRIPT_DIR}/samples.tsv"
THREADS="${THREADS:-4}"
KRAKEN_DB="${KRAKEN_DB:-${DATABASE_DIR}/k2_standard_08_GB_20260626}"
AMRFINDER_DB="${AMRFINDER_DB:-${DATABASE_DIR}/amrfinderplus}"
METAPHLAN_DB="${METAPHLAN_DB:-${DATABASE_DIR}/metaphlan}"
SOURMASH_DB="${SOURMASH_DB:-${DATABASE_DIR}/sourmash/gtdb-reps-rs226-k31.dna.zip}"
SOURMASH_TAXONOMY="${SOURMASH_TAXONOMY:-${DATABASE_DIR}/sourmash/gtdb-rs226.lineages.csv}"
HUMAN_MMI="${HUMAN_MMI:-${DATABASE_DIR}/human/GRCh38.mmi}"
KRAKEN_CONFIDENCE="${KRAKEN_CONFIDENCE:-0.10}"
SETUP_KRAKEN="${SETUP_KRAKEN:-0}"
BRACKEN_LEVEL="${BRACKEN_LEVEL:-S}"
# Clean JC1A reads average ~191 nt; 200 is the nearest pre-built Bracken length.
BRACKEN_READ_LEN="${BRACKEN_READ_LEN:-200}"

# fastp settings chosen conservatively because the source is already
# adapter-trimmed. Quality trim only the low-quality 3' tail, retain >=50 nt.
QUAL_PHRED="${QUAL_PHRED:-20}"
WINDOW_SIZE="${WINDOW_SIZE:-4}"
MIN_LENGTH="${MIN_LENGTH:-50}"

export PROJECT_DIR RAW_DIR RESULTS_DIR REPORT_DIR DATABASE_DIR SAMPLE_SHEET
export THREADS KRAKEN_DB KRAKEN_CONFIDENCE BRACKEN_LEVEL BRACKEN_READ_LEN
export SETUP_KRAKEN
export AMRFINDER_DB
export METAPHLAN_DB HUMAN_MMI
export SOURMASH_DB SOURMASH_TAXONOMY
export QUAL_PHRED WINDOW_SIZE MIN_LENGTH
