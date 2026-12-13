"""Run the research rebuild end to end in a new output directory."""
import argparse
import csv
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys

from pdf_pages import page_map, verify_pagination
from release_notes import make_notes


HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SECTIONS = ["Abstract", "Executive-Summary", "One-Page-Research-Summary",
            "Results-and-Discussion", "Statistical-Methods-Guide"]


def run(program, *args):
    subprocess.run([str(program), *map(str, args)], check=True)


def python(file, *args):
    run(sys.executable, HERE / file, *args)


def render(program, profile, output, *inputs):
    run(program, f"-env:UserInstallation={profile.as_uri()}", "--headless", "--convert-to",
        "pdf:writer_pdf_Export", "--outdir", output, *inputs)
    for file in inputs:
        if not (output / file.with_suffix(".pdf").name).is_file():
            raise RuntimeError(f"PDF export did not create {file.with_suffix('.pdf').name}")


def manifest(root):
    manifest_path = root / "Public-Release-Manifest.csv"
    with manifest_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["path", "bytes", "sha256"])
        for path in sorted(root.rglob("*")):
            if path.is_file() and path != manifest_path and ".git" not in path.relative_to(root).parts:
                content = path.read_bytes()
                writer.writerow([path.relative_to(root).as_posix(), len(content),
                                 hashlib.sha256(content).hexdigest()])
        writer.writerow([manifest_path.name, "", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("release", type=Path)
    parser.add_argument("private", type=Path)
    parser.add_argument("--rscript", default="Rscript")
    parser.add_argument("--office", default="libreoffice")
    parser.add_argument("--node", default="node")
    args = parser.parse_args()
    root = args.release.resolve()
    private = args.private.resolve()
    if private.is_relative_to(root):
        parser.error("The private analysis directory must be outside the release directory.")
    if root.exists() and any(root.iterdir()):
        parser.error("Use a new release directory to avoid mixing files from separate runs.")
    private.mkdir(parents=True, exist_ok=True)
    target = root / "Appendices"
    target.mkdir(parents=True, exist_ok=True)
    for name in ("References.bib", "Appendices/Original-Hypotheses.txt",
                 "Appendices/Original-Questionnaire.pdf", "Appendices/Questionnaire-Codebook.csv"):
        shutil.copyfile(REPO / name, root / name)
    shutil.copytree(REPO / "Appendices" / "Framework", target / "Framework")
    workbook = args.workbook.resolve()
    core = target / "Supplementary-Results"
    derived = private / "analytical.csv"
    python("prepare.py", workbook, root, private)
    match_note = REPO / "Appendices" / "Source-Provenance-Finding.md"
    if match_note.exists():
        original_provenance = (REPO / "Appendices" / "Supplementary-Results" / "provenance.csv")
        current_provenance = core / "provenance.csv"
        def digest_record(path):
            with path.open(encoding="utf-8", newline="") as file:
                return {row["field"]: row["value"] for row in csv.DictReader(file)}["sha256"]
        if digest_record(original_provenance) == digest_record(current_provenance):
            shutil.copyfile(match_note, target / match_note.name)
            name = "source_provenance_match.csv"
            shutil.copyfile(original_provenance.with_name(name), core / name)
    run(args.rscript, HERE / "models.R", derived, core)
    python("correlations.py", derived, core)
    for mode in ("efa", "cfa"):
        run(args.rscript, HERE / "measurement.R", derived, core, mode)
    python("figures.py", root)
    python("report.py", root)
    profile = private / "writer-profile"
    report = root / "Research-Report.docx"
    render(args.office, profile, root, report, *(root / f"{name}.docx" for name in SECTIONS))
    render(args.office, profile, target, target / "Methodology.docx")
    page_numbers = private / "document-pages.json"
    python("pdf_pages.py", report.with_suffix(".pdf"), page_numbers)
    python("report.py", root, "--page-map", page_numbers)
    render(args.office, profile, root, report)
    verify_pagination(report.with_suffix(".pdf"))
    sheets = private / "typed-aggregate-tables.json"
    python("package_tables.py", root, sheets)
    run(args.node, HERE / "workbooks.mjs", sheets, target, private)
    make_notes(root, HERE)
    check = target / "Submission-Verification.md"
    check.write_text("# Submission verification\n\nIndependent checks were run by the "
                     "analysis pipeline. Physical page inspection remains a separate step.\n",
                     encoding="utf-8")
    manifest(root)
    receipt = private / "verification.json"
    python("verify.py", workbook, derived, root, receipt)
    run(args.rscript, HERE / "verify_measurement.R", derived, core)
    run(args.rscript, HERE / "verify_bootstrap.R", derived, core)
    shutil.copyfile(receipt, target / "Verification-Numerical.json")
    check.write_text("# Submission verification\n\nThe independent numerical checks "
                     "completed. See the [machine-readable receipt](Verification-Numerical.json). "
                     "Physical page inspection remains a separate step.\n", encoding="utf-8")
    manifest(root)


if __name__ == "__main__":
    main()
