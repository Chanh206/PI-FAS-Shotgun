#!/usr/bin/env bash
set -Eeuo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/config.sh"
mkdir -p "$REPORT_DIR"
python3 "${SCRIPT_DIR}/helpers/generate_report.py" "$PROJECT_DIR" "${REPORT_DIR}/PI_FAS.html"
printf 'Report written: %s\n' "${REPORT_DIR}/PI_FAS.html"
