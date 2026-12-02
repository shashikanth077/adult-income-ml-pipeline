#!/usr/bin/env bash
# Builds the VGTU-format report (DOCX + PDF) and slides (PPTX) from the pipeline outputs.
# Needs python-pptx, and LibreOffice (soffice) for the PDF.
set -euo pipefail
cd "$(dirname "$0")/.."
read -r -a SOFFICE <<< "${SOFFICE:-soffice}"
python report/build_report_vgtu.py
python report/build_slides_vgtu.py
"${SOFFICE[@]}" --headless --convert-to pdf --outdir report report/HW4_Report_VGTU.docx >/dev/null
echo "built report/HW4_Report_VGTU.{docx,pdf} and report/HW4_Slides_VGTU.pptx"
