#!/usr/bin/env bash
set -Eeuo pipefail

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
note() { printf '[%s] %s\n' "$(date '+%F %T %z')" "$*"; }
require_cmd() { command -v "$1" >/dev/null 2>&1 || die "Required command not found: $1"; }

init_step() {
    local step_dir="$1" log_file="$2"
    mkdir -p "${step_dir}/plots" "${step_dir}/tables" "${step_dir}/resources"
    exec > >(tee -a "$log_file") 2>&1
    note "Command: $0 $*"
    note "Host: $(hostname); threads=${THREADS}"
}

run_timed() {
    local label="$1" resource_file="$2"
    shift 2
    note "START ${label}: $*"
    /usr/bin/time -v -o "$resource_file" "$@"
    note "END ${label}"
}

active_samples() {
    awk -F '\t' 'NR > 1 && $4 == 1 {print $1 "\t" $2 "\t" $3 "\t" $5}' "$SAMPLE_SHEET"
}

validate_fastq_pair() {
    local r1="$1" r2="$2"
    [[ -s "$r1" ]] || die "Missing/empty R1: $r1"
    [[ -s "$r2" ]] || die "Missing/empty R2: $r2"
    gzip -t "$r1" || die "Invalid gzip: $r1"
    gzip -t "$r2" || die "Invalid gzip: $r2"
}

record_versions() {
    local output="$1"
    shift
    : > "$output"
    for tool in "$@"; do
        if command -v "$tool" >/dev/null 2>&1; then
            printf '%s\t' "$tool" >> "$output"
            if [[ "$tool" == "bracken" ]]; then
                "$tool" -v 2>&1 | head -n 1 >> "$output"
            else
                ("$tool" --version 2>&1 || "$tool" -v 2>&1 || true) | head -n 1 >> "$output"
            fi
        else
            printf '%s\tNOT_FOUND\n' "$tool" >> "$output"
        fi
    done
}
