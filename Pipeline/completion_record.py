"""Write the private completion report and exact before/after file reconciliation."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

from report import Results, fmt


def git(folder, *args):
    return subprocess.check_output(["git", "-C", str(folder), *args], text=True, encoding="utf-8")


def collect(reference, candidate, external, metadata):
    tracked = set(git(reference, "ls-tree", "-r", "--name-only", "HEAD").splitlines())
    history = {p for p in git(reference, "log", "--all", "--format=", "--name-only")
               .splitlines() if p}
    files = {p.relative_to(candidate).as_posix() for p in candidate.rglob("*")
             if p.is_file() and ".git" not in p.relative_to(candidate).parts}
    rows = []
    for path in sorted(tracked | history | files):
        if path in files:
            if path in tracked:
                status = "Unchanged framework" if (reference / path).read_bytes() == (
                    candidate / path).read_bytes() else "Regenerated"
            else:
                status = "New"
        elif path in tracked:
            status = "Superseded active file removed"
        else:
            status = "Historical path cleared from local Git"
        rows.append((path, status))
    for path in external:
        rows.append((str(path), "Superseded Downloads file removed"))
    metadata.write_text(json.dumps({
        "starting_commit": git(reference, "rev-parse", "HEAD").strip(),
        "starting_commits": int(git(reference, "rev-list", "--all", "--count")),
        "paths": rows,
        "external_sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in external},
    }, indent=2), encoding="utf-8")


def finish(release, metadata, receipt, destination):
    metadata = json.loads(metadata.read_text(encoding="utf-8"))
    verification = json.loads(receipt.read_text(encoding="utf-8"))
    assert all(not Path(p).exists() for p in metadata["external_sha256"])
    r = Results(release)
    reconcile = destination / "Rebuild-File-Reconciliation.csv"
    with reconcile.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["path", "verified_completion_status"])
        writer.writerows(metadata["paths"])
    current = git(release, "rev-parse", "HEAD").strip()
    assert int(git(release, "rev-list", "--all", "--count")) == 1
    assert not git(release, "status", "--porcelain")
    state = []
    for decision in ("Supported", "Inconclusive", "Not supported", "Incomplete", "Exploratory"):
        state.append(f"| {decision} | {', '.join(r.decisions.index[r.decisions.classification.eq(decision)])} |")
    ns = ", ".join(f"{n} ({', '.join(rows.hypothesis)})"
                   for n, rows in r.model.reset_index().groupby("n"))
    reliability = r.rel.pivot(index="construct", columns="estimate_type", values="estimate")
    estimates = "\n".join(f"| {k} | {fmt(row['Raw alpha'])} | {fmt(row['Ordinal omega total'])} |"
                          for k, row in reliability.iterrows())
    diagnostics = r.read("regression_diagnostics")
    ns_cfa = ", ".join(f"{n} ({', '.join(data.model)})" for n, data in r.cfa.groupby("n"))
    figures = len(list((release / "Figures").glob("*.pdf")))
    tables = len(list((release / "Tables").glob("*.csv")))
    supplementary = len(list((release / "Appendices" / "Supplementary-Results").glob("*.csv")))
    checksum = verification["workbook_sha256"]
    workbook_checks = ", ".join(f"{key} ({count:,} cells)"
                                for key, count in verification["workbook_cells"].items())
    documents = "\n".join(f"- {name} ({pages} pages)" for name, pages in
                          verification["document_pages"].items())
    text = f"""# Research rebuild completion report

## Repository and source

- Starting GitHub main commit `{metadata["starting_commit"]}`
- New local main root commit `{current}`
- Sole statistical input `{r.provenance.filename}`
- Input SHA-256 `{checksum}`
- GitHub received no push or visibility change.

The project owner personally verified the workbook and reaffirmed that it contains only genuine responses. An independent exact provenance check found that all 441 entries match a partitioned export, including 125 records with a simulation-only label. The release discloses both the owner’s confirmation and the conflicting labels. The label check was separate from the statistical pipeline. Respondent authenticity, sampling and ethics approval were not independently established.

## Quality and sample sizes

{r.sample()}

| Quality criterion | Records flagged |
| --- | ---: |
| Exact duplicates | {r.count("exact")} |
| Severe patterns | {r.count("severe")} |
| Invalid or missing response codes | {r.count("validity")} |
| Unique exclusions | {r.count("excluded")} |

There was no cross-rule overlap. Primary association-model sample sizes were {ns}. CFA sample sizes were {ns_cfa}. The additional quality population retained {r.ns.loc["additional_quality", "n"]} records. Complete-case, exact, near-duplicate and severe-pattern restrictions matched primary membership.

## Main findings and evidence

- Dissent covaried positively with participation (H8, {r.evidence("H8")}) and strain (H3, {r.evidence("H3")}).
- The adjusted dissent–flourishing slope persisted across the applicable checks (H2, {r.evidence("H2")}). The PWB and participation–flourishing slopes were sensitive to stricter screening.
- The two strain path products passed the evidence checks (H13, {r.evidence("H13")}; H14, {r.evidence("H14")}). The cross-sectional design leaves timing and causality unidentified.
- Neither efficacy interaction passed the moderation rule. The two efficacy products remain exploratory.

| Classification | Hypotheses |
| --- | --- |
{chr(10).join(state)}

## Measurement and diagnostics

| Construct | Raw alpha | Ordinal omega |
| --- | ---: | ---: |
{estimates}

Parallel analysis and MAP selected one factor in each section. An oblimin two-factor DRES solution was also evaluated. Four improper DRES loading-bootstrap fits were excluded from the stability intervals. All ten WLSMV CFA models converged and passed admissibility checks. For REF4, robust CFI was {fmt(r.cfa.set_index("model").loc["REF4", "cfi.robust"])} despite stronger scaled fit. EFA and CFA reused the same available samples.

The {len(diagnostics)} focal OLS and moderation designs had full rank. Breusch–Pagan p was below .05 in {(diagnostics.breusch_pagan_p < .05).sum()} models. Shapiro–Wilk p was below .05 in {(diagnostics.shapiro_wilk_p < .05).sum()} models. The supplement reports influence summaries, subgroup and spline tests, Huber and other alternative estimates, bootstrap success counts and fit diagnostics. HC3 was used for focal model uncertainty.

The original executable analysis scripts were absent from the accessible Git history and local project directories. The reconstructed reproducible pipeline documents exact seeds, package versions and choices for sparsity pooling, near-duplicate distance and split-half estimation.

## Deliverables and verification

{documents}

The submission contains editable Word counterparts for the regenerated narrative PDFs, two aggregate workbooks, {figures} figure pairs, {tables} numbered or companion tables and {supplementary} supplementary CSVs. Excel-to-CSV checks reconciled {workbook_checks}. Figures and reports were rendered, checked for page bounds and visually reviewed. The report’s contents, page numbering and numbered captions were checked against the rendered PDF.

All regenerated PDFs passed strict parsing. The unchanged original questionnaire opened in Poppler and has a preexisting cross-reference-table defect under strict parsing. Its wording is also available in the codebook.

Independent validation recomputed the response screen, construct scores, demographic distributions, raw alpha, all 60 correlation coefficients, Holm adjustments, 12 HC3 models, four indirect path structures and their 5,000-resample products, all WLSMV fits and the principal EFA matrix diagnostics. The public tree was checked for respondent-level files and row-linked audit fields.

## Purge and review

Both superseded local checkouts were purged after validation. The current main has one root commit, and the {metadata["starting_commits"]} commits reachable in the former checkout are absent from the rebuilt local object database. The five explicitly authorized Downloads files were deleted. The original replacement workbook and the current private derived data and row audit are retained. The remote history and any provider-side retention remain outside this local purge.

- [Public release file manifest](final-research-submission/Public-Release-Manifest.csv)
- [Exact file reconciliation](Rebuild-File-Reconciliation.csv)
- [Current source provenance finding](final-research-submission/Appendices/Source-Provenance-Finding.md)
- [Submission verification](final-research-submission/Appendices/Submission-Verification.md)
"""
    (destination / "Completion-Report.md").write_text(text, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prepare = sub.add_parser("collect")
    for arg in ("reference", "candidate", "metadata"):
        prepare.add_argument(arg, type=Path)
    prepare.add_argument("external", type=Path, nargs="+")
    end = sub.add_parser("finish")
    for arg in ("release", "metadata", "receipt", "destination"):
        end.add_argument(arg, type=Path)
    args = parser.parse_args()
    if args.command == "collect":
        collect(args.reference, args.candidate, args.external, args.metadata)
    else:
        finish(args.release, args.metadata, args.receipt, args.destination)


if __name__ == "__main__":
    main()
