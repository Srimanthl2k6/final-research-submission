"""Estimate each correlation method and its own 15-comparison Holm family."""
import argparse
from itertools import combinations
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import scipy
from scipy import stats
from statsmodels.stats.multitest import multipletests


MEASURES = ["ODE", "CE", "CCP", "DRES", "PWB", "FS"]
METHODS = ["pearson", "spearman", "kendall", "partial_pearson"]
BOOTSTRAPS = 5000


def load_inputs(private, output):
    d = pd.read_csv(private)
    d = d.loc[d.retained].copy()
    mapping = pd.read_csv(output / "model_covariate_coding.csv")
    for field, column in (("gender", "gender_raw"), ("study level", "level_raw"),
                          ("discipline", "discipline_raw")):
        key = mapping.loc[mapping.field.eq(field)].set_index("source").model
        d[field] = d[column].map(key)
    return d


def pair_data(d, a, b):
    columns = [a, b, "age", "gender", "study level", "discipline"]
    return d.loc[d.dissenter.eq(True) if "DRES" in (a, b) else d.retained,
                 columns].dropna()


def covariates(frame):
    categorical = pd.get_dummies(frame[["gender", "study level", "discipline"]],
                                 drop_first=True, dtype=float)
    return np.column_stack([np.ones(len(frame)), frame.age, categorical])


def partial(frame):
    design = covariates(frame)
    scores = frame.iloc[:, :2].to_numpy()
    coeff, _, rank, _ = np.linalg.lstsq(design, scores, rcond=None)
    resids = scores - design @ coeff
    coefficient = stats.pearsonr(*resids.T).statistic
    df = len(scores) - rank - 1
    significance = 2 * stats.t.sf(abs(coefficient) * np.sqrt(df / (1 - coefficient**2)), df)
    z = np.arctanh(coefficient)
    width = stats.norm.ppf(.975) / np.sqrt(len(scores) - rank - 2)
    return coefficient, significance, *np.tanh([z - width, z + width]), rank


def zero_order(scores, indexes):
    x, y = scores.T
    xb, yb = x[indexes], y[indexes]
    pearson = stats.pearsonr(x, y)
    rank = stats.spearmanr(x, y)
    kendall = stats.kendalltau(x, y, variant="b")
    boot_p = stats.pearsonr(xb, yb, axis=1).statistic
    boot_s = stats.pearsonr(stats.rankdata(xb, axis=1), stats.rankdata(yb, axis=1),
                            axis=1).statistic
    boot_k = np.array([stats.kendalltau(a, b, variant="b").statistic
                       for a, b in zip(xb, yb)])
    for method, fit, draws in zip(METHODS, (pearson, rank, kendall), (boot_p, boot_s, boot_k)):
        draws = draws[np.isfinite(draws)]
        yield method, fit.statistic, fit.pvalue, *np.quantile(draws, (.025, .975)), len(draws)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("analytical", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    d = load_inputs(args.analytical, args.output)
    rows = []
    for i, (a, b) in enumerate(combinations(MEASURES, 2)):
        data = pair_data(d, a, b)
        rng = np.random.default_rng(72000 + i)
        draws = rng.integers(len(data), size=(BOOTSTRAPS, len(data)))
        for method, coefficient, p, low, high, success in zero_order(
                data[[a, b]].to_numpy(), draws):
            rows.append((a, b, method, len(data), coefficient, low, high, p, success,
                         BOOTSTRAPS, np.nan))
        coefficient, p, low, high, rank = partial(data)
        rows.append((a, b, "partial_pearson", len(data), coefficient, low, high, p, np.nan,
                     np.nan, rank))
    table = pd.DataFrame(rows, columns=["x", "y", "method", "n", "r", "low", "high", "p",
                                        "resample_success", "resample_target", "covariate_rank"])
    table["p_holm"] = table.groupby("method").p.transform(
        lambda p: multipletests(p, method="holm")[1])
    table.to_csv(args.output / "correlations.csv", index=False)
    for method, pairs in table.groupby("method"):
        matrix = pd.DataFrame(np.eye(len(MEASURES)), index=MEASURES, columns=MEASURES)
        for row in pairs.itertuples():
            matrix.loc[row.x, row.y] = matrix.loc[row.y, row.x] = row.r
        matrix.rename_axis("construct").to_csv(args.output / f"correlation_matrix_{method}.csv")
    table.loc[table.method.eq("kendall")].to_csv(args.output / "kendall_bootstrap_intervals.csv",
                                                 index=False)
    (args.output / "correlation_session.txt").write_text(
        f"Python {sys.version.split()[0]}\nNumPy {np.__version__}\n"
        f"pandas {pd.__version__}\nSciPy {scipy.__version__}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
