#!/usr/bin/env python3
import csv, sys
from pathlib import Path
step = Path(sys.argv[1]); paths = sorted((step / "tables").glob("*.amr_read_support.tsv")); rows=[]; fields=[]
for path in paths:
    with path.open() as handle:
        reader=csv.DictReader(handle, delimiter="\t")
        fields = fields or (reader.fieldnames or [])
        rows.extend(reader)
with (step / "tables" / "amr_read_support_combined.tsv").open("w", newline="") as handle:
    fields = fields or ["sample", "status"]
    writer=csv.DictWriter(handle, fields, delimiter="\t"); writer.writeheader(); writer.writerows(rows)

