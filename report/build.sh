#!/usr/bin/env bash
# Builds the report (DOCX + PDF, two passes for the table of contents) and the slides.
# Needs node with the "docx" and "pptxgenjs" packages, LibreOffice (soffice) and pdftotext.
set -euo pipefail
cd "$(dirname "$0")/.."
export NODE_PATH="${NODE_PATH:-$(npm root -g)}"
read -r -a SOFFICE <<< "${SOFFICE:-soffice}"
node report/build_report.js
"${SOFFICE[@]}" --headless --convert-to pdf --outdir report report/HW4_Report_VGTU.docx >/dev/null
python report/toc_pages.py report/HW4_Report_VGTU.pdf
node report/build_report.js
"${SOFFICE[@]}" --headless --convert-to pdf --outdir report report/HW4_Report_VGTU.docx >/dev/null
node report/build_slides.js
for f in report/HW4_Report_VGTU.docx report/HW4_Slides_VGTU.pptx; do zip -dq "$f" '*/' 2>/dev/null || true; done
echo "built report/HW4_Report_VGTU.{docx,pdf} and report/HW4_Slides_VGTU.pptx"
