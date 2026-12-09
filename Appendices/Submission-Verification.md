# Submission verification

Checked on 10 December 2026 (Asia/Kolkata).

- Compared 34,547 cells across 74 worksheets with their frozen CSV sources. The displayed tables in the report and standalone Results and Discussion were compared with the corresponding worksheet values and publication tables. Values are rounded only for display.
- Verified all original H1–H15 decisions and separated the two exploratory efficacy products. The corrected workbook contains 328 original and 328 derived rows, with exactly two derived item blanks, both Q61. Checked the 63 verbatim questionnaire items against the source codebook.
- Checked that the archived Pearson matrix matches the demographic-adjusted partial Pearson values. Used method-tagged unadjusted Pearson values for the academic table, quantitative heatmap, presentation matrix and replacement display CSV. No statistical models or tests were rerun.
- Cross-checked 17 DOI entries, authors and issue years against publisher, journal archive or Crossref metadata. Verified matching author–date references in the report and DOI identifiers in the bibliography.
- Rendered the Word report, standalone results and discussion, editable abstract and PowerPoint. Visually inspected the 30-page report, both rendered Word supporting documents, all four standalone summary and guide PDFs, all 11 figures and all 18 presentation slides. Checked page bounds, the contents and figure/table page references, and notes on all 18 slides. The viva guide contains 59 questions. The research summary is one page.
- Compared SHA-256 hashes against the start-of-task baseline for 13 original input files and 219 files in the source-verified analysis. All hashes matched. Previous analysis directories were read for context only.
- The six administrative placeholders are intentional. No institution-specific format or administrative records were available in the materials reviewed for writing the submission.

## Historical machine-check results

```text
root-before.sha256 13 unchanged
release-before.sha256 219 unchanged
Statistical-Methods-Guide.pdf 2 page(s), text inside page bounds
One-Page-Research-Summary.pdf 1 page(s), text inside page bounds
Executive-Summary.pdf 1 page(s), text inside page bounds
Viva-Preparation.pdf 4 page(s), text inside page bounds
Research-Report.pdf 30 page(s), text inside page bounds
Research-Presentation.pdf 18 page(s), text inside page bounds
Results-and-Discussion.pdf 13 page(s), text inside page bounds
Abstract.pdf 1 page(s), text inside page bounds
PASS 34547 workbook-to-CSV cells, 74 worksheets, 12 report/editable/display tables, 11 figures, 63 original items, 15 decisions plus 2 exploratory rows, 18 slides with notes, 59 Q&As, 17 DOI records.
```

## Provenance wording revision

The detailed record is centralized in [Data-Provenance-Statement.md](../Data-Provenance-Statement.md).

The revised presentation, report and supporting documents were rendered again. The academic workbook copies and summary tables were checked for preservation of the existing numeric values and hypothesis decisions. The original inputs and the frozen analysis files matched their saved hashes. No statistical analysis or additional authenticity investigation was undertaken.

## Documentation consolidation

The Word and PDF report each contain one explicit provenance disclosure, in Section 3.2, and one reference to the authoritative [Data-Provenance-Statement.md](../Data-Provenance-Statement.md). The recursive review covered editable Office files and their metadata, rendered PDFs, tables, and supporting documents. Standalone documents retain a short qualification where relevant. Historical sources, statistical scripts and original inputs were not edited. The verification checked the existing outputs without rerunning statistical models.

```text
PASS: one explicit methodology disclosure and one reference in both report formats. Standalone materials retain concise qualifications. No duplicate detailed disclosure in other current deliverables.
```

## Scoped correlation and submission corrections

- The Kendall and Spearman supplementary CSV matrices and the Kendall, Spearman and ordinary Pearson worksheets in the submission workbook duplicated partial Pearson coefficients. The 15 distinct pairs and their mirrored cells in each affected matrix now use the corresponding method-tagged estimates from the existing `correlations.csv`. The partial Pearson CSV and worksheet were preserved.
- This task checked the CSV and worksheet coefficients and symmetry against the authorized estimates. Within the workbook package, only the three specified worksheet XML parts changed, and their changes were limited to the off-diagonal coefficient cells.
- The presentation cover now carries the three authors and enrollment numbers, degree programme, university and supervisor as stated in the Word report. The submission date was not documented there, so the existing slide placeholder remains. Slides 2–18, speaker notes and all other presentation package components were preserved.
- The README administrative instructions were updated and the Methodology provenance reference was made clickable. SHA-256 checks verified that the three read-only files were unchanged. Earlier verification findings above describe previous work. No statistical models were rerun during this correction.
