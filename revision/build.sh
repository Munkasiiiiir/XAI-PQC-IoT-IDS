#!/bin/bash
# Rebuild summaries, figures, manuscript and supplement from saved results. usage: build.sh OUTDIR
set -e; cd "$(dirname "$0")"; P=${1:-out}; mkdir -p $P/fig
python3 agg_m.py >/dev/null; python3 absent.py >/dev/null; [ -n "$SKIP_T" ] || { python3 agg_t.py >/dev/null; python3 agg6.py >/dev/null; python3 agg7.py >/dev/null; }; python3 facts.py; python3 figs.py $P/fig; python3 paper.py $P/main.docx $P/fig; python3 si.py $P/si.docx $P/fig
(cd $P && soffice --headless --convert-to pdf main.docx si.docx >/dev/null 2>&1; pdfinfo main.pdf | grep Pages; pdfinfo si.pdf | grep Pages)
python3 subfiles.py $P; [ ! -e letter.py ] || python3 letter.py $P; python3 gabs.py $P/graphical_abstract.png
python3 verify.py $P/main.docx $P/si.docx
python3 table4_check.py $P/main.docx $P/TABLE4_CELLS.csv > $P/table4_check.txt || { cat $P/table4_check.txt; exit 1; }; tail -1 $P/table4_check.txt
[ ! -e changelog_iot.py ] || python3 changelog_iot.py $P/CHANGELOG_IoT_tasks.md
