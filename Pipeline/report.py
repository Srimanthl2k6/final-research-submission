"""Build editable research documents and numbered tables from aggregate outputs."""
import argparse
import csv
import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
import pandas as pd
from PIL import Image


TITLE = "Online Dissent Expression, Civic Participation, and Psychological Well-Being"
AUTHORS = ("Srimanth Lashkar — SE23UCSE213", "Suhas Vadlapatla — SE23UCSE211",
           "Srirama Prabhav Rachakonda — SE23UCSE165")
PROGRAMME = "Bachelor of Technology (B.Tech.) in Computer Science and Engineering."
INSTITUTION = "Mahindra University, Hyderabad."
SUPERVISOR = ("Dr. Karthik Ramasamy, Assistant Professor, Centre for Sustainability, "
              "Mahindra University.")
CONSTRUCTS = [
    ("ODE", "Online Dissent Expression", "Q1–Q13", "1–5"),
    ("CE", "Collective Efficacy", "Q14–Q23", "1–5"),
    ("CCP", "Civic and Collective Participation", "Q24–Q35", "1–5"),
    ("DRES", "Dissent-Related Emotional Strain", "Q36–Q45", "1–5"),
    ("PWB", "Psychological Well-Being", "Q46–Q55", "1–5"),
    ("FS", "Flourishing Scale", "Q56–Q63", "1–7"),
]
INK = "142840"
TEAL = "13736F"
MUTED = "4B6077"


def color(value):
    return RGBColor.from_string(value)


def fmt(value, digits=3):
    if value is None or pd.isna(value):
        return "—"
    return f"{value:.{digits}f}".replace("-", "−")


def prob(value):
    if pd.isna(value):
        return "—"
    return "< .001" if value < .001 else f"{value:.3f}".lstrip("0")


def interval(row):
    return f"[{fmt(row.low)}, {fmt(row.high)}]"


def field(paragraph, instruction):
    element = OxmlElement("w:fldSimple")
    element.set(qn("w:instr"), instruction)
    paragraph._p.append(element)


def setup(title, compact=False):
    doc = Document()
    doc.core_properties.title = title
    doc.core_properties.author = "Srimanth Lashkar, Suhas Vadlapatla, Srirama Prabhav Rachakonda"
    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(.74)
    section.bottom_margin = Inches(.66)
    section.left_margin = section.right_margin = Inches(.81)
    for name, font, size, hexcode in (
            ("Normal", "Liberation Serif", 11 if not compact else 10.5, INK),
            ("Title", "Liberation Serif", 29 if not compact else 24, INK),
            ("Heading 1", "Liberation Sans", 20, INK),
            ("Heading 2", "Liberation Sans", 13, TEAL),
            ("Heading 3", "Liberation Sans", 11, TEAL),
            ("Caption", "Liberation Sans", 9, MUTED)):
        style = doc.styles[name]
        style.font.name, style.font.size, style.font.color.rgb = font, Pt(size), color(hexcode)
    doc.styles["Normal"].paragraph_format.space_after = Pt(6)
    doc.styles["Normal"].paragraph_format.line_spacing = 1.16
    doc.styles["Caption"].paragraph_format.space_before = Pt(3)
    doc.styles["Caption"].paragraph_format.space_after = Pt(8)
    hp = section.header.paragraphs[0]
    h = hp.add_run("MAHINDRA UNIVERSITY  /  COMPUTER SCIENCE AND ENGINEERING")
    h.font.name, h.font.size, h.font.color.rgb = "Liberation Sans", Pt(8), color(MUTED)
    page = section.footer.paragraphs[0]
    page.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    field(page, "PAGE")
    return doc


def heading(doc, label, start=False):
    p = doc.add_heading(label, 1)
    if start:
        p.paragraph_format.page_break_before = True
    return p


def bars(doc, title, columns, rows, widths=None):
    caption = doc.add_paragraph(title, "Caption")
    caption.paragraph_format.keep_with_next = True
    tbl = doc.add_table(rows=1, cols=len(columns))
    tbl.autofit = False
    if widths is None:
        widths = [6.65 / len(columns)] * len(columns)
    for col, width in zip(tbl.columns, widths):
        col.width = Inches(width)
    for index, row in enumerate([columns, *rows]):
        target = tbl.rows[0] if index == 0 else tbl.add_row()
        props = target._tr.get_or_add_trPr()
        props.append(OxmlElement("w:cantSplit"))
        if index == 0:
            props.append(OxmlElement("w:tblHeader"))
        for cell, item, width in zip(target.cells, row, widths):
            cell.width = Inches(width)
            shading = OxmlElement("w:shd")
            shading.set(qn("w:fill"), INK if index == 0 else ("EDF4F7" if index % 2 else "FFFFFF"))
            cell._tc.get_or_add_tcPr().append(shading)
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_before = Pt(2)
            paragraph.paragraph_format.space_after = Pt(2)
            paragraph.paragraph_format.line_spacing = 1.07
            if len(rows) <= 12 and index < len(rows):
                paragraph.paragraph_format.keep_with_next = True
            run = paragraph.add_run(str(item))
            run.font.name = "Liberation Sans"
            run.font.size = Pt(9)
            run.font.color.rgb = color("FFFFFF" if index == 0 else INK)
            run.bold = index == 0
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def picture(doc, release, filename, caption, maxheight=3.95):
    path = release / "Figures" / f"{filename}.png"
    with Image.open(path) as img:
        aspect = img.width / img.height
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Inches(min(6.55, maxheight * aspect)))
    doc.add_paragraph(caption, "Caption")


def blocks(doc, text):
    for line in text.strip().split("\n\n"):
        if line.startswith("## "):
            doc.add_heading(line[3:], 2)
        elif line.strip():
            doc.add_paragraph(line)


class Results:
    def __init__(self, release):
        self.release = release
        self.files = release / "Appendices" / "Supplementary-Results"
        self.quality = self.read("quality_summary").set_index("indicator").value
        self.ns = self.read("robustness_populations").set_index("scenario")
        self.model = pd.concat([self.read(name) for name in
                                ("regression", "moderation", "indirect_associations")],
                               ignore_index=True).set_index("hypothesis")
        self.decisions = self.read("decisions").set_index("hypothesis")
        self.rel = self.read("reliability")
        self.efa = self.read("efa_summary")
        self.cfa = self.read("cfa_fit")
        self.desc = self.read("construct_statistics")
        self.provenance = self.read("provenance").set_index("field").value
        self.age = self.read("age_statistics").set_index("sample").loc["primary"]
        review = release / "Appendices" / "Source-Provenance-Finding.md"
        self.provenance_issue = review.exists()
        self.hypotheses = dict(line.strip().split(": ", 1) for line in (
            release / "Appendices" / "Original-Hypotheses.txt"
        ).read_text(encoding="utf-8-sig").splitlines() if line.strip())
        self.hypotheses["E1"] = "Exploratory Section B indirect association with psychological well-being."
        self.hypotheses["E2"] = "Exploratory Section B indirect association with flourishing."

    def read(self, key):
        return pd.read_csv(self.files / f"{key}.csv", float_precision="round_trip")

    def definition(self, identifier):
        return self.decisions.loc[identifier, "classification"]

    def evidence(self, identifier):
        row = self.model.loc[identifier]
        return f"{fmt(row.estimate)} {interval(row)}, Holm p {prob(row.p_holm)}"

    def count(self, key):
        return int(self.quality[key])

    def combined(self):
        rows = []
        for identifier, statement in self.hypotheses.items():
            row = self.model.loc[identifier].to_dict() if identifier in self.model.index else {}
            decision = self.decisions.loc[identifier].to_dict()
            rows.append({"hypothesis": identifier, "statement": statement, **row, **decision})
        return pd.DataFrame(rows)

    def sample(self):
        return (
            f"The supplied workbook contained {self.count('responses')} records and 63 questionnaire "
            f"items. The fixed moderate screen retained {self.count('retained')} records "
            f"({self.quality.retention_pct:.2f}%). Both members of one exact duplicate pair were "
            "excluded. No record met the severe-pattern or response-validity exclusion rule. "
            f"Primary analyses involving strain used the {self.ns.loc['primary', 'dissenters']} "
            "retained records with at least one dissent item above Never."
        )

    def abstract(self, include_provenance=True):
        statement = (
            "We examined cross-sectional associations between online dissent, civic participation, "
            "dissent-related emotional strain, collective efficacy, and two measures of positive "
            "functioning in a survey workbook. "
            f"The fixed quality screen retained {self.count('retained')} of "
            f"{self.count('responses')} records. Adjusted ordinary least squares models used HC3 "
            f"uncertainty. Dissent was positively associated with civic participation (H8, "
            f"{self.evidence('H8')}) and strain (H3, {self.evidence('H3')}). The association "
            f"with flourishing persisted under the stricter quality screen (H2, "
            f"{self.evidence('H2')}). The corresponding psychological well-being association "
            "was sensitive to the stricter screen. Strain was inversely associated with both "
            "well-being measures, and both strain path products passed the planned evidence "
            "checks. Collective efficacy moderated neither association at the stated threshold. "
            "The analysis describes associations within the supplied workbook. Cross-sectional "
            "measurement leaves temporal order and causal effects unidentified."
        )
        if self.provenance_issue and include_provenance:
            return (
                "The project owner confirmed that the supplied workbook contains only genuine "
                "responses. An exact provenance match found 125 records with a conflicting "
                "simulation-only label. The estimates describe the workbook and respondent "
                "authenticity remains independently unverified. " + statement
            )
        return statement


def review_notice(doc, r):
    if r.provenance_issue:
        paragraph = doc.add_paragraph(
            "SOURCE PROVENANCE")
        run = paragraph.runs[0]
        run.bold = True
        run.font.color.rgb = color("A94530")
        doc.add_paragraph(
            "The owner confirmed the workbook contains only genuine responses. An exact "
            "provenance comparison found conflicting simulation-only labels for 125 records. "
            "The results describe the supplied workbook.")


def report_tables(r):
    out = r.release / "Tables"
    out.mkdir(exist_ok=True)
    constructs = pd.DataFrame(CONSTRUCTS, columns=["abbreviation", "construct", "items",
                                                  "score_range"])
    constructs.to_csv(out / "01-constructs.csv", index=False)
    aliases = {
        "02-demographics": "demographics", "03-descriptives": "construct_statistics",
        "04-reliability": "reliability", "05-efa": "efa_summary", "06-cfa": "cfa_fit",
        "07-pearson": "correlation_matrix_pearson", "08-regression": "regression",
        "09-moderation": "moderation", "10-indirect": "indirect_associations",
        "11-populations": "robustness_populations", "12-decisions": "decisions",
        "07-Pearson-Matrix-Verified": "correlation_matrix_pearson",
    }
    for target, source in aliases.items():
        (out / f"{target}.csv").write_bytes((r.files / f"{source}.csv").read_bytes())
    r.combined().to_csv(out / "Consolidated-Hypotheses-Full-Precision.csv", index=False)
    decision_names = r.combined()[["hypothesis", "statement", "classification"]]
    decision_names.to_csv(r.files / "consolidated_decisions.csv", index=False)


def content_methods(r):
    return f"""## Design, instrument and applicability

{r.sample()}

The workbook is the exclusive response input. The 63 items map in order to ODE (Q1–Q13), CE (Q14–Q23), CCP (Q24–Q35), DRES (Q36–Q45), PWB (Q46–Q55) and FS (Q56–Q63). Section B asks about agreement using frequency response labels, which limits the efficacy interpretation. Sections A and C combine frequencies of different behaviors, so their scores are behavioral indices.

The four original demographic fields are age, gender, discipline and study level. Age is used in years. Exact documented BBA variants and unambiguous discipline aliases are harmonized for adjustment. The two smaller gender categories are grouped. Sparse discipline levels with fewer than five records are pooled in each fitted population to limit leverage. No age exclusion is specified by the questionnaire. Eight source records list age 17 and were retained under the applicable screen. The project owner confirmed that 1 means Strongly disagree and 7 means Strongly agree in Section F, so the numerical values are used directly.

## Fixed response-quality screen

Rule A excludes every member of an identical complete 63-item response vector. Rule B excludes a run of at least 20 identical answers, or a run of at least 10 combined with any section whose first two or three answers form a nonconstant repeated template matching at least 80% of its answers. Runs traverse adjacent items across sections. Rule C excludes any missing or invalid questionnaire code. Valid codes are integers 1–5 for Q1–Q55 and 1–7 for Q56–Q63. The exclusion count is the union of the three rules.

Four retained profiles report no online dissent. One source record combines an all-Never dissent section with above-Never strain responses. The original answers were retained and the prespecified strain-applicability rule governed the primary analysis. The aggregate supplement gives source and analytical counts. No response-level data or row audit is included in this submission.

## Descriptive and measurement analysis

Constructs are complete item means. With complete Section F vectors, the standard eight-item sum is eight times the mean. Scores use the original response direction, and no value was imputed. Estimates include frequency tables, pointwise t intervals for means, floor and ceiling counts, skewness, excess kurtosis and item diagnostics.

Reliability includes raw and ordinal alpha, observed-score and ordinal omega from one-factor minimum-residual loadings, corrected item–rest relationships, a complete set of split-half partitions summarized by the median and range, and item-deletion estimates. Intervals use 5,000 case draws for observed metrics and 500 for ordinal metrics. Ordinal analyses use polychoric associations with a .5 continuity correction when required. A nonpositive matrix is smoothed before calculations that require a positive matrix. The supplement retains unsmoothed polychoric coefficients and flags any smoothing.

EFA compares common roots against independently permuted within-item values (200 draws, with a separate 400-draw CCP repeat), and reports KMO, Bartlett, full and common roots, and minimum average partial criteria. Minimum-residual extraction and oblimin rotation are used for multi-factor alternatives. The program aligns factors by signed loading congruence and computes percentile intervals with 150 case resamples. The strain exhaustion/tension alternative is fitted even when retention diagnostics favor one factor.

Ordinal WLSMV CFA fits the ten named structures in the specification table. Fit interpretation uses convergence, admissibility, scaled and robust CFI, TLI and RMSEA, SRMR, local residual correlations, factor correlations, composite reliability, AVE and ordinal HTMT. Zero printed p-values can reflect numerical rounding by the estimator. Boundary-model comparisons are supplementary. CFA and EFA use overlapping samples, so they cannot provide independent confirmation.

## Association models and evidence rules

Separate matrices and method-specific adjusted tests report Pearson r, Spearman rank correlation, Kendall tau-b and partial Pearson r. Correlations involving strain use dissenters. Zero-order intervals are percentile intervals from 5,000 paired case draws. Partial r is the Pearson correlation between demographic residuals and uses rank-adjusted Fisher intervals.

Adjusted OLS models include age, gender, study level and discipline. Coefficients use HC3 covariance and pointwise 95% t intervals. Moderation includes centered ODE, centered CE and their product. Simple slopes are evaluated at the 16th, 50th and 84th percentiles of CE. The predictions are evaluated at the median age and the modal categorical adjustment values. Residual and influence checks include collinearity, full design rank, Breusch–Pagan, Shapiro–Wilk, leverage and Cook’s distance. Spline comparisons use three natural spline degrees of freedom. Categorical subgroup interactions require at least 20 eligible records per level.

Each indirect association is the product of the ODE-to-intermediary slope and the intermediary-to-outcome slope conditional on ODE. Both equations adjust for demographics. Paired case bootstraps use 5,000 draws. The larger component p-value is the joint-path p-value; inference also requires a percentile interval excluding zero. These are cross-sectional statistical indirect associations.

Holm adjustment is applied within H1–H2, H3–H10, H11–H12, H13–H14 and the two exploratory efficacy paths. Correlation methods, splines and subgroups use their respective families. Primary evidence requires the expected sign when specified, a pointwise interval excluding zero, and Holm p below .05. Supported requires evidence and sign consistency across distinct prespecified quality specifications and the clustered check where applicable. Mixed evidence is inconclusive. H15 remains incomplete, and its exploratory extensions retain their exploratory status.

## Sensitivity and reproducibility

The assessed populations include complete-case, exact-duplicate restricted, near-duplicate restricted (two complete retained vectors differ at exactly one item), severe-pattern restricted, and a stricter screen excluding any near duplicate, run of 10 or periodic section. Four comparisons share the primary membership. The stricter population retains {r.ns.loc['additional_quality', 'n']} records. Singleton exact-pattern clusters on the primary sample generate the same HC3 covariance with the cluster-count correction. Comparable Flourishing sum results use a deterministic eightfold unit conversion. Same-membership and equivalent scoring comparisons provide no independent replication.

Supplementary OLS sensitivity includes age-only, unadjusted, Cook’s-distance-restricted and quality-restricted estimates, alternative strain applicability and subscales, Huber M estimates, nonlinear fits and subgroup interactions. These model checks are supplementary to the decision grid.

The supplied public repository exposes the research framework, aggregate outputs and model specifications. Its accessible Git history and available local work directories did not contain the original executable statistical scripts. The supplied pipeline reconstructs the documented analyses. The source does not specify the exact near-duplicate distance, sparse-category cutoff, split-half implementation or original random seeds. This build explicitly records those reconstruction choices, the new seeds and package versions. See Pipeline/README.md for execution commands.
"""


def content_findings(doc, r, figures=True):
    doc.add_heading("Sample and score distributions", 2)
    doc.add_paragraph(r.sample())
    doc.add_paragraph(f"Age averaged {r.age['mean']:.2f} years (SD {r.age.sd:.2f}, "
                      f"range {r.age['min']:.0f}–{r.age['max']:.0f}). Table 2 provides the "
                      "full demographic distributions and Table 3 reports score summaries.")
    bars(doc, "Table 2. Coverage and demographic summary",
         ["Characteristic", "Retained sample"],
         [["Valid age", int(r.age.n)], ["Age mean (SD)", f"{r.age['mean']:.2f} ({r.age.sd:.2f})"],
          ["Age range", f"{r.age['min']:.0f}–{r.age['max']:.0f}"],
          *[(x.category, f"{x.n} ({x.percentage:.1f}%)") for x in
            r.read("demographics").query("sample == 'primary' and field == 'Gender'").itertuples()]],
         [3.6, 3.05])
    bars(doc, "Table 3. Construct scores in the applicable populations",
         ["Score", "n", "Mean", "SD", "Median", "95% mean interval"],
         [[x.measure, x.n, fmt(x.mean, 2), fmt(x.sd, 2), fmt(x.median, 2),
           f"[{fmt(x.mean_ci_low, 2)}, {fmt(x.mean_ci_high, 2)}]"] for x in r.desc.itertuples()],
         [.92, .55, .82, .75, .86, 2.75])
    if figures:
        picture(doc, r.release, "03-distributions", "Figure 3. Construct means by score interval.")
    doc.add_heading("Internal consistency and ordinal factors", 2)
    alpha = r.rel.query("estimate_type == 'Raw alpha'").set_index("construct").estimate
    omega = r.rel.query("estimate_type == 'Ordinal omega total'").set_index("construct").estimate
    doc.add_paragraph(f"Raw alpha ranged from {fmt(alpha.min())} to {fmt(alpha.max())}. "
                      f"Ordinal omega ranged from {fmt(omega.min())} to {fmt(omega.max())}. "
                      "Consistency describes shared item variation. It does not resolve the "
                      "wording and response-anchor mismatch in Section B or establish validity.")
    bars(doc, "Table 4. Raw alpha and ordinal omega",
         ["Construct", "Raw alpha", "Ordinal omega"],
         [[measure, fmt(alpha[measure]), fmt(omega[measure])] for measure, *_ in CONSTRUCTS])
    if figures:
        picture(doc, r.release, "04-reliability", "Figure 4. Bootstrap intervals for reliability.")
    bars(doc, "Table 5. Parallel and MAP factor retention",
         ["Construct", "n", "KMO", "Parallel", "MAP", "Fitted alternatives"],
         [[x.construct, x.n, fmt(x.KMO), x.parallel_factors, x.MAP_factors,
           x.search_solutions] for x in r.efa.itertuples()],
         [1.04, .61, .85, .89, .74, 2.52])
    if figures:
        picture(doc, r.release, "05-scree", "Figure 5. Observed common roots and permutation thresholds.")
    doc.add_heading("Confirmatory measurement fit", 2)
    cfa = r.cfa.set_index("model")
    admissible = r.cfa.admissible.eq(True).sum()
    nfit = r.cfa.converged.eq(True).sum()
    wb = r.read("cfa_factor_correlations").query("model == 'WB2'").correlation.iloc[0]
    ref = cfa.loc["REF4"]
    wb_robust = cfa.loc["WB2", "cfi.robust"]
    doc.add_paragraph(f"{nfit} of {len(cfa)} CFA models converged and {admissible} passed "
                      f"admissibility checks. The two-factor well-being model estimated a latent "
                      f"correlation of {fmt(wb)} and robust CFI {fmt(wb_robust)}. The reference "
                      f"four-factor model had scaled CFI {fmt(ref['cfi.scaled'])} and robust "
                      f"CFI {fmt(ref['cfi.robust'])}. The divergence warrants caution about model "
                      "fit. The high well-being factor correlation indicates substantial overlap.")
    bars(doc, "Table 6. CFA fit in ordinal WLSMV models",
         ["Model", "n", "Scaled CFI", "Robust CFI", "Robust RMSEA", "SRMR"],
         [[i, x["n"], fmt(x["cfi.scaled"]), fmt(x["cfi.robust"]), fmt(x["rmsea.robust"]),
           fmt(x["srmr"])] for i, x in cfa.iterrows()],
         [1.08, .58, 1.04, 1.09, 1.48, 1.38])
    if figures:
        picture(doc, r.release, "06-factors", "Figure 6. Standardized well-being factor loadings.")
    doc.add_heading("Correlations and adjusted models", 2)
    correlations = r.read("correlations")
    corr = correlations.query("method == 'pearson' and x == 'ODE' and y == 'CCP'").iloc[0]
    doc.add_paragraph(f"Unadjusted Pearson r between dissent and civic participation was "
                      f"{fmt(corr.r)} {interval(corr)}. Rank-based and partial Pearson estimates "
                      "are reported in separate supplementary matrices. Absolute raw slopes "
                      "across PWB and FS depend on their different score scales.")
    pearson = pd.read_csv(r.files / "correlation_matrix_pearson.csv", index_col=0)
    bars(doc, "Table 7. Pearson correlations", ["Score", *pearson.columns],
         [[i, *[fmt(v, 2) for v in x]] for i, x in pearson.iterrows()])
    if figures:
        picture(doc, r.release, "07-heatmap", "Figure 7. Unadjusted Pearson correlation matrix.",
                maxheight=3.5)
    models = [f"H{i}" for i in range(1, 11)]
    bars(doc, "Table 8. Demographic-adjusted focal regression coefficients",
         ["Test", "n", "Coefficient", "95% HC3 interval", "Holm p"],
         [[i, int(x.n), fmt(x.estimate), interval(x), prob(x.p_holm)]
          for i, x in r.model.loc[models].iterrows()],
         [.7, .64, 1.04, 2.37, 1.9])
    if figures:
        picture(doc, r.release, "08-regression", "Figure 8. Adjusted focal slopes and HC3 intervals.")
    doc.add_heading("Moderation and indirect association", 2)
    doc.add_paragraph("Neither CE interaction passed the planned evidence threshold. "
                      "The conditional slopes describe model estimates at the three specified CE "
                      "levels and provide no separate evidence of slope differences.")
    bars(doc, "Table 9. Dissent × efficacy interactions",
         ["Test", "Outcome", "n", "Interaction", "95% HC3 interval", "Holm p"],
         [[i, x.outcome, int(x.n), fmt(x.estimate), interval(x), prob(x.p_holm)]
          for i, x in r.model.loc[["H11", "H12"]].iterrows()],
         [.69, .8, .61, 1.02, 2.27, 1.26])
    if figures:
        picture(doc, r.release, "09-moderation", "Figure 9. Model predictions with pointwise HC3 bands.")
    doc.add_paragraph("The strain products were negative, reflecting positive associations between "
                      "dissent and strain and inverse associations between strain and both "
                      "well-being outcomes. The two efficacy models are exploratory and describe "
                      "an association in the opposite direction to the strain products.")
    bars(doc, "Table 10. Adjusted indirect products with percentile intervals",
         ["Test", "Outcome", "n", "Product", "95% bootstrap interval", "Holm p"],
         [[i, x.outcome, int(x.n), fmt(x.estimate), interval(x), prob(x.p_holm)]
          for i, x in r.model.loc[["H13", "H14", "E1", "E2"]].iterrows()],
         [.69, .8, .61, 1.02, 2.27, 1.26])
    if figures:
        picture(doc, r.release, "10-indirect", "Figure 10. Fitted paths and cross-sectional products.")
    doc.add_heading("Sensitivity and decisions", 2)
    bars(doc, "Table 11. Sensitivity populations and equivalence",
         ["Population", "n", "Dissenters", "Same membership as"],
         [[i.replace("_", " ").capitalize(), x.n, x.dissenters, x.equivalent_to.replace("_", " ")]
          for i, x in r.ns.iterrows()], [2.6, .66, 1.1, 2.29])
    ordered = [f"H{i}" for i in range(1, 16)] + ["E1", "E2"]
    bars(doc, "Table 12. Final evidence classifications",
         ["Test", "Classification", "Test", "Classification"],
         [[a, r.definition(a), b, r.definition(b)]
          for a, b in zip(ordered[:9], ordered[9:] + [""]) if a and b]
         + [["H9", r.definition("H9"), "", ""]], [.75, 2.55, .75, 2.6])
    if figures:
        picture(doc, r.release, "11-robustness",
                "Figure 11. Main well-being slopes across distinct quality populations.")


def discussion(r):
    z = r.read("regression_diagnostics")
    n_bad = int((z.breusch_pagan_p < .05).sum())
    n_shape = int((z.shapiro_wilk_p < .05).sum())
    nl = r.read("nonlinearity_tests")
    s = r.read("subgroup_tests")
    return f"""## Interpretation

The clearest result links more frequent dissent with more civic and collective participation. The estimated ODE–CCP slope was {r.evidence('H8')}. The two scores describe overlapping repertoires of activity, so this estimate cannot distinguish mobilization after dissent from prior civic engagement or shared context. The pattern is consistent with accounts in which online expression and collective action coexist.

The strain pathway was consistent across the prespecified checks. Dissent and strain covaried positively among people who reported dissent. Higher strain accompanied lower PWB and flourishing. The estimated products were {r.evidence('H13')} for PWB and {r.evidence('H14')} for flourishing. The questionnaire measures experiences and current well-being within the same cross-sectional design, so exposure order, shared causes and reciprocal associations remain unresolved.

The primary dissent slope was negative for both well-being scores. The flourishing association was supported (H2, {r.evidence('H2')}). The PWB association met the primary threshold and became inconclusive after the stricter screen (H1, {r.evidence('H1')}). The participation–flourishing slope also became inconclusive (H10). These decisions distinguish observed primary estimates from evidence that persisted under quality restriction.

Section B was positively associated with PWB under the planned evidence rules (H6, {r.evidence('H6')}). The corresponding flourishing model was not supported, and the interaction tests provided insufficient evidence of differences in dissent slopes. Section B asks about agreement while offering frequency categories. The coefficient therefore pertains to the coded Section B score and does not directly identify perceived group capability on an established agreement scale. Both exploratory efficacy products met the primary nominal rule and lost that criterion in the stricter population. The incomplete H15 text names no outcome.

## Model diagnostics

The {len(z)} fitted focal regression and moderation designs had full recorded rank. Unadjusted diagnostic p-values were below .05 for {n_bad} Breusch–Pagan tests and {n_shape} Shapiro–Wilk tests. These diagnostics describe model residuals. HC3 adjusts uncertainty for leverage and unequal residual variance. The supplement gives the influence summaries, residual histograms and alternative estimates. Holm p was below .05 in {int((nl.p_holm < .05).sum())} of {len(nl)} spline tests and {int((s.p_holm < .05).sum())} of {len(s)} subgroup tests.

## Implications

The joint civic and strain associations motivate measuring both engagement and emotional demands in future studies. Designs measuring the circumstances and timing of dissent could distinguish ongoing participation, prior engagement, conflict exposure and later well-being. Independent measurement work could evaluate the well-being overlap and use response categories that align with how Section B questions are asked.
"""


def limitations(r):
    content = """## Provenance, design and generalizability

The project owner reported personally verifying the responses. Workbook checks independently verified structure, coding ranges, missingness and internal patterns. Recruitment, respondent authenticity, coverage, sampling frame, collection methods, consent and ethics approval were outside the evidence supplied for this analysis. The results describe records in the workbook. Cross-sectional associations cannot establish temporal order or causal effects.

## Measurement and precision

The behavioral indices summarize distinct activities. Section B’s instructions and response anchors measure an imperfect efficacy proxy. PWB is the project’s ten-item score. The two positive-functioning factors overlap substantially. EFA and CFA reuse records, some ordinal categories are sparse, and robust fit varies by model and index. Same-sample factor fits and case-resampling intervals supply internal evidence.

## Applicability and sensitivity

The primary DRES analyses are conditional on recorded dissent. The stricter filter changes the analyzed population and is a dependent comparison. Equal-membership scenarios and equivalent Flourishing scoring contribute no independent evidence. Multiple tests are controlled within the listed families. The study sets no minimum threshold for practical importance.
"""
    if r.provenance_issue:
        detail = ("The replacement file matches all 441 demographic-and-answer vectors in a "
                  "partitioned export, including 125 rows explicitly labeled simulation-only. "
                  "The remaining rows were labeled digital unverified or provisional scans. "
                  "This conflicts with interpreting the replacement worksheet title as confirmation "
                  "of genuine responses. All workbook analyses use the supplied replacement file. "
                  "No source-status metadata was used to score responses or fit any model.\n\n")
        content = content.replace("## Provenance, design and generalizability\n\n",
                                  "## Provenance, design and generalizability\n\n" + detail)
    return content


def standalone(r):
    doc = setup("Abstract", compact=True)
    doc.add_heading(TITLE, 0)
    heading(doc, "Abstract")
    review_notice(doc, r)
    doc.add_paragraph(r.abstract(include_provenance=False))
    doc.add_paragraph("Keywords: online dissent, civic participation, emotional strain, "
                      "psychological well-being, flourishing, collective efficacy")
    doc.save(r.release / "Abstract.docx")

    doc = setup("Executive summary")
    doc.add_heading("Executive summary", 0)
    doc.add_paragraph(TITLE)
    review_notice(doc, r)
    blocks(doc, "## Study scope\n\n" + r.sample())
    doc.add_heading("Main findings", 2)
    doc.add_paragraph("Dissent covaried positively with civic participation and strain. "
                      f"The adjusted association with flourishing persisted under the stricter "
                      f"quality screen (H2, {r.evidence('H2')}). The analogous psychological "
                      "well-being association was sensitive to the restriction. Higher strain "
                      "accompanied lower scores on both well-being outcomes, and both "
                      "cross-sectional strain products passed the planned evidence checks.")
    blocks(doc, "## Interpretation\n\nThe strongest pattern paired dissent with civic participation "
           "and emotional strain. The strain products and Section B results represent statistical "
           "associations within one workbook. Sampling and recruitment could not be independently "
           "established.")
    doc.save(r.release / "Executive-Summary.docx")

    doc = setup("One-page research summary", compact=True)
    doc.add_heading(TITLE, 0)
    doc.add_paragraph("One-page research summary")
    review_notice(doc, r)
    doc.add_paragraph(r.sample())
    preferred = [("H8", "Dissent and civic participation"), ("H3", "Dissent and strain"),
                 ("H2", "Dissent and flourishing"), ("H13", "Strain product for PWB"),
                 ("H14", "Strain product for flourishing")]
    bars(doc, "Selected adjusted estimates",
         ["Test", "Association", "Estimate [95% interval]", "Holm p"],
         [[i, label, f"{fmt(r.model.loc[i].estimate)} {interval(r.model.loc[i])}",
           prob(r.model.loc[i].p_holm)] for i, label in preferred], [.62, 2.62, 2.42, .99])
    doc.add_paragraph("The PWB slope was sensitive to stricter screening. Neither moderation "
                      "hypothesis was supported. The cross-sectional design leaves temporal order "
                      "and causal effects untested.")
    for author in AUTHORS:
        doc.add_paragraph(author)
    doc.add_paragraph(INSTITUTION)
    doc.save(r.release / "One-Page-Research-Summary.docx")

    doc = setup("Results and discussion")
    doc.add_heading("Results and discussion", 0)
    doc.add_paragraph(TITLE)
    review_notice(doc, r)
    content_findings(doc, r, figures=False)
    blocks(doc, discussion(r))
    blocks(doc, limitations(r))
    doc.save(r.release / "Results-and-Discussion.docx")

    for name, path in (("Statistical Methods Guide", r.release / "Statistical-Methods-Guide.docx"),
                       ("Research Methodology", r.release / "Appendices" / "Methodology.docx")):
        doc = setup(name, compact=True)
        doc.styles["Normal"].paragraph_format.line_spacing = 1.11
        doc.styles["Normal"].paragraph_format.space_after = Pt(5)
        doc.add_heading(name, 0)
        doc.add_paragraph(TITLE)
        review_notice(doc, r)
        blocks(doc, content_methods(r))
        doc.save(path)


def main_report(r, page_map):
    doc = setup(TITLE)
    p = doc.add_paragraph("ACADEMIC RESEARCH REPORT")
    p.paragraph_format.space_before = Pt(94)
    p.runs[0].font.color.rgb = color(TEAL)
    p.runs[0].font.bold = True
    doc.add_heading(TITLE, 0)
    doc.add_paragraph("Cross-sectional survey analysis")
    review_notice(doc, r)
    doc.add_heading("Research team", 2)
    for name in AUTHORS:
        doc.add_paragraph(name)
    doc.add_paragraph(PROGRAMME)
    doc.add_paragraph(INSTITUTION)
    doc.add_heading("Research supervisor", 2)
    doc.add_paragraph(SUPERVISOR)
    heading(doc, "Abstract", True)
    doc.add_paragraph(r.abstract())
    doc.add_paragraph("Keywords: online dissent, civic participation, emotional strain, "
                      "psychological well-being, flourishing, collective efficacy")
    heading(doc, "Contents", True)
    names = ["Abstract", "1. Introduction", "2. Literature Review", "3. Research Methodology",
             "4. Results", "5. Discussion", "6. Limitations", "7. Conclusion", "References",
             "Appendix A. Questionnaire and scoring", "Appendix B. Original hypotheses"]
    for name in names:
        p = doc.add_paragraph()
        p.paragraph_format.tab_stops.add_tab_stop(Inches(6.45), WD_TAB_ALIGNMENT.RIGHT)
        p.add_run(f"{name}\t{page_map.get(name, '')}")
    doc.add_heading("Figures and tables", 2)
    doc.add_paragraph("Figures 1–11 show the framework, workflow, score distributions, "
                      "measurement results and fitted associations. Tables 1–12 summarize "
                      "constructs, demographics, statistics and evidence classifications. "
                      "Full-precision companion tables are supplied with the submission.")
    framework = r.release / "Appendices" / "Framework"
    heading(doc, "1. Introduction", True)
    blocks(doc, (framework / "Introduction.md").read_text(encoding="utf-8"))
    picture(doc, r.release, "01-conceptual", "Figure 1. Hypothesized relationships and model roles.")
    heading(doc, "2. Literature Review", True)
    blocks(doc, (framework / "Literature-Review.md").read_text(encoding="utf-8"))
    heading(doc, "3. Research Methodology", True)
    picture(doc, r.release, "02-workflow", "Figure 2. Fixed screening and analytical scope.",
            maxheight=2.0)
    bars(doc, "Table 1. Constructs and item groups",
         ["Score", "Construct", "Items", "Mean scale"], CONSTRUCTS, [.8, 3.5, 1.25, 1.1])
    blocks(doc, content_methods(r))
    heading(doc, "4. Results", True)
    content_findings(doc, r)
    heading(doc, "5. Discussion", True)
    blocks(doc, discussion(r))
    heading(doc, "6. Limitations", True)
    blocks(doc, limitations(r))
    heading(doc, "7. Conclusion", True)
    doc.add_paragraph("The workbook shows a positive association of online dissent with civic "
                      "participation and emotional strain. Strain accompanied lower psychological "
                      "well-being and flourishing. Dissent’s demographic-adjusted association with "
                      "flourishing persisted in the stricter quality population, while evidence for "
                      "the PWB model was sensitive to the screen. The results support further study "
                      "of both civic engagement and emotional demands with independently validated "
                      "measures and a design that tracks events over time.")
    heading(doc, "References", True)
    for reference in (framework / "Reference-List.md").read_text(encoding="utf-8").strip().split("\n\n"):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.05
        p.paragraph_format.space_after = Pt(5)
        p.add_run(reference).font.size = Pt(10)
    heading(doc, "Appendix A. Questionnaire and scoring", True)
    doc.add_paragraph("Wording is reproduced from the original questionnaire. The full form, "
                      "demographic questions and response anchors are provided with the submission.")
    with (r.release / "Appendices" / "Questionnaire-Codebook.csv").open(encoding="utf-8",
                                                                       newline="") as file:
        entries = list(csv.DictReader(file))
    for code, title, items, scores in CONSTRUCTS:
        doc.add_heading(f"{code}  |  {title}", 2)
        part = [row for row in entries if row["Section"] == chr(65 + list(
            item[0] for item in CONSTRUCTS).index(code))]
        doc.add_paragraph(f"{items}, score range {scores}. Printed response choices are "
                          + part[0]["Printed anchors"].replace(" | ", ", ") + ".")
        for row in part:
            doc.add_paragraph(f"{row['Item']}   {row['Verbatim wording']}")
    heading(doc, "Appendix B. Original hypotheses", True)
    for identifier, statement in r.hypotheses.items():
        if identifier.startswith("H"):
            doc.add_paragraph(f"{identifier}   {statement}")
    doc.add_heading("Exploratory extensions", 2)
    for identifier in ("E1", "E2"):
        doc.add_paragraph(f"{identifier}   {r.hypotheses[identifier]}")
    doc.add_paragraph("See the supplementary results, statistical workbook and data quality workbook "
                      "for full-precision estimates, diagnostics and aggregate validation.")
    doc.save(r.release / "Research-Report.docx")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("--page-map", type=Path)
    args = parser.parse_args()
    result = Results(args.release)
    page_map = json.loads(args.page_map.read_text(encoding="utf-8")) if args.page_map else {}
    report_tables(result)
    standalone(result)
    main_report(result, page_map)
    (args.release / "Appendices" / "Methodology.md").write_text(
        "# Research methodology\n\n" + content_methods(result), encoding="utf-8")


if __name__ == "__main__":
    main()
