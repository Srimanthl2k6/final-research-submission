# Reproduce the submission

Use the original workbook outside the repository. Its filename, SHA-256 and coding key are recorded in the [provenance statement](../Data-Provenance-Statement.md). The pipeline writes a private scored dataset and a row-linked exclusion audit. Choose a private destination outside the public release and its Git working tree.

## Runtime

The statistical run used Python 3.12, R 4.3 and Ubuntu under WSL. The pinned Python dependencies are in [requirements.txt](requirements.txt). R requires `psych`, `GPArotation`, `lavaan`, `pbivnorm`, `semTools`, `sandwich` and `lmtest`, as well as the recommended package `MASS`. Exact R versions are captured in the [measurement](../Appendices/Supplementary-Results/efa_session.txt), [CFA](../Appendices/Supplementary-Results/cfa_session.txt) and [models](../Appendices/Supplementary-Results/model_session.txt) sessions. The [correlation session](../Appendices/Supplementary-Results/correlation_session.txt) records its main Python packages.

For the package step, install LibreOffice with Writer and use a Node.js environment with the `@oai/artifact-tool` module resolvable from `Pipeline/workbooks.mjs`. The Codex bundled artifact runtime provides that module. Use the same platform for the workbook, Rscript and LibreOffice paths or invoke the component commands with translated paths. The numerical CSVs can be rebuilt without the spreadsheet layout module.

```sh
python -m pip install -r Pipeline/requirements.txt
python Pipeline/run.py /private/source.xlsx /new-output/release /private/analysis
```

## Numerical rebuild only

```sh
python Pipeline/prepare.py /private/source.xlsx /new-output/release /private/analysis
Rscript Pipeline/models.R /private/analysis/analytical.csv /new-output/release/Appendices/Supplementary-Results
python Pipeline/correlations.py /private/analysis/analytical.csv /new-output/release/Appendices/Supplementary-Results
Rscript Pipeline/measurement.R /private/analysis/analytical.csv /new-output/release/Appendices/Supplementary-Results efa
Rscript Pipeline/measurement.R /private/analysis/analytical.csv /new-output/release/Appendices/Supplementary-Results cfa
```

- Indirect resampling starts at 31000 plus the model index. Distinct restricted populations add 100 times the population index. There are 5,000 paired case draws per product.
- Section-level measurement seeds begin at 42000 plus section index. Parallel-analysis permutations begin at 52000 plus section index. Split-sample feasibility begins at 62000 plus section index. The same 150 recorded case draws from the ordinal resampling stream are used for the loading intervals.
- Correlation bootstrap streams begin at 72000 plus the zero-based pair index. Each zero-order method uses the same 5,000 case index draws within a pair.
- The vectorized bivariate-normal rectangle implementation is checked against the independent `psych` implementation on each primary section. The [EFA summary](../Appendices/Supplementary-Results/efa_summary.csv) records the maximum absolute differences.
- The output appendix includes warning summaries for factor estimates and a separate specification table for CFA. Diagnostic inferences use the evidence rules in the [methodology](../Appendices/Methodology.md).

The public Git tree contains aggregate materials only. The two private CSVs and the original workbook are outside that tree.
