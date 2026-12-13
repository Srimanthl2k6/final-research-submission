"""Prepare typed aggregate tables for the spreadsheet authoring step."""
import argparse
import csv
import json
import math
from pathlib import Path
import re


QUALITY = {
    "quality_summary", "quality_flag_overlap", "quality_flag_combinations",
    "quality_by_section", "response_validation", "demographic_validation",
    "demographic_harmonization", "model_covariate_coding", "dissent_applicability",
    "robustness_populations", "provenance", "source_provenance_match",
}
FORBIDDEN = {"excel_row", "record id", "respondent_id", "timestamp", "row_locator"}


def number(text, header):
    if not text:
        return None
    if text in ("TRUE", "FALSE", "True", "False"):
        return text.lower() == "true"
    if header in {"category", "source", "model", "syntax", "message"}:
        return text
    if text in {"Inf", "-Inf", "NaN"}:
        return text
    if re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", text):
        value = float(text)
        if math.isfinite(value):
            return value
    return text


def typed_table(source):
    with source.open(encoding="utf-8-sig", newline="") as f:
        header, *rows = csv.reader(f)
    header = [label or "criterion" for label in header]
    if FORBIDDEN.intersection(label.lower() for label in header):
        raise ValueError(f"Restricted field in {source.name}")
    return [header, *[[number(value, column) for value, column in zip(row, header, strict=True)]
                      for row in rows]]


def build_payload(release):
    payload = {"statistical": [], "quality": []}
    base = release / "Appendices" / "Supplementary-Results"
    for table in sorted(base.glob("*.csv")):
        table_values = typed_table(table)
        relative = table.relative_to(release).as_posix()
        item = {"title": table.stem, "source": relative, "rows": table_values}
        payload["statistical"].append(item)
        if table.stem in QUALITY:
            payload["quality"].append(item)
    for file in sorted((release / "Tables").glob("*.csv")):
        if file.name[0].isdigit():
            continue
        payload["statistical"].append({"title": file.stem, "rows": typed_table(file),
                                       "source": file.relative_to(release).as_posix()})
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(build_payload(args.release), ensure_ascii=False),
                           encoding="utf-8")


if __name__ == "__main__":
    main()
