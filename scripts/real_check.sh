#!/bin/bash
# Run the qc-render image on a local copy of a brainlife instance dir, laid out as on the resource:
#   <instance>/<staging task>/<dataset>/..., <instance>/<app task>/{config.json,output/...}, <instance>/<validator task>/config.json
# Usage: scripts/real_check.sh <instance dir> <validator task dir name> [datatype] [image]
# Real data stays in that local dir; never commit it.
set -euo pipefail
inst=$(cd "$1" && pwd); vtask=$2; datatype=${3:-anat}; img=${4:-brainlife/qc-render:0.1.0}
docker run --rm -v "$inst:/inst" -w "/inst/$vtask" "$img" qc-render "$datatype" .
ls -la "$inst/$vtask/secondary/qc"
du -ch "$inst/$vtask/secondary/qc"/*.png | tail -1
cat "$inst/$vtask/secondary/qc/qc.json"
