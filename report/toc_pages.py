"""Second pass for the static table of contents.

Renders the DOCX to PDF with LibreOffice, finds the page of every heading and
writes report/toc_pages.json; build_report.js then puts the page numbers in.
Usage:  python report/toc_pages.py report/HW4_Report_VGTU.pdf
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
pdf = Path(sys.argv[1])
text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
pages = text.split("\f")

heads = re.findall(r'H[12]\("([^"]+)"\)', (HERE / "build_report.js").read_text())
norm = lambda s: re.sub(r"\s+", " ", s).strip().lower()
found = {}
for h in heads:
    for i, page in enumerate(pages[2:], start=3):  # skip title page and contents
        if any(norm(line) == norm(h) for line in page.splitlines()):
            found[h] = i
            break
missing = [h for h in heads if h not in found]
(HERE / "toc_pages.json").write_text(json.dumps(found, indent=1))
print(json.dumps(found, indent=1))
if missing:
    print("NOT FOUND:", missing)
