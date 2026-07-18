#!/usr/bin/env bash
# Pinned laptop-scale GTDB RS226 species-representative database for sourmash.
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/config.sh"
source "${SCRIPT_DIR}/lib/common.sh"
require_cmd curl
require_cmd sourmash
require_cmd sha256sum

mkdir -p "$(dirname "$SOURMASH_DB")"
db_url="https://farm.cse.ucdavis.edu/~ctbrown/sourmash-db.new/gtdb-rs226/gtdb-reps-rs226-k31.dna.zip"
tax_url="https://farm.cse.ucdavis.edu/~ctbrown/sourmash-db.new/gtdb-rs226/gtdb-rs226.lineages.csv"
db_sha256="6f3cc74f0bdcf6f84466ba91f87d6f2bf30081d5814bdf006cafd1e9cbbeada9"
tax_sha256="1e8e4c3b1404ebeacef91b5b58477affca40ec72cf2554ca59aab3c9069cf123"
db_size=3896377378

checksum_ok() {
    local expected="$1" path="$2"
    [[ -s "$path" ]] && printf '%s  %s\n' "$expected" "$path" | sha256sum --check --status
}

if ! checksum_ok "$db_sha256" "$SOURMASH_DB"; then
    if [[ -e "$SOURMASH_DB" && "$(stat -c %s "$SOURMASH_DB")" -ge "$db_size" ]]; then
        backup="${SOURMASH_DB}.invalid.$(date +%Y%m%d%H%M%S)"
        note "Existing full-size database failed checksum; preserving it as $backup"
        mv "$SOURMASH_DB" "$backup"
    fi
    note "Downloading/resuming GTDB RS226 representative sketches (~3.7 GB)"
    curl -L --fail --retry 3 -C - -o "$SOURMASH_DB" "$db_url"
fi
if ! checksum_ok "$tax_sha256" "$SOURMASH_TAXONOMY"; then
    if [[ -e "$SOURMASH_TAXONOMY" ]]; then
        backup="${SOURMASH_TAXONOMY}.invalid.$(date +%Y%m%d%H%M%S)"
        note "Existing taxonomy failed checksum; preserving it as $backup"
        mv "$SOURMASH_TAXONOMY" "$backup"
    fi
    note "Downloading GTDB RS226 taxonomy"
    curl -L --fail --retry 3 -C - -o "$SOURMASH_TAXONOMY" "$tax_url"
fi

printf '%s  %s\n' \
    "$db_sha256" "$SOURMASH_DB" \
    "$tax_sha256" "$SOURMASH_TAXONOMY" \
    | sha256sum --check --status || die "GTDB RS226 sourmash checksum mismatch"
sourmash sig summarize "$SOURMASH_DB"
note "sourmash database ready: $SOURMASH_DB"
