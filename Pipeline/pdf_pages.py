"""Find actual section page numbers after rendering and check document pagination."""
import argparse
import json
from pathlib import Path
import re

from pypdf import PdfReader


HEADINGS = ("Abstract", "1. Introduction", "2. Literature Review", "3. Research Methodology",
            "4. Results", "5. Discussion", "6. Limitations", "7. Conclusion", "References",
            "Appendix A. Questionnaire and scoring", "Appendix B. Original hypotheses")


def page_map(pdf):
    results = {}
    book = PdfReader(pdf)
    for n, page in enumerate(book.pages, 1):
        if n in (1, 3):
            continue
        candidates = [" ".join(line.split()) for line in page.extract_text().splitlines()]
        for label in HEADINGS:
            if label in candidates and label not in results:
                results[label] = n
    assert results.keys() == set(HEADINGS), set(HEADINGS).difference(results)
    assert list(results.values()) == sorted(set(results.values()))
    return results


def verify_pagination(pdf):
    book = PdfReader(pdf)
    toc = book.pages[2].extract_text()
    for label, n in page_map(pdf).items():
        assert re.search(re.escape(label) + r"\s+" + str(n) + r"\b", toc), (label, n)
    report_text = "\n".join(p.extract_text() for p in book.pages)
    for count, kind in ((12, "Table"), (11, "Figure")):
        labels = re.findall(rf"^{kind} (\d+)\.", report_text, re.MULTILINE)
        assert [int(label) for label in labels] == list(range(1, count + 1))
    assert "\ufffd" not in report_text
    assert all(len(page.extract_text().strip()) > 80 for page in book.pages)
    for n, page in enumerate(book.pages, start=1):
        text = page.extract_text()
        assert re.search(rf"(?:^|\n){n}(?:\n|$)", text), (n, text[-100:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("map_output", type=Path, nargs="?")
    args = parser.parse_args()
    if args.map_output:
        args.map_output.write_text(json.dumps(page_map(args.report)), encoding="utf-8")
    else:
        verify_pagination(args.report)


if __name__ == "__main__":
    main()
