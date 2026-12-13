"""Compare workbook provenance separately from the statistical pipeline.

Use two explicitly supplied files. This emits no answer values, row locations,
record identifiers or respondent-vector digests.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from openpyxl import load_workbook


def vectors(sheet, start):
    rows = sheet.values
    header = next(rows)[start:start + 67]
    assert header[:4] == ("Age", "Gender", "Discipline", "Study level")
    assert header[4:] == tuple(f"Q{i}" for i in range(1, 64))
    result = Counter()
    for row in rows:
        record = row[start:start + 67]
        if any(x is not None for x in record):
            text = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
            result[hashlib.sha256(text.encode("utf-8")).digest()] += 1
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("selected", type=Path)
    parser.add_argument("partitioned", type=Path)
    args = parser.parse_args()
    selected = load_workbook(args.selected, read_only=True)
    partitioned = load_workbook(args.partitioned, read_only=True)
    responses = vectors(selected.active, 0)
    labels = {sheet.title: vectors(sheet, 2) for sheet in partitioned.worksheets}
    union = sum(labels.values(), Counter())
    results = {label: {"rows": group.total(), "matches": (group & responses).total()}
               for label, group in labels.items()}
    print(json.dumps({
        "selected_records": responses.total(),
        "partitioned_records": union.total(),
        "equal_multisets": responses == union,
        "source_checksums": {
            "selected_workbook": hashlib.sha256(args.selected.read_bytes()).hexdigest(),
            "partitioned_workbook": hashlib.sha256(args.partitioned.read_bytes()).hexdigest(),
        },
        "label_matches": results,
    }, indent=2))


if __name__ == "__main__":
    main()
