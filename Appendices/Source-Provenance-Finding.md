# Source provenance discrepancy

The replacement workbook has one sheet titled **Genuine Responses**. The project owner reported personally verifying the supplied responses. After being shown the exact match and source labels, the owner reaffirmed that the uploaded workbook contains only genuine responses and directed that it be used. An exact provenance comparison found that the multiset of all 441 four-demographic and 63-answer vectors is identical to the multiset across three explicitly labeled tabs in a partitioned export of the same records.

| Label in the partitioned export | Exact matches to the replacement workbook |
| --- | ---: |
| Digital - unverified | 279 |
| Scans - provisional | 37 |
| Simulation only - synthetic | 125 |
| Total | 441 |

The 125 simulation-labeled records represent 28.34% of the source workbook. The evidence establishes an exact match and the labels attached to the matching export. It does not independently establish how any record was produced or whether the labels were correct.

The candidate statistical outputs used only the replacement workbook. The partitioned export was inspected separately to verify provenance. Its responses and labels were excluded from scoring, filtering, model fitting and hypothesis decisions. No individual answers, record IDs or row links are included in this note.

The estimates describe the supplied workbook. No source documentation resolving the discrepancy was provided. The owner’s confirmation and the conflicting export labels are both recorded so readers can distinguish source assurance from internal data checks.

The separate [provenance verifier](../Pipeline/verify_provenance_overlap.py) compared SHA-256 digests of canonical 67-field vectors, preserving multiplicities. The partitioned export had SHA-256 `632a1747d7b94f1e5fe74b033b70da1cb2b8354707c665e43ca68ea2297ad95d`. The [aggregate match counts](Supplementary-Results/source_provenance_match.csv) contain no respondent identifiers.
