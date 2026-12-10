# Moderate response-quality reanalysis

Authoritative starting commit: `8cb509b9179e4af7b6ef2277288258e6e51b3c92`. Original response workbook SHA-256, verified against the controlled copy: `c543ecbbbf521e881b73315756f9a304e7aebb051c4aff01fa92ae4432b13fab`.

## Inclusion and scoring

The 328 original rows contain four demographic fields and Q1–Q63. Raw cells and row order were matched to the prior scoring input to preserve the two existing ambiguous Q61 marks. Rule A flags every member of an exact 63-answer duplicate group (14). Rule B flags any run of at least 20 equal responses, or any run of at least 10 alongside a periodic section (33). Periodicity means at least 80% of a section matched its first 2 or 3 answers repeated, provided the template was nonconstant. Rule C flags any missing or out-of-range original response (0). Exact duplicates and severe patterns overlapped in 11 records. The union excluded 36 and retained 292 (89.02%). Original demographic values and response cells were preserved. The audit uses Excel row locators and stays in controlled local storage with the two response workbooks. The public release contains aggregate exclusion counts and comparisons.

The two ambiguous Q61 marks remain missing in the analytical scoring only. Both records remain in the filtered dataset. Available-case Flourishing uses 292 records and the complete item vector uses 290. Strain analyses use 289 records with reported dissent. The combination of strain eligibility and complete Flourishing indicators uses 288.

## Model and robustness checks

The stored R implementations were adapted in isolation. Estimators, covariates, model equations, confidence-interval methods, bootstrap and permutation settings, Holm families and decision rules were preserved. The original sparse-category pooling algorithm was rerun in the filtered population. The primary model uses the available Flourishing mean. The seven scoring treatments include one treatment identical to recorded codes. Five quality definitions were reapplied inside the moderately filtered sample. Deduplication and severe restriction coincide with its primary membership, so the 35 evaluations do not constitute independent checks.

The original 328-primary baseline remains at the starting commit. Comparison tables retain original and revised outcomes. These results describe workbook associations. The quality filter changes the population being estimated and supplies no independent evidence of recruitment, collection or construct validity.

## Results

Supported: H3, H4, H5, H8, H13, H14.
Not supported: H1, H2, H6, H7, H9, H10, H11, H12.
H15 remains incomplete. Its two extensions remain exploratory. H2, H6, H10 and H12 changed from inconclusive to not supported under the continued decision criteria. The four filtered primary Holm p-values were H2 .190, H6 .087, H10 .087, H12 .464.
