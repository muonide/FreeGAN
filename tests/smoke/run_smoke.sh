#!/usr/bin/env bash
# Run each tool once and prove that the Verilog-A -> OSDI -> ngspice path works.
# Run this script inside the FreeGaN tool container.
set -uo pipefail

if [ "${1:-}" = "--help" ]; then
    echo "Usage: run_smoke.sh    Run every smoke test. The exit code is 1 if a test fails."
    exit 0
fi

here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
failures=0

# Run one smoke test: a name, then the command.
check() {
    local name=$1 output
    shift
    if output=$("$@" 2>&1 < /dev/null); then
        echo "PASS  $name"
    else
        echo "FAIL  $name"
        echo "$output" | sed 's/^/      /'
        failures=$((failures + 1))
    fi
}

divider() {
    cp "$here/divider.cir" "$work" && cd "$work" || return 1
    ngspice -b divider.cir > divider.log 2>&1
    cat divider.log
    # Expect 0.75 V, within 1e-6.
    awk '$1 == "v(out)" { found = 1; error = $3 - 0.75; if (error < 0) error = -error }
         END { exit !(found && error < 1e-6) }' divider.log
}

check "Python packages" python -c "import yaml, jsonschema, bibtexparser"
check "ngspice" ngspice --version
check "Xyce" Xyce -v
check "KLayout" klayout -v
check "Magic" magic --version
check "Netgen" netgen -batch quit
check "Yosys" yosys -V
check "OpenROAD" openroad -version
check "OpenSTA" sta -version
check "OpenVAF compiles resistor.va" openvaf "$here/resistor.va" -o "$work/resistor.osdi"
check "ngspice simulates the Verilog-A divider" divider
check "TOOL_VERSIONS.md matches the container" diff "$here/../../TOOL_VERSIONS.md" /foss/TOOL_VERSIONS.md

if [ "$failures" -gt 0 ]; then
    echo "$failures smoke test(s) failed"
    exit 1
fi
echo "All smoke tests passed"
