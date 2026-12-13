"""Write submission indexes and dataset documentation from the current analysis."""
import argparse
from pathlib import Path
import shutil

from report import AUTHORS, INSTITUTION, PROGRAMME, SUPERVISOR, TITLE, Results, fmt


def write(path, content):
    path.write_text(content.strip() + "\n", encoding="utf-8")


def make_notes(release, pipeline):
    r = Results(release)
    authors = "\n".join(f"- {name}" for name in AUTHORS)
    classifications = []
    for decision in ("Supported", "Inconclusive", "Not supported", "Incomplete", "Exploratory"):
        ids = r.decisions.index[r.decisions.classification.eq(decision)].tolist()
        classifications.append(f"| {decision} | {', '.join(ids)} |")
    decisions = "\n".join(classifications)
    review = ("> **Source provenance.** The owner confirmed the workbook contains only genuine "
              "responses. An exact source match found conflicting simulation-only labels for "
              "125 records. The results describe the workbook. See the "
              "[source provenance finding](Appendices/Source-Provenance-Finding.md).\n\n"
              if r.provenance_issue else "")
    write(release / "README.md", f"""# {TITLE}

{review}This cross-sectional analysis retained **{r.count('retained')} of {r.count('responses')} records** under the fixed moderate response-quality screen. Strain analyses used {r.ns.loc['primary', 'dissenters']} records with reported online dissent.

Online dissent was positively associated with civic participation and emotional strain. The adjusted association with flourishing persisted under a stricter screen. The psychological well-being association was sensitive to that restriction. The results describe the supplied workbook.

## Research team

{authors}

{PROGRAMME}  
{INSTITUTION}  
{SUPERVISOR}

## Submission

| Document | PDF | Editable Word |
| --- | --- | --- |
| Research report | [PDF](Research-Report.pdf) | [Word](Research-Report.docx) |
| Abstract | [PDF](Abstract.pdf) | [Word](Abstract.docx) |
| Executive summary | [PDF](Executive-Summary.pdf) | [Word](Executive-Summary.docx) |
| Results and discussion | [PDF](Results-and-Discussion.pdf) | [Word](Results-and-Discussion.docx) |
| One-page summary | [PDF](One-Page-Research-Summary.pdf) | [Word](One-Page-Research-Summary.docx) |
| Statistical methods guide | [PDF](Statistical-Methods-Guide.pdf) | [Word](Statistical-Methods-Guide.docx) |

- [Appendix index](Appendices/README.md)
- [Numbered statistical tables](Tables/README.md)
- [Figures](Figures/)
- [Dataset provenance and availability](Data-Provenance-Statement.md)
- [Reproducible pipeline](Pipeline/README.md)
- [Public release file manifest](Public-Release-Manifest.csv)

## Hypothesis decisions

| Classification | Hypotheses and exploratory models |
| --- | --- |
{decisions}

H15 is an incomplete statement in the original framework. E1 and E2 are the separate exploratory efficacy models. See the [full-precision decision table](Tables/Consolidated-Hypotheses-Full-Precision.csv).
""")
    write(release / "Data-Provenance-Statement.md", f"""# Data provenance and availability

{review}The exclusive response-level statistical input was `{r.provenance.filename}`, one worksheet titled `{r.provenance.worksheet}`. The SHA-256 digest is `{r.provenance.sha256}`. The original workbook was opened for reading and its checksum was rechecked after preparation.

The project owner reported personally verifying the responses and confirmed the Section F key. Self-reported owner verification is distinct from the independent checks performed here on the workbook’s structure, codes, completeness and internal consistency. No external recruitment records, collection dates, sampling frame, consent records or ethics approval documentation were supplied for this analysis. Neither eligibility for a defined sampling frame nor respondent identity was independently established.

{r.sample()}

Numeric responses were carried into a separate derived analysis file without changing the source. The age range was {r.age['min']:.0f}–{r.age['max']:.0f}. Eight source records list age 17. The original questionnaire specifies no age cutoff. One record reports no online dissent but above-Never strain. The fixed strain eligibility rule was applied without altering its response codes. Section B’s agreement prompt uses frequency categories.

The public repository supplies aggregate tables, figures, methods and research documents. The individual response workbook, derived data and row-linked exclusion audit are held outside the public files. The [data quality workbook](Appendices/Data-quality-audit.xlsx), [aggregate rule combinations](Appendices/Supplementary-Results/quality_flag_combinations.csv) and [questionnaire applicability table](Appendices/Supplementary-Results/dissent_applicability.csv) document the current release.
""")
    write(release / "Appendices" / "README.md", """# Appendices

- [Original questionnaire](Original-Questionnaire.pdf)
- [Questionnaire item and scoring codebook](Questionnaire-Codebook.csv)
- [Original H1–H15 statements](Original-Hypotheses.txt)
- [Research framework and reference text](Framework/)
- [Methodology](Methodology.md) · [PDF](Methodology.pdf) · [Word](Methodology.docx)
- [Statistical results workbook](Statistical-results.xlsx)
- [Aggregate data quality workbook](Data-quality-audit.xlsx)
- [Supplementary CSVs and session details](Supplementary-Results/)
- [Submission verification](Submission-Verification.md)

## Supplementary results

The supplementary folder contains full-precision estimates and corresponding denominator counts. Its four correlation matrices are [Pearson](Supplementary-Results/correlation_matrix_pearson.csv), [Spearman](Supplementary-Results/correlation_matrix_spearman.csv), [Kendall](Supplementary-Results/correlation_matrix_kendall.csv) and [partial Pearson](Supplementary-Results/correlation_matrix_partial_pearson.csv). [Confidence intervals and method-specific tests](Supplementary-Results/correlations.csv) are supplied separately.

The quality outputs describe aggregate response patterns and inclusion criteria. The private row-linked audit is excluded from the public package.
""" + ("\n[Source provenance discrepancy](Source-Provenance-Finding.md) records the owner's "
       "confirmation and the aggregate exact-match evidence.\n" if r.provenance_issue else ""))
    tables = [
        ("01-constructs.csv", "Item groups and score ranges"),
        ("02-demographics.csv", "Demographics before and after screening"),
        ("03-descriptives.csv", "Construct descriptives"),
        ("04-reliability.csv", "Reliability and uncertainty"),
        ("05-efa.csv", "Exploratory factor diagnostics"),
        ("06-cfa.csv", "WLSMV model fit"),
        ("07-pearson.csv", "Unadjusted Pearson correlations"),
        ("08-regression.csv", "HC3 focal regression slopes"),
        ("09-moderation.csv", "ODE × CE interactions"),
        ("10-indirect.csv", "Indirect products and bootstrap uncertainty"),
        ("11-populations.csv", "Quality and robustness populations"),
        ("12-decisions.csv", "Final decisions"),
        ("Consolidated-Hypotheses-Full-Precision.csv", "Original wording, numerical evidence and decisions"),
    ]
    links = "\n".join(f"- [{label}]({name})" for name, label in tables)
    write(release / "Tables" / "README.md", f"""# Research tables

{links}

Table 7 gives Pearson correlations. The other methods and all coefficient confidence intervals appear in the [supplementary results](../Appendices/Supplementary-Results/).
""")
    write(release / "Appendices" / "Supplementary-Results" / "README.md", """# Supplementary statistical results

| Topic | Main files |
| --- | --- |
| Source, screening and applicability | [Provenance](provenance.csv), [counts](quality_summary.csv), [rule overlap](quality_flag_overlap.csv), [demographic checks](demographic_validation.csv), [applicability](dissent_applicability.csv) |
| Descriptive statistics | [Construct scores](construct_statistics.csv), [items](item_statistics.csv), [frequencies](item_frequencies.csv) |
| Reliability | [Scale estimates](reliability.csv), [item diagnostics](reliability_items.csv), [inter-item coefficients](inter_item_correlations.csv) |
| Ordinal EFA | [Retention](efa_summary.csv), [roots and MAP](efa_roots_and_map.csv), [loadings](efa_loadings.csv), [loading bootstrap](efa_loading_bootstrap.csv), [split feasibility](split_sample_feasibility.csv) |
| Ordinal CFA | [Model specifications](cfa_specifications.csv), [fit](cfa_fit.csv), [loadings](cfa_loadings.csv), [residual correlations](cfa_residual_correlations.csv), [AVE and reliability](cfa_ave_reliability.csv), [HTMT](ordinal_htmt.csv) |
| Correlations | [Long format](correlations.csv), [Pearson](correlation_matrix_pearson.csv), [Spearman](correlation_matrix_spearman.csv), [Kendall](correlation_matrix_kendall.csv), [partial Pearson](correlation_matrix_partial_pearson.csv) |
| Adjusted associations | [Focal slopes](regression.csv), [HC3 coefficients](model_coefficients.csv), [diagnostics](regression_diagnostics.csv), [VIF](vif.csv) |
| Moderation | [Interactions](moderation.csv), [simple slopes](moderation_simple_slopes.csv), [predictions](moderation_predictions.csv) |
| Indirect associations | [Bootstrap products](indirect_associations.csv), [component paths](indirect_paths.csv), [diagnostics](indirect_path_diagnostics.csv) |
| Sensitivity | [Quality populations](robustness_populations.csv), [hypothesis grid](hypothesis_robustness.csv), [clustered HC3](clustered_sensitivity.csv), [OLS and Huber alternatives](regression_sensitivity.csv), [spline tests](nonlinearity_tests.csv), [subgroups](subgroup_tests.csv) |
| Evidence | [Decisions](decisions.csv), [statements and decisions](consolidated_decisions.csv) |

Blank entries indicate a statistic without an applicable estimate. Session files record the software used. The correlation estimates use separate multiplicity families for each method. E1 and E2 are exploratory.
""")
    dest = release / "Pipeline"
    if pipeline.resolve() != dest.resolve():
        dest.mkdir(exist_ok=True)
        for item in pipeline.iterdir():
            if item.is_file() and item.name not in {"recover_framework.py", "stage_framework.py"}:
                shutil.copyfile(item, dest / item.name)
    write(release / ".gitignore", """__pycache__/
.Rhistory
.RData
node_modules/
.venv/
*.tmp
""")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    args = parser.parse_args()
    make_notes(args.release, Path(__file__).parent)


if __name__ == "__main__":
    main()
