"""Validate the supplied workbook and freeze screening before fitting models."""
import argparse
import hashlib
import itertools
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook


SECTIONS = dict(ODE=(1, 13), CE=(14, 23), CCP=(24, 35), DRES=(36, 45),
                PWB=(46, 55), FS=(56, 63))
ITEMS = [f"Q{i}" for i in range(1, 64)]
DEMOGRAPHICS = ["Age", "Gender", "Discipline", "Study level"]
GENDERS = {"Male", "Female", "Other", "Prefer not to say"}
LEVELS = {"Undergraduate (UG)", "Postgraduate (PG)", "PhD"}


def periodic(values):
    for length in (2, 3):
        template = values[:length]
        if len(set(template)) > 1:
            if np.mean(values == np.resize(template, len(values))) >= 0.8:
                return True
    return False


def longest_run(values):
    return max(len(list(group)) for _, group in itertools.groupby(values))


def discipline(value):
    label = re.sub(r"\s+", " ", value.strip())
    key = label.casefold()
    if re.match(r"^(bba\b|business bba$)", key) and "llb" not in key:
        return "Business Administration"
    aliases = {
        "b.des": "Design", "b.des fashion design": "Design",
        "b.des product design": "Design", "b.tech biotechnology": "Biotechnology",
        "b.sc biotechnology": "Biotechnology", "ba psychology": "Psychology",
        "b.tech civil engineering": "Civil Engineering",
        "b.tech mechanical engineering": "Mechanical Engineering",
        "b.tech computer science & engineering": "Computer Science and Engineering",
        "b.tech cse": "Computer Science and Engineering",
        "b.tech electronics & communication engineering": "Electronics and Communication Engineering",
        "b.tech ece": "Electronics and Communication Engineering",
        "b.a. ll.b. (honours)": "Law", "ba llb": "Law", "bba llb": "Law",
    }
    return aliases.get(key, label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("release", type=Path)
    parser.add_argument("private", type=Path)
    args = parser.parse_args()
    private = args.private.resolve()
    release = args.release.resolve()
    if private.is_relative_to(release):
        parser.error("The private directory must be outside the release.")
    private.mkdir(parents=True, exist_ok=True)
    out = release / "Appendices" / "Supplementary-Results"
    out.mkdir(parents=True, exist_ok=True)

    digest = hashlib.sha256(args.workbook.read_bytes()).hexdigest()
    book = load_workbook(args.workbook, read_only=True, data_only=False)
    if len(book.worksheets) != 1 or book.active.sheet_state != "visible":
        raise ValueError("Expected exactly one visible response worksheet")
    sheet = book.active
    rows = sheet.values
    if list(next(rows)) != DEMOGRAPHICS + ITEMS:
        raise ValueError("Unexpected response headers or column order")
    records = [(i, row) for i, row in enumerate(rows, start=2)
               if any(value is not None for value in row)]
    book.close()
    locators, cells = zip(*records)
    raw = pd.DataFrame(cells, columns=DEMOGRAPHICS + ITEMS, dtype=object)
    valid = pd.DataFrame(index=raw.index)
    for i, name in enumerate(ITEMS, 1):
        limit = 5 if i < 56 else 7
        valid[name] = raw[name].map(
            lambda value: type(value) in (int, float) and value in range(1, limit + 1)
        )
    missing = raw[ITEMS].isna()
    invalid = ~valid & ~missing
    numeric = raw[ITEMS].where(valid).astype(float)
    complete = valid.all(axis=1)
    exact = numeric.duplicated(keep=False) & complete
    runs = numeric.apply(lambda row: longest_run(row.to_numpy()), axis=1)
    periods = pd.DataFrame({
        name: numeric.loc[:, f"Q{first}":f"Q{last}"].apply(
            lambda row: row.notna().all() and periodic(row.to_numpy()), axis=1
        ) for name, (first, last) in SECTIONS.items()
    })
    severe = runs.ge(20) | (runs.ge(10) & periods.any(axis=1))
    age = raw.Age.map(lambda v: v if type(v) in (int, float) and v % 1 == 0 and v > 0
                      else np.nan)
    gender_valid = raw.Gender.isin(GENDERS)
    level_valid = raw["Study level"].isin(LEVELS)
    discipline_valid = raw.Discipline.map(
        lambda v: isinstance(v, str) and bool(v.strip()) and not v.startswith("=")
    )
    prepared = {
        "age": age, "gender_raw": raw.Gender.where(gender_valid),
        "level_raw": raw["Study level"].where(level_valid),
        "discipline_raw": raw.Discipline.where(discipline_valid),
    }
    flags = pd.DataFrame({"exact": exact, "severe": severe, "validity": ~complete})
    retained = ~flags.any(axis=1)
    indices = np.flatnonzero(retained)
    item_vectors = numeric.to_numpy()
    near = np.zeros(len(raw), dtype=bool)
    for offset, row in enumerate(indices):
        following = indices[offset + 1:]
        linked = following[np.count_nonzero(item_vectors[following] != item_vectors[row],
                                            axis=1) == 1]
        if len(linked):
            near[row] = True
            near[linked] = True
    dissent = numeric.loc[:, "Q1":"Q13"].gt(1).any(axis=1)
    eligible = dissent.where(valid.loc[:, "Q1":"Q13"].all(axis=1) | dissent)
    flags = flags.assign(run10=runs.ge(10), run20=runs.ge(20),
                         periodic=periods.any(axis=1), near=near, retained=retained)
    derived = pd.concat([pd.DataFrame(prepared), numeric, flags], axis=1)
    derived["discipline"] = derived.discipline_raw.map(discipline, na_action="ignore")
    derived["dissenter"] = eligible
    for name, (first, last) in SECTIONS.items():
        scores = numeric.loc[:, f"Q{first}":f"Q{last}"]
        derived[name] = scores.mean(axis=1, skipna=False)
    derived["FS_sum"] = numeric.loc[:, "Q56":"Q63"].sum(axis=1, min_count=8)
    derived.insert(0, "excel_row", locators)
    derived.to_csv(private / "analytical.csv", index=False)
    pd.concat([derived[["excel_row", "retained"]], flags.drop(columns="retained"),
               periods.add_prefix("period_"), runs.rename("maximum_run"),
               missing.sum(axis=1).rename("item_blanks"),
               invalid.sum(axis=1).rename("invalid_items")], axis=1).to_csv(
        private / "row-audit.csv", index=False)

    def write(name, table, index=False):
        table.to_csv(out / f"{name}.csv", index=index)

    summary = {"responses": len(raw), "exact": int(exact.sum()),
               "severe": int(severe.sum()), "validity": int((~complete).sum()),
               "excluded": int((~retained).sum()), "retained": int(retained.sum()),
               "retention_pct": 100 * float(retained.mean())}
    write("quality_summary", pd.DataFrame(summary.items(), columns=["indicator", "value"]))
    write("quality_flag_overlap", flags[["exact", "severe", "validity"]].astype(int).T
          @ flags[["exact", "severe", "validity"]].astype(int), index=True)
    write("quality_flag_combinations", flags.groupby(["exact", "severe", "validity"])
          .size().rename("n").reset_index())
    write("quality_by_section", pd.DataFrame({
        "section": periods.columns, "all_periodic": periods.sum().values,
        "retained_periodic": periods[retained].sum().values,
    }))
    write("response_validation", pd.DataFrame({
        "item": ITEMS, "missing": missing.sum().values, "invalid": invalid.sum().values,
    }))
    validations = [
        ("age_invalid_or_missing", (~age.notna()).sum()),
        ("age_17", age.eq(17).sum()),
        ("gender_invalid_or_missing", (~gender_valid).sum()),
        ("level_invalid_or_missing", (~level_valid).sum()),
        ("discipline_invalid_or_missing", (~discipline_valid).sum()),
        ("mba_labeled_ug", (raw.Discipline.eq("MBA") & raw["Study level"]
                           .eq("Undergraduate (UG)")).sum()),
        ("no_dissent_with_DRES_above_never",
         (eligible.eq(False) & numeric.loc[:, "Q36":"Q45"].gt(1).any(axis=1)).sum()),
    ]
    write("demographic_validation", pd.DataFrame(validations, columns=["check", "n"]))
    demo = []
    applicability = []
    for group, membership in [("source", np.ones(len(raw), dtype=bool)),
                              ("primary", retained)]:
        for name in DEMOGRAPHICS:
            values = raw.loc[membership, name].fillna("(Missing)")
            for category, count in values.value_counts().items():
                demo.append((group, name, category, count, 100 * count / len(values)))
        for state, vector in [("at least one ODE item above Never", eligible.eq(True)),
                              ("all ODE items Never", eligible.eq(False)),
                              ("indeterminate", eligible.isna())]:
            applicability.append((group, state, int((membership & vector).sum())))
    write("demographics", pd.DataFrame(demo, columns=["sample", "field", "category", "n",
                                                     "percentage"]))
    write("dissent_applicability", pd.DataFrame(applicability, columns=["sample", "state", "n"]))
    mapping = derived[["discipline_raw", "discipline"]].drop_duplicates().dropna()
    write("demographic_harmonization", mapping.sort_values("discipline_raw"))
    provenance = {"filename": args.workbook.name, "sha256": digest, "worksheet": sheet.title,
                  "section_f_key": "Owner confirmed 1 = Strongly disagree; 7 = Strongly agree",
                  "source_assurance": "Project owner verified responses; independent review "
                                      "covered workbook structure, codes and consistency only."}
    (private / "provenance.json").write_text(json.dumps(provenance), encoding="utf-8")
    write("provenance", pd.DataFrame(provenance.items(), columns=["field", "value"]))
    if hashlib.sha256(args.workbook.read_bytes()).hexdigest() != digest:
        raise RuntimeError("Input workbook changed during the run")
    print(json.dumps(summary, indent=2))
    print(pd.DataFrame(validations, columns=["check", "n"]).to_string(index=False))


if __name__ == "__main__":
    main()
