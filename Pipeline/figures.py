"""Render manuscript figures from aggregate analysis files."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator, FormatStrFormatter
import numpy as np
import pandas as pd


INK = "#142840"
TEAL = "#117C78"
COPPER = "#A94530"
MUTED = "#526780"
GRID = "#DCE5ED"
PALETTE = LinearSegmentedColormap.from_list("research", [COPPER, "#FAFCFD", TEAL])
MEASURES = ["ODE", "CE", "CCP", "DRES", "PWB", "FS"]
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.titlesize": 11,
    "axes.labelcolor": INK, "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False,
    "grid.color": GRID, "axes.axisbelow": True, "pdf.fonttype": 42,
})


def make_plots(release):
    data = release / "Appendices" / "Supplementary-Results"
    plots = release / "Figures"
    plots.mkdir(exist_ok=True)

    def read(name, **kwargs):
        return pd.read_csv(data / f"{name}.csv", **kwargs)

    def save(fig, name):
        for extension in ("png", "pdf"):
            fig.savefig(plots / f"{name}.{extension}", dpi=220, facecolor="white",
                        bbox_inches="tight", pad_inches=.16)
        plt.close(fig)

    def sheet(title, rows=1, cols=1, size=(9, 4)):
        fig, axes = plt.subplots(rows, cols, figsize=size, layout="constrained", squeeze=False)
        fig.suptitle(title, fontweight="bold", fontsize=14)
        return fig, axes

    def note(axis, x, y, label, color=TEAL):
        axis.text(x, y, label, ha="center", va="center", fontsize=10,
                  bbox={"facecolor": "#F2F8F9", "edgecolor": color,
                        "boxstyle": "round,pad=.54"})

    def arrow(axis, start, end, color=MUTED):
        axis.annotate("", xy=end, xytext=start, arrowprops={
            "arrowstyle": "-|>", "color": color, "lw": 1.25, "shrinkA": 0, "shrinkB": 0,
        })

    def intervals(axis, frame, x="estimate", left="low", right="high", labels=None, color=TEAL):
        position = np.arange(len(frame))
        axis.axvline(0, color=MUTED, ls="--", lw=1)
        axis.errorbar(frame[x], position, xerr=[frame[x] - frame[left], frame[right] - frame[x]],
                      fmt="o", color=color, capsize=3)
        axis.set_yticks(position, labels)
        axis.invert_yaxis()
        axis.grid(axis="x")

    fig, axes = sheet("Conceptual framework", size=(9, 3.6))
    ax = axes[0, 0]
    ax.axis("off")
    note(ax, .15, .49, "ODE\nOnline dissent")
    note(ax, .51, .80, "CCP\nCivic participation")
    note(ax, .51, .48, "DRES\nEmotional strain")
    note(ax, .51, .15, "CE\nCollective efficacy")
    note(ax, .86, .49, "PWB and FS\nPositive functioning")
    arrow(ax, (.24, .54), (.43, .74))
    arrow(ax, (.24, .49), (.43, .48))
    arrow(ax, (.60, .76), (.77, .56))
    arrow(ax, (.60, .48), (.77, .49))
    arrow(ax, (.60, .20), (.77, .42))
    ax.annotate("", xy=(.78, .59), xytext=(.18, .58), arrowprops={
        "arrowstyle": "-|>", "color": MUTED, "connectionstyle": "arc3,rad=-.46"})
    ax.annotate("CE × ODE tested for both outcomes", xy=(.69, .30), xytext=(.71, .07),
                ha="center", fontsize=8, arrowprops={"arrowstyle": "->", "color": MUTED})
    save(fig, "01-conceptual")

    q = read("quality_summary").set_index("indicator").value
    pops = read("robustness_populations").set_index("scenario")
    fig, axes = sheet("Analytical workflow", size=(9.2, 2.8))
    ax = axes[0, 0]
    ax.axis("off")
    note(ax, .12, .65, f"Source workbook\n{q.responses:.0f} responses")
    note(ax, .39, .65, f"Moderate screen\n{q.retained:.0f} retained")
    note(ax, .66, .65, f"Primary DRES scope\n{pops.loc['primary', 'dissenters']} dissenters")
    note(ax, .88, .65, "Aggregate\nstatistical release")
    for start, end in ((.21, .30), (.49, .55), (.76, .80)):
        arrow(ax, (start, .65), (end, .65))
    ax.text(.39, .29, f"{q.excluded:.0f} excluded under the fixed rules",
            ha="center", color=MUTED, fontsize=9)
    ax.text(.73, .20, "All retained records used for analyses without a strain eligibility rule",
            ha="center", color=MUTED, fontsize=8)
    save(fig, "02-workflow")

    hist = read("construct_histograms")
    fig, panels = sheet("Distribution of construct means", 2, 3, (9, 5.1))
    for measure, ax in zip(MEASURES, panels.flat):
        h = hist[hist.measure.eq(measure)]
        ax.bar(h.left, h.n, width=h.right - h.left, align="edge", color=TEAL,
               edgecolor="white")
        ax.set_title(f"{measure}   (n = {h.n.sum()})")
        ax.grid(axis="y")
        ax.set(xlabel="Score", ylabel="Responses")
    save(fig, "03-distributions")

    reliability = read("reliability")
    fig, axes = sheet("Internal consistency", 1, 2, (8.7, 3.7))
    for kind, ax in zip(["Raw alpha", "Ordinal omega total"], axes.flat):
        part = reliability[reliability.estimate_type.eq(kind)].set_index("construct").loc[MEASURES]
        pos = np.arange(len(part))
        ax.errorbar(part.estimate, pos, xerr=[part.estimate - part.lower, part.upper - part.estimate],
                    fmt="o", color=TEAL, capsize=3)
        ax.set(yticks=pos, yticklabels=MEASURES, title=kind, xlim=(.65, 1))
        ax.invert_yaxis()
        ax.grid(axis="x")
        ax.set_xlabel("Estimate and pointwise 95% interval")
    save(fig, "04-reliability")

    roots = read("efa_roots_and_map")
    fig, panels = sheet("Ordinal parallel analysis", 2, 3, (9.1, 5.3))
    for measure, ax in zip(MEASURES, panels.flat):
        part = roots[roots.construct.eq(measure)]
        ax.plot(part.root, part.common_eigenvalue, "o-", color=TEAL, label="Observed")
        ax.plot(part.root, part.permuted_common_95, "s--", color=COPPER, label="Permuted 95th")
        ax.set(title=measure, xlabel="Root", ylabel="Common eigenvalue")
        ax.axhline(0, c=GRID, lw=1)
        if measure == "ODE":
            ax.legend(frameon=False, fontsize=8)
    save(fig, "05-scree")

    loads = read("cfa_loadings")
    fig, panels = sheet("Correlated well-being factors in WB2", 1, 2, (8.9, 4.2))
    relations = read("cfa_factor_correlations")
    latent = relations.query("model == 'WB2'").correlation.iloc[0]
    for factor, ax in zip(("PWB", "FS"), panels.flat):
        part = loads[(loads.model == "WB2") & (loads.factor == factor)]
        ax.barh(part.item, part.standardized, color=TEAL)
        ax.set(xlim=(0, 1), xlabel="Standardized loading", title=f"{factor}  |  latent r = {latent:.3f}")
        ax.invert_yaxis()
        ax.grid(axis="x")
    save(fig, "06-factors")

    efa = read("efa_loadings")
    fig, panels = sheet("Exploratory factor loading profiles", 2, 3, (9, 5.4))
    for measure, ax in zip(MEASURES, panels.flat):
        part = efa[(efa.construct == measure) & (efa.factors == 1)]
        ax.barh(part.item, part.loading1, color=TEAL)
        ax.set(xlim=(0, 1), xlabel="MINRES loading", title=measure)
        ax.tick_params(axis="y", labelsize=7)
        ax.invert_yaxis()
    save(fig, "06-efa-loadings")

    methods = {"pearson": "Pearson", "spearman": "Spearman",
               "kendall": "Kendall τ-b", "partial_pearson": "Partial Pearson"}
    for method, label in methods.items():
        result = read(f"correlation_matrix_{method}", index_col=0)
        fig, axes = sheet(f"{label} correlations", size=(6.3, 5.2))
        ax = axes[0, 0]
        im = ax.imshow(result, vmin=-1, vmax=1, cmap=PALETTE)
        ax.set(xticks=np.arange(6), xticklabels=MEASURES, yticks=np.arange(6), yticklabels=MEASURES)
        for row in range(6):
            for col in range(6):
                v = result.iloc[row, col]
                ax.text(col, row, f"{v:.2f}", va="center", ha="center",
                        color="white" if abs(v) > .70 else INK)
        fig.colorbar(im, ax=ax, shrink=.73)
        save(fig, "07-heatmap" if method == "pearson" else f"07-heatmap-{method.replace('_', '-')}")

    regression = read("regression")
    fig, axes = sheet("Demographic-adjusted regression slopes", size=(8.8, 5))
    ax = axes[0, 0]
    intervals(ax, regression,
              labels=[f"{r.hypothesis}   {r.predictor} → {r.outcome}" for r in regression.itertuples()])
    ax.set_xlabel("Unstandardized coefficient and pointwise 95% HC3 interval")
    save(fig, "08-regression")

    predictions = read("moderation_predictions")
    fig, panels = sheet("Dissent slopes by collective efficacy", 1, 2, (9.3, 3.9))
    for outcome, ax in zip(("PWB", "FS"), panels.flat):
        part = predictions[predictions.outcome.eq(outcome)]
        for color, (label, block) in zip((COPPER, MUTED, TEAL), part.groupby("quantile")):
            ax.plot(block.ODE, block.prediction, lw=1.7, color=color,
                    label=f"{label} CE ({block.CE.iloc[0]:.2f})")
            ax.fill_between(block.ODE, block.lower, block.upper, color=color, alpha=.12)
        ax.set(title=outcome, xlabel="Online dissent expression", ylabel=f"Predicted {outcome}")
        ax.legend(frameon=False, fontsize=8)
        ax.grid()
    save(fig, "09-moderation")

    indirect = read("indirect_associations")
    paths = read("indirect_paths")
    fig, panels = sheet("Adjusted cross-sectional indirect associations", 2, 2, (9.4, 5.1))
    for row, ax in zip(indirect.itertuples(), panels.flat):
        ax.axis("off")
        mediator = "DRES" if row.hypothesis.startswith("H") else "CE"
        series = paths[paths.hypothesis.eq(row.hypothesis)].set_index("path")
        note(ax, .12, .37, "ODE")
        note(ax, .49, .75, mediator)
        note(ax, .88, .37, row.outcome)
        arrow(ax, (.21, .44), (.41, .69))
        arrow(ax, (.57, .69), (.80, .45))
        ax.text(.28, .68, f"a = {series.loc['a', 'estimate']:+.3f}", ha="center", fontsize=8)
        ax.text(.71, .68, f"b = {series.loc['b', 'estimate']:+.3f}", ha="center", fontsize=8)
        ax.text(.51, .14, f"{row.hypothesis}: a×b = {row.estimate:+.3f} "
                          f"[{row.low:+.3f}, {row.high:+.3f}]", ha="center")
    save(fig, "10-indirect")

    grid = read("hypothesis_robustness").query("scenario == equivalent_to and score == 'FS_mean'")
    fig, panels = sheet("Dissent–well-being slopes across distinct analysis populations",
                        1, 2, (9.2, 3.2))
    for identifier, ax in zip(("H1", "H2"), panels.flat):
        part = grid[grid.hypothesis.eq(identifier)]
        intervals(ax, part, labels=[{"primary": "Primary", "additional_quality": "Stricter"}
                                    .get(x, x) for x in part.scenario])
        ax.set_title(f"{identifier}  |  {part.outcome.iloc[0]}")
        ax.set_xlabel("Slope and pointwise 95% HC3 interval")
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
        ax.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
        ax.set_ylim(len(part) - .5, -.5)
    save(fig, "11-robustness")

    residual = read("residual_histograms")
    fig, panels = sheet("Standardized regression residuals", 2, 5, (11, 4.2))
    for i, ax in enumerate(panels.flat, 1):
        part = residual[residual.hypothesis.eq(f"H{i}")]
        ax.bar(part.left, part.n, width=part.right - part.left, color=TEAL, align="edge")
        ax.set_title(f"H{i}")
        ax.set_xlabel("Residual")
    save(fig, "S1-residuals")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    args = parser.parse_args()
    make_plots(args.release)


if __name__ == "__main__":
    main()
