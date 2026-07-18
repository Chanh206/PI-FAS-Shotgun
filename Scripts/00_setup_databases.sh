#!/usr/bin/env bash
# Updates AMRFinderPlus. The rejected low-sensitivity Kraken diagnostic can be
# reproduced explicitly with SETUP_KRAKEN=1 (~5.5 GB download/~7.5 GB index).
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/config.sh"
source "${SCRIPT_DIR}/lib/common.sh"

mkdir -p "$DATABASE_DIR"
require_cmd curl
require_cmd tar
require_cmd md5sum

archive="${DATABASE_DIR}/k2_standard_08_GB_20260626.tar.gz"
md5_file="${archive}.md5"
base_url="https://genome-idx.s3.amazonaws.com/kraken"

if [[ "$SETUP_KRAKEN" == "1" && ( ! -s "${KRAKEN_DB}/hash.k2d" || ! -s "${KRAKEN_DB}/opts.k2d" || ! -s "${KRAKEN_DB}/taxo.k2d" ) ]]; then
    note "Downloading pinned Kraken2 Standard-8 database (2026-06-26)"
    curl -L --fail --retry 3 -o "$md5_file" \
        "${base_url}/standard_08_GB_20260626/standard_08_GB.md5"
    # The published manifest lists all extracted files and, on its final line,
    # the archive itself. Select by basename instead of taking the first hash.
    expected="$(awk -v name="$(basename "$archive")" '$2 == name {print $1}' "$md5_file")"
    [[ -n "$expected" ]] || die "Archive checksum not present in published MD5 manifest"
    observed=""
    [[ -s "$archive" ]] && observed="$(md5sum "$archive" | awk '{print $1}')"
    if [[ "$expected" != "$observed" ]]; then
        curl -L --fail --retry 3 -C - -o "$archive" \
            "${base_url}/k2_standard_08_GB_20260626.tar.gz"
        observed="$(md5sum "$archive" | awk '{print $1}')"
    else
        note "Reusing checksum-valid archive: $archive"
    fi
    [[ "$expected" == "$observed" ]] || die "Kraken database MD5 mismatch"
    mkdir -p "$KRAKEN_DB"
    tar -xzf "$archive" -C "$KRAKEN_DB"
    (cd "$KRAKEN_DB" && md5sum -c <(awk '$2 !~ /\.tar\.gz$/' "$md5_file"))
elif [[ "$SETUP_KRAKEN" == "1" ]]; then
    note "Kraken database already present: $KRAKEN_DB"
else
    note "Skipping optional Kraken database (set SETUP_KRAKEN=1 to reproduce the diagnostic)"
fi

require_cmd amrfinder_update
note "Updating AMRFinderPlus database"
mkdir -p "$AMRFINDER_DB"
amrfinder_update --database "$AMRFINDER_DB"
note "Database setup complete"
