# Final Research Submission

**Online Dissent Expression, Civic Participation, and Psychological Well-Being**

## Research Overview

This study presents a cross-sectional analysis of 292 records retained from 328 original survey records. The workbook comprises 63 questionnaire items and four demographic variables. The research examines relationships between online dissent expression, collective efficacy, civic and collective participation, dissent-related emotional strain, psychological well-being, and flourishing.

The study employs descriptive statistics, reliability analysis, exploratory and confirmatory factor analysis, correlation analysis, demographic-adjusted regression, moderation analysis, indirect association analysis, and robustness assessments.

Dataset documentation and the scope of interpretation are provided in the [Data Provenance Statement](Data-Provenance-Statement.md).

## Research Team

| Name | Enrollment Number |
|---|---|
| Srimanth Lashkar | SE23UCSE213 |
| Suhas Vadlapatla | SE23UCSE211 |
| Srirama Prabhav Rachakonda | SE23UCSE165 |

**Programme:** Bachelor of Technology (B.Tech.) in Computer Science and Engineering

**Institution:** Mahindra University, Hyderabad

**Research Supervisor:** Dr. Karthik Ramasamy, Assistant Professor, Centre for Sustainability, Mahindra University.

## Research Documents

| Document | Description |
|---|---|
| [Research Report — PDF](Research-Report.pdf) | Complete academic research report containing seven chapters, figures, tables, references and appendices |
| [Research Report — Word](Research-Report.docx) | Editable version of the complete research report |
| [Abstract](Abstract.docx) | Research abstract and keywords |
| [Executive Summary](Executive-Summary.pdf) | Overview of the study, methodology and principal findings |
| [Results and Discussion](Results-and-Discussion.docx) | Standalone editable results and discussion |
| [Statistical Methods Guide](Statistical-Methods-Guide.pdf) | Statistical methods, assumptions, inputs, outputs and interpretation |
| [One-Page Research Summary](One-Page-Research-Summary.pdf) | Concise overview of the study design, selected estimates and hypothesis decisions |
| [Data availability](#dataset) | Aggregate results and response-quality documentation |
| [References](References.bib) | Bibliographic records and DOI links |
| [Data Provenance Statement](Data-Provenance-Statement.md) | Dataset documentation, processing and scope of interpretation |

## Dataset

The original response workbook contains the 328 records that form the historical baseline. The original and filtered workbooks and the row-level exclusion audit are held locally under controlled access. This public release contains aggregate outputs.

The dataset comprises:

| Dataset characteristic | Details |
|---|---|
| Original records | 328 |
| Moderately filtered primary records | 292 |
| Questionnaire items | 63 |
| Demographic variables | 4 |
| Constructs | 6 |
| Research design | Cross-sectional |
| File format | Microsoft Excel (.xlsx) |

Questionnaire wording, variable definitions, scoring conventions, applicability rules and data processing procedures are documented in the accompanying appendices and methodology.

## Repository Organization

### Figures

The [Figures](Figures/) directory contains 11 numbered research figures in PDF and PNG formats, covering the conceptual framework, analytical workflow, construct distributions, reliability estimates, factor analysis, correlations, regression results, moderation, indirect associations and robustness assessments.

### Tables

The [Tables](Tables/) directory contains 12 numbered research tables, full-precision hypothesis results and the verified unadjusted Pearson correlation matrix.

### Appendices

The [Appendices](Appendices/) directory contains supporting research materials, including:

- [Aggregate filtration and dataset documentation](Appendices/Moderate-Reanalysis.md).
- Original questionnaire.
- Original hypothesis statements.
- Questionnaire codebook and scoring documentation.
- [Statistical Results Workbook](Appendices/Statistical-results.xlsx).
- [Data Quality Audit Workbook](Appendices/Data-quality-audit.xlsx).
- [Supplementary Statistical Results](Appendices/Supplementary-Results/).
- [Methodology Documentation](Appendices/Methodology.md).
- [Source Correction Notes](Appendices/Source-Correction-Notes.md).
- [Submission Verification Record](Appendices/Submission-Verification.md).

See the [Appendix Index](Appendices/README.md) for further details.

## Statistical Analysis and Reporting

The research examines six principal constructs:

| Abbreviation | Construct |
|---|---|
| ODE | Online Dissent Expression |
| CE | Collective Efficacy |
| CCP | Civic and Collective Participation |
| DRES | Dissent-Related Emotional Strain |
| PWB | Psychological Well-Being |
| FS | Flourishing Scale |

Statistical estimates are reported with corresponding confidence intervals, significance levels and applicable multiple-testing corrections.

The supplementary statistical outputs distinguish between Pearson, Spearman, Kendall and partial Pearson correlations. The correlation matrices have been corrected to reflect their respective method-specific coefficients.

The [verified Pearson correlation matrix](Tables/07-Pearson-Matrix-Verified.csv) and corresponding [correlation heatmap](Figures/07-heatmap.pdf) present unadjusted Pearson correlations.

Display tables round numerical values for readability, while supplementary statistical outputs retain source precision.

## Hypothesis Decisions

| Decision | Hypotheses |
|---|---|
| Supported | H3, H4, H5, H8, H13, H14 |
| Not Supported | H1, H2, H6, H7, H9, H10, H11, H12 |
| Incomplete Original Statement | H15 |

Two additional Section B indirect association models are reported separately as exploratory analyses.

Primary and robustness results are distinguished throughout the research documentation.

## Data Quality and Reproducibility

The analytical workflow incorporates response completeness checks, duplicate-pattern assessment, scoring consistency checks, questionnaire applicability rules and sensitivity analyses.

The repository provides aggregate statistical results, blank questionnaire documentation, methodology, quality assessments and supplementary analytical outputs.

Original source materials, statistical scripts, analytical outputs and historical verification records are retained in the project workspace.

Access to identifiable or confidential source materials remains controlled. Dataset provenance and associated limitations are documented separately in the [Data Provenance Statement](Data-Provenance-Statement.md).

The [Submission Verification Record](Appendices/Submission-Verification.md) documents the completed verification procedures and subsequent corrections.

## Scope and Limitations

The findings describe statistical associations within the analyzed dataset. Cross-sectional relationships should not be interpreted as evidence of causation.

Measurement limitations, sampling considerations, data provenance and robustness findings are discussed in the research report and supporting methodology documentation.

## Academic Submission

Prepared by the research team as part of the Bachelor of Technology programme in Computer Science and Engineering at Mahindra University, Hyderabad, under the guidance of Dr. Karthik Ramasamy.

## Moderate response-quality reanalysis

The original workbook remains unchanged in controlled storage. The post-collection filter excluded 36 unique records and retained 292. See the [reanalysis record and aggregate exclusion counts](Appendices/Moderate-Reanalysis.md), [original-versus-filtered results](Appendices/Original-vs-Filtered-Results.csv), and [original-versus-filtered hypotheses](Appendices/Original-vs-Filtered-Hypotheses.csv). The original workbook was removed from the current public branch. Earlier Git revisions may still contain it.
