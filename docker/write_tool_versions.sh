#!/usr/bin/env bash
# Print TOOL_VERSIONS.md. The container build runs this script inside the image.
set -euo pipefail

if [ "${1:-}" = "--help" ]; then
    echo "Usage: write_tool_versions.sh    Print a Markdown table of the tool versions."
    exit 0
fi

# Print one table row: the name, the release or commit, and the version output.
row() {
    local name=$1 pin=$2 output
    shift 2
    output=$("$@" 2>&1 < /dev/null) || { echo "$name does not run: $output" >&2; exit 1; }
    # Keep the first line that holds a digit. ngspice prints a line of stars first.
    output=$(grep -m 1 '[0-9]' <<< "$output" | sed 's/^[* ]*//; s/ *$//; s/.*<release name=.\([^" ]*\). version=.\([^" ]*\)" .*/\1 \2/')
    echo "| $name | \`$pin\` | $output |"
}

# The upstream image records the release or commit of each tool in a SOURCES file.
pin() {
    awk -v tool="$1" '$1 == tool { print $2 }' "/foss/tools/$1/SOURCES"
}

cat << 'EOF'
# Tool versions

The container build writes this file. Do not edit it by hand.
`docker/README.md` tells you how to update it.

| Tool | Release or commit | Version output |
|---|---|---|
EOF
row Python "Ubuntu 24.04 package" python3 --version
row ngspice "$(pin ngspice)" ngspice --version
row Xyce "$(pin xyce)" Xyce -v
# Upstream builds ADMS without recording the commit. The digest of the upstream image fixes it.
row ADMS "from the pinned upstream image" admsXml --version
row OpenVAF-reloaded "$(pin openvaf)" openvaf --version
row KLayout "$(pin klayout)" klayout -v
row Xschem "$(pin xschem)" xschem --version
row Magic "$(pin magic)" magic --version
row Netgen "$(pin netgen)" netgen -batch quit
row Yosys "$(pin yosys)" yosys -V
row OpenROAD "$(pin openroad)" openroad -version
# OpenSTA is part of the OpenROAD build, so it has the same commit.
row OpenSTA "$(pin openroad)" sta -version
