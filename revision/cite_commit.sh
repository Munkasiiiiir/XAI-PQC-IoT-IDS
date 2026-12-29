#!/bin/bash
# Run after pushing the branch: checks that the package commit is public, then builds the manuscript that cites it (out/main.docx, out/main.pdf).
# usage (in the repository root, on branch iot-submission): bash revision/cite_commit.sh
set -e; cd "$(dirname "$0")/.."; C=$(git rev-parse HEAD); U=${1:-https://github.com/Munkasiiiiir/XAI-PQC-IoT-IDS}; T=$(mktemp -d)
git init -q "$T"; git -C "$T" fetch -q --depth 1 --filter=blob:none $U "$C" 2>/dev/null || { echo "commit $C is not on $U yet: push the branch first"; exit 1; }
echo "commit $C is public"; export RXIDS_PUBLISHED=1 RXIDS_COMMIT=$C; bash revision/run_all.sh tables; echo "use revision/out/main.docx and revision/out/main.pdf"
