#!/usr/bin/env bash
# Compile MVSG for ngspice and Xyce. This takes about one minute.
# Run this script in a container that has openvaf and buildxyceplugin.
set -euo pipefail

if [ $# -ne 1 ] || [ "$1" = "--help" ]; then
    echo "Usage: build.sh DIR    Write mvsg.osdi (ngspice) and mvsg.so (Xyce) to DIR."
    [ "${1:-}" = "--help" ]
    exit
fi

here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1"
out=$(cd "$1" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

python3 "$here/make_variants.py" "$work"
openvaf "$work/mvsg_ngspice.va" -o "$out/mvsg.osdi"
cd "$work"
buildxyceplugin -o mvsg mvsg_xyce.va "$out"
