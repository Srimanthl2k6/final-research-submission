# Research methodology

## Design, instrument and applicability

The supplied workbook contained 441 records and 63 questionnaire items. The fixed moderate screen retained 439 records (99.55%). Both members of one exact duplicate pair were excluded. No record met the severe-pattern or response-validity exclusion rule. Primary analyses involving strain used the 435 retained records with at least one dissent item above Never.

The current workbook is the sole analytical input. See the [data provenance statement](../Data-Provenance-Statement.md) for source assurance and its limits. The 63 items map in order to ODE (Q1–Q13), CE (Q14–Q23), CCP (Q24–Q35), DRES (Q36–Q45), PWB (Q46–Q55) and FS (Q56–Q63). Section B asks about agreement using frequency response labels, which limits the efficacy interpretation. Sections A and C combine frequencies of different behaviors, so their scores are behavioral indices.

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

The assessed populations include complete-case, exact-duplicate restricted, near-duplicate restricted (two complete retained vectors differ at exactly one item), severe-pattern restricted, and a stricter screen excluding any near duplicate, run of 10 or periodic section. Four comparisons share the primary membership. The stricter population retains 268 records. Singleton exact-pattern clusters on the primary sample generate the same HC3 covariance with the cluster-count correction. Comparable Flourishing sum results use a deterministic eightfold unit conversion. Same-membership and equivalent scoring comparisons provide no independent replication.

Supplementary OLS sensitivity includes age-only, unadjusted, Cook’s-distance-restricted and quality-restricted estimates, alternative strain applicability and subscales, Huber M estimates, nonlinear fits and subgroup interactions. These model checks are supplementary to the decision grid.

The supplied public repository exposes the research framework, aggregate outputs and model specifications. Its accessible Git history and available local work directories did not contain the original executable statistical scripts. The supplied pipeline reconstructs the documented analyses. The source does not specify the exact near-duplicate distance, sparse-category cutoff, split-half implementation or original random seeds. This build explicitly records those reconstruction choices, the new seeds and package versions. See Pipeline/README.md for execution commands.
