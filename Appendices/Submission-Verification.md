# Submission verification

The response workbook was opened for reading and its SHA-256 digest was rechecked. The independent screen recomputed the duplicate union and per-rule counts, item validity, strain eligibility, respondent counts, scale means, source and retained demographic distributions and raw alpha. The current dataset and its limits are documented in the [provenance statement](../Data-Provenance-Statement.md). The separate [source provenance discrepancy](Source-Provenance-Finding.md) records the project owner’s confirmation and conflicting exact-match labels.

Validation recalculated all 60 correlation estimates and checked their four separate matrices and Holm adjustments. A second implementation refitted all 12 principal OLS and moderation models with HC3 and the four sets of indirect paths. The indirect product standard errors and percentile intervals were independently reproduced from 5,000 draws for each path in both distinct quality populations. All ten WLSMV models were refitted, comparing fit statistics, loadings, SEs and residual correlations. Independent measurement checks included ordinal alpha, KMO and full eigenvalues. The vectorized polychoric implementation was verified against `psych` on each primary section.

The full-precision CSVs supply the document and visualization tables. Both aggregate Excel workbooks were reopened and their worksheet cells were reconciled to the companion CSVs. The public files contain no participant vectors or row-linked exclusion audit. The [numerical receipt](Verification-Numerical.json) records verified workbook cells and document page counts.

All regenerated narrative documents were rendered using LibreOffice Writer and checked with Poppler. Inspection covered page bounds, readable figures, table continuations, captions and pagination. The report contents page was updated from the final rendered pagination. The one-page summary occupies one page.

All 23 regenerated PDF files passed strict parsing. The preserved four-page original questionnaire opened and yielded text in Poppler. A strict PDF parser flagged its original cross-reference table, so the framework copy was retained byte-for-byte and its visible questionnaire wording is also provided in the report appendix and codebook.

The [public release file manifest](../Public-Release-Manifest.csv) identifies the active files and their checksums. The analysis scripts and package versions are documented in the [pipeline instructions](../Pipeline/README.md).
