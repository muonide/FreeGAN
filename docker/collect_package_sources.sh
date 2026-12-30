#!/usr/bin/env bash
# Download the source packages of the Ubuntu and Python packages in the tool image.
# The container build runs this script inside the image, as root. It needs the network.
set -euo pipefail

if [ $# -ne 1 ] || [ "$1" = "--help" ]; then
    echo "Usage: collect_package_sources.sh DIR    Write the source packages to DIR/ubuntu and DIR/python."
    [ "${1:-}" = "--help" ]
    exit
fi

mkdir -p "$1/ubuntu" "$1/python"
out=$(cd "$1" && pwd)

# The packages of the base image, which the Dockerfile records first, and the packages of the final image.
base=/foss/ubuntu-base
{ cat "$base/sources"; dpkg-query -W -f '${source:Package}=${source:Version}\n'; } | sort -u > /tmp/wanted

sed -i 's/^Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/ubuntu.sources
apt-get update -qq
cut -d = -f 1 /tmp/wanted | sort -u | xargs apt-cache showsrc 2> /dev/null \
    | awk '$1 == "Package:" { name = $2 } $1 == "Version:" { print name "=" $2 }' | sort -u > /tmp/current
cd "$out/ubuntu"
comm -12 /tmp/wanted /tmp/current | xargs -r apt-get source -qq --download-only

# The Ubuntu archive keeps only the newest versions. The snapshot has the versions of the base image.
snapshot=$(cat "$base/date")
apt-get update -qq --snapshot "$snapshot"
comm -23 /tmp/wanted /tmp/current | xargs -r apt-get source -qq --snapshot "$snapshot" --download-only

# Every package needs its .dsc file. The file name leaves out the epoch, which is the part before the colon.
while IFS='=' read -r name version; do
    [ -f "${name}_${version#*:}.dsc" ] || { echo "No source package for $name $version" >&2; exit 1; }
done < /tmp/wanted
echo "$(wc -l < /tmp/wanted) Ubuntu source packages"

/opt/venv/bin/python - "$out/python" << 'EOF'
import hashlib
import importlib.metadata
import json
import pathlib
import sys
import urllib.request

out = pathlib.Path(sys.argv[1])
count = 0
for package in importlib.metadata.distributions(path=[p for p in sys.path if p.startswith("/opt/venv")]):
    name, version = package.metadata["Name"], package.version
    with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=60) as reply:
        files = [f for f in json.load(reply)["urls"] if f["packagetype"] == "sdist"]
    if not files:
        sys.exit(f"No source package for {name} {version}")
    with urllib.request.urlopen(files[0]["url"], timeout=120) as reply:
        data = reply.read()
    if hashlib.sha256(data).hexdigest() != files[0]["digests"]["sha256"]:
        sys.exit(f"The checksum of {name} {version} is wrong")
    (out / files[0]["filename"]).write_bytes(data)
    count += 1
print(count, "Python source packages")
EOF
