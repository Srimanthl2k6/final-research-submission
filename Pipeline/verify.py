"""Reconcile the input, independent estimates, aggregate tables and release files."""
import argparse
from collections import Counter
import csv
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
import re
from zipfile import ZipFile

import numpy as np
from openpyxl import load_workbook
import pandas as pd
from pypdf import PdfReader
from scipy import stats
from statsmodels.regression.linear_model import OLS

from correlations import METHODS, MEASURES, load_inputs, pair_data
from package_tables import build_payload


def close(a, b, *, atol=3e-12, rtol=1e-9):
    np.testing.assert_allclose(a, b, atol=atol, rtol=rtol, equal_nan=True)


def holm(p):
    p = np.array(p)
    order = np.argsort(p)
    adjusted = np.zeros(len(p))
    adjusted[order] = np.minimum(1, np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1)))
    return adjusted


def read(source, name, **kwargs):
    return pd.read_csv(source / f"{name}.csv", float_precision="round_trip", **kwargs)


def verify_screen(workbook, derived, source):
    wb = load_workbook(workbook, read_only=True)
    lines = list(wb.active.values)
    records = [list(row) for row in lines[1:] if any(x is not None for x in row)]
    values = [tuple(row[4:]) for row in records]
    sets = Counter(values)
    exact = np.array([sets[row] > 1 for row in values])
    rows = []
    for row in values:
        repeated = max(len(match.group()) // 2 for match in re.finditer(
            r"(\d,)(?:\1)*", "".join(f"{v}," for v in row)))
        periodic = False
        for section in (row[:13], row[13:23], row[23:35], row[35:45], row[45:55], row[55:]):
            for period in (2, 3):
                template = section[:period]
                hits = sum(value == template[i % period] for i, value in enumerate(section))
                periodic |= len(set(template)) > 1 and 5 * hits >= 4 * len(section)
        bad = any(not isinstance(value, (int, float)) or not 1 <= value <= (5 if i < 55 else 7)
                  or value % 1 != 0 for i, value in enumerate(row))
        rows.append((repeated >= 20 or (repeated >= 10 and periodic), bad, max(row[:13]) > 1))
    severe, invalid, dissent = np.array(rows).T
    retained = ~(exact | severe | invalid)
    np.testing.assert_array_equal(derived.retained, retained)
    np.testing.assert_array_equal(derived.dissenter, dissent)
    summary = read(source, "quality_summary").set_index("indicator").value
    close(summary.loc[["responses", "exact", "severe", "validity", "excluded", "retained"]],
          [len(records), exact.sum(), severe.sum(), invalid.sum(), (~retained).sum(), retained.sum()])
    mask = np.column_stack([exact, severe, invalid]).astype(int)
    close(mask.T @ mask, read(source, "quality_flag_overlap", index_col=0).to_numpy())
    close(np.array(values), derived[[f"Q{i}" for i in range(1, 64)]])
    matrix = np.array(values)
    for measure, (start, stop) in zip(MEASURES, ((0, 13), (13, 23), (23, 35), (35, 45),
                                                (45, 55), (55, 63))):
        score = matrix[:, start:stop].mean(axis=1)
        close(score, derived[measure])
        use = retained & dissent if measure == "DRES" else retained
        z = score[use]
        row = read(source, "construct_statistics").set_index("measure").loc[measure]
        close([len(z), z.mean(), z.std(ddof=1), np.median(z), z.min(), z.max()],
              [row.n, row["mean"], row.sd, row["median"], row["min"], row["max"]])
        variance = matrix[use, start:stop].var(axis=0, ddof=1).sum()
        count = stop - start
        alpha = count / (count - 1) * (1 - variance /
                                       matrix[use, start:stop].sum(axis=1).var(ddof=1))
        reliability = read(source, "reliability").query(
            "estimate_type == 'Raw alpha'").set_index("construct")
        close(alpha, reliability.loc[measure, "estimate"])
        poly = read(source, f"polychoric_{measure}", index_col=0).to_numpy()
        close(poly, poly.T)
        close(np.diag(poly), np.ones(count))
    close(matrix[:, 55:].sum(axis=1), derived.FS_sum)
    demographic = read(source, "demographics")
    for membership, label in ((np.ones(len(records), dtype=bool), "source"), (retained, "primary")):
        for i, field in enumerate(("Age", "Gender", "Discipline", "Study level")):
            expected = {str(k): n for k, n in Counter(np.array(records, dtype=object)[membership, i])
                        .items()}
            got = demographic.query("sample == @label and field == @field")
            assert dict(zip(got.category.astype(str), got.n)) == expected
    assert read(source, "response_validation")[["missing", "invalid"]].sum().sum() == 0


def contingency_tau(a, b):
    i, j = np.triu_indices(len(a), 1)
    sa, sb = np.sign(a[i] - a[j]), np.sign(b[i] - b[j])
    return (sa * sb).sum() / math.sqrt(np.count_nonzero(sa) * np.count_nonzero(sb))


def design(frame, include_covars=True):
    if include_covars:
        groups = pd.get_dummies(frame[["gender", "study level", "discipline"]],
                                drop_first=True, dtype=float)
        return np.column_stack([np.ones(len(frame)), frame.age.to_numpy(), groups.to_numpy()])
    return np.ones((len(frame), 1))


def verify_correlations(d, source):
    table = read(source, "correlations")
    assert len(table) == 60
    matrices = {method: read(source, f"correlation_matrix_{method}", index_col=0)
                for method in METHODS}
    for a, b in combinations(MEASURES, 2):
        frame = pair_data(d, a, b)
        x, y = frame[a].to_numpy(), frame[b].to_numpy()
        xa, xb = stats.rankdata(x), stats.rankdata(y)
        demographics = design(frame)
        residual_maker = np.eye(len(x)) - demographics @ np.linalg.pinv(demographics)
        partial = np.corrcoef(residual_maker @ x, residual_maker @ y)[0, 1]
        expected = (np.corrcoef(x, y)[0, 1], np.corrcoef(xa, xb)[0, 1],
                    contingency_tau(x, y), partial)
        for method, estimate in zip(METHODS, expected, strict=True):
            row = table.query("method == @method and x == @a and y == @b").iloc[0]
            close(estimate, row.r)
            close(estimate, matrices[method].loc[a, b])
            close(estimate, matrices[method].loc[b, a])
            assert row.n == len(frame)
            if method != "partial_pearson":
                assert row.resample_success == 5000
    for _, rows in table.groupby("method"):
        close(rows.p_holm, holm(rows.p))
    for x, y in combinations(matrices.values(), 2):
        assert not np.allclose(x, y)


def refit(frame, outcome, focal):
    x = np.column_stack([np.stack(focal, axis=1), design(frame)])
    fit = OLS(frame[outcome].to_numpy(), x).fit(cov_type="HC3", use_t=True)
    return fit


def verify_models(d, source):
    models = pd.concat([read(source, name) for name in
                        ("regression", "moderation", "indirect_associations")], ignore_index=True)
    paths = read(source, "indirect_paths")
    primary = read(source, "decisions").set_index("hypothesis")
    robustness = read(source, "hypothesis_robustness")
    clusters = read(source, "clustered_sensitivity").set_index("hypothesis")
    populations = read(source, "robustness_populations").set_index("scenario")
    for _, block in models.groupby("family"):
        close(block.p_holm, holm(block.p))
    for h in models.itertuples():
        number = int(h.hypothesis[1:])
        strain = h.hypothesis in {"H3", "H4", "H5", "H13", "H14"}
        frame = d[d.dissenter.eq(True)] if strain else d
        x, y = frame[h.predictor].to_numpy(), h.outcome
        assert len(frame) == h.n
        if h.hypothesis.startswith("H") and number <= 10:
            fit, term = refit(frame, y, [x]), 0
        elif h.hypothesis in ("H11", "H12"):
            ce = frame.CE.to_numpy() - frame.CE.mean()
            centered = x - x.mean()
            fit, term = refit(frame, y, [centered, ce, centered * ce]), 2
        else:
            med = "DRES" if strain else "CE"
            a = refit(frame, med, [x])
            b = refit(frame, y, [x, frame[med].to_numpy()])
            total = refit(frame, y, [x])
            sub = paths.query("hypothesis == @h.hypothesis").set_index("path")
            for label, path_fit, key in (("a", a, 0), ("b", b, 1), ("direct", b, 0),
                                         ("total", total, 0)):
                row = sub.loc[label]
                close([row.estimate, row.se, row.p],
                      [path_fit.params[key], path_fit.bse[key], path_fit.pvalues[key]])
            close(h.estimate, a.params[0] * b.params[1])
            close(h.p, max(a.pvalues[0], b.pvalues[1]))
            assert h.bootstrap_success == h.bootstrap_target == 5000
            fit = None
        if fit is not None:
            close([h.estimate, h.se, h.statistic, h.p, h.r_squared, h.adjusted_r_squared],
                  [fit.params[term], fit.bse[term], fit.tvalues[term], fit.pvalues[term],
                   fit.rsquared, fit.rsquared_adj])
            close([h.low, h.high], fit.conf_int()[term])
        distinct = robustness.query(
            "hypothesis == @h.hypothesis and score == 'FS_mean' and scenario == equivalent_to")
        nominal = (distinct.p_holm < .05) & ((distinct.low > 0) | (distinct.high < 0))
        if h.direction:
            nominal &= np.sign(distinct.estimate) == h.direction
        cluster_ok = True
        if h.hypothesis in clusters.index:
            cluster = clusters.loc[h.hypothesis]
            close([h.estimate, h.se, h.low, h.high, h.p_holm],
                  [cluster.estimate, cluster.se, cluster.low, cluster.high, cluster.p_holm])
            cluster_ok = cluster.p_holm < .05 and (cluster.low > 0 or cluster.high < 0)
        expected = "Exploratory" if h.hypothesis.startswith("E") else (
            "Supported" if nominal.all() and cluster_ok else
            "Not supported" if not nominal.any() else "Inconclusive")
        assert primary.loc[h.hypothesis, "classification"] == expected
        assert primary.loc[h.hypothesis, "nominal_scenarios"] == nominal.sum()
    assert populations.loc["additional_quality", "n"] == (~(d.exact | d.near | d.run10 |
                                                           d.periodic)).sum()
    assert primary.loc["H15", "classification"] == "Incomplete"
    diagnostics = read(source, "regression_diagnostics")
    assert (diagnostics.design_rank == diagnostics.design_columns).all()
    assert diagnostics.max_leverage.max() < 1


def verify_measurement(source):
    efa = read(source, "efa_summary")
    assert set(efa.construct) == set(MEASURES)
    assert efa.completed_parallel.eq(200).all()
    assert efa.max_difference_with_psych.max() < 5e-4
    rel = read(source, "reliability")
    boot = rel[rel.planned.notna()]
    assert (boot.successful == boot.planned).all()
    assert ((boot.lower <= boot.estimate) & (boot.estimate <= boot.upper)).all()
    load = read(source, "efa_loading_bootstrap")
    assert load.usable.min() >= .95 * load.attempts.max()
    cfa = read(source, "cfa_fit")
    assert len(cfa) == 10 and cfa.converged.all() and cfa.admissible.all()
    assert set(cfa.n) == {435, 439}
    fits = read(source, "cfa_loadings")
    assert fits.standardized.abs().max() <= 1
    for estimate in ("cfi.scaled", "cfi.robust", "rmsea.scaled", "rmsea.robust", "srmr"):
        assert cfa[estimate].notna().all()


def verify_workbooks(release):
    payload = build_payload(release)
    counts = {}
    for key, name in (("statistical", "Statistical-results.xlsx"),
                      ("quality", "Data-quality-audit.xlsx")):
        path = release / "Appendices" / name
        book = load_workbook(path, read_only=True)
        assert len(book.sheetnames) == len(payload[key]) + 1
        index = list(book["Index"].iter_rows(min_row=6, min_col=3, values_only=True))
        entries = {row[1]: (row[0], row[2]) for row in index if row[0]}
        count = 0
        for table in payload[key]:
            sheet, expected_count = entries[table["source"]]
            rows = table["rows"]
            parsed = list(book[sheet].iter_rows(min_row=5, min_col=3, max_col=2 + len(rows[0]),
                                              max_row=4 + len(rows), values_only=True))
            assert len(parsed) - 1 == expected_count
            for j, (target, actual) in enumerate(zip(rows, parsed, strict=True)):
                for k, (a, b) in enumerate(zip(target, actual, strict=True)):
                    if isinstance(a, (float, int)) and not isinstance(a, bool):
                        if not isinstance(b, (float, int)) or not math.isclose(
                                a, b, rel_tol=2e-14, abs_tol=1e-300):
                            raise ValueError((sheet, j, k, a, b))
                    else:
                        assert a == b, (sheet, j, k, a, b)
                    count += 1
        counts[name] = count
        with ZipFile(path) as package:
            assert not any("externalLink" in name or "vbaProject" in name
                           for name in package.namelist())
        book.close()
    return counts


def verify_release_documents(release):
    document_pages = {}
    for p in release.rglob("*.pdf"):
        pdf = PdfReader(p)
        assert len(pdf.pages)
        for page in pdf.pages:
            assert float(page.mediabox.width) > 0 and float(page.mediabox.height) > 0
        if p.parent.name != "Figures":
            document_pages[p.relative_to(release).as_posix()] = len(pdf.pages)
    assert document_pages["One-Page-Research-Summary.pdf"] == 1
    for p in release.rglob("*.docx"):
        assert p.with_suffix(".pdf").exists(), p.name
        with ZipFile(p) as package:
            assert not any("embedding" in n or "vbaProject" in n for n in package.namelist())
            if p.name == "Research-Report.docx":
                chart_names = ("01-conceptual", "02-workflow", "03-distributions",
                               "04-reliability", "05-scree", "06-factors", "07-heatmap",
                               "08-regression", "09-moderation", "10-indirect", "11-robustness")
                original_charts = {hashlib.sha256(
                    (release / "Figures" / f"{name}.png").read_bytes()).hexdigest()
                                   for name in chart_names}
                embedded = {hashlib.sha256(package.read(name)).hexdigest()
                            for name in package.namelist() if name.startswith("word/media/")}
                assert embedded == original_charts
    for p in release.rglob("*.md"):
        for url in re.findall(r"\[[^\]]+\]\(([^)]+)\)", p.read_text(encoding="utf-8")):
            if not url.startswith(("https://", "http://", "#")):
                assert (p.parent / url.split("#")[0]).exists(), (p.name, url)
    return document_pages


def verify_table_mirrors(release, source):
    source_tables = {
        "02-demographics": "demographics", "03-descriptives": "construct_statistics",
        "04-reliability": "reliability", "05-efa": "efa_summary", "06-cfa": "cfa_fit",
        "07-pearson": "correlation_matrix_pearson", "08-regression": "regression",
        "09-moderation": "moderation", "10-indirect": "indirect_associations",
        "11-populations": "robustness_populations", "12-decisions": "decisions",
        "07-Pearson-Matrix-Verified": "correlation_matrix_pearson",
    }
    for target, original in source_tables.items():
        assert (release / "Tables" / f"{target}.csv").read_bytes() == (
            source / f"{original}.csv").read_bytes()
    csvs = list(release.rglob("*.csv"))
    assert len(csvs) > 60
    forbidden = {"record id", "respondent_id", "timestamp", "excel_row", "source_row",
                 "row_locator"}
    for path in csvs:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            assert not forbidden.intersection(label.lower() for label in next(csv.reader(handle)))
    assert {p.name for p in release.rglob("*.xlsx")} == {
        "Statistical-results.xlsx", "Data-quality-audit.xlsx",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("analytical", type=Path)
    parser.add_argument("release", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    source = args.release / "Appendices" / "Supplementary-Results"
    digest = hashlib.sha256(args.workbook.read_bytes()).hexdigest()
    assert read(source, "provenance").set_index("field").loc["sha256", "value"] == digest
    data = pd.read_csv(args.analytical)
    verify_screen(args.workbook, data, source)
    print("Independently verified source, screening, scores, demographics and raw alpha")
    model_data = load_inputs(args.analytical, source)
    verify_correlations(model_data, source)
    print("Independently verified all 60 coefficients, matrices, and Holm adjustments")
    verify_models(model_data, source)
    print("Independently refitted 12 HC3 models and all four indirect path structures")
    verify_measurement(source)
    print("Verified measurement diagnostics, bootstrap yields and CFA fit summaries")
    verify_table_mirrors(args.release, source)
    workbooks = verify_workbooks(args.release)
    pages = verify_release_documents(args.release)
    summary = dict(workbook_sha256=digest, workbook_cells=workbooks, document_pages=pages)
    args.report.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
