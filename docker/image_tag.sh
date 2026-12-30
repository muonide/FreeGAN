#!/usr/bin/env bash
# Print the tag of the tool image. The tag is a hash of the files that define the image,
# so a changed image always gets a new tag.
set -euo pipefail

if [ "${1:-}" = "--help" ]; then
    echo "Usage: image_tag.sh    Print the image tag for this checkout."
    exit 0
fi

cd "$(dirname "$0")/.."
cat docker/Dockerfile docker/collect_sources.py docker/collect_package_sources.sh \
    docker/sources/openroad.patch docker/sources/openroad.tsv docker/sources/openvaf-Cargo.lock \
    docker/write_tool_versions.sh requirements.txt | sha256sum | cut -c 1-12
