#!/usr/bin/env bash
# Collect the license texts and the source links of the tools in the image.
# The container build runs this script inside the image. It needs Git and the network.
set -euo pipefail

if [ $# -ne 1 ] || [ "$1" = "--help" ]; then
    echo "Usage: collect_licenses.sh DIR    Write the license texts and SOURCES.md to DIR."
    [ "${1:-}" = "--help" ]
    exit
fi

out=$1
tools=${TOOLS_DIR:-/foss/tools}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$out"

# The upstream image records the release or commit of each tool in a SOURCES file.
pin() {
    awk -v name="$2" '$1 == name { print $2 }' "$tools/$1/SOURCES"
}

# Copy the license files from the top directory of a repository, at one release or commit.
# Without a match, the build stops here. The files stay in $work/NAME for submodule().
collect() {
    local name=$1 url=$2 ref=$3 commit files file
    [ -n "$ref" ] || { echo "$name has no recorded release or commit" >&2; exit 1; }
    git init --quiet --bare "$work/$name"
    git -C "$work/$name" remote add origin "$url"
    # blob:none skips the content of the files. Git then gets only the files that we read.
    git -C "$work/$name" fetch --quiet --depth 1 --filter=blob:none origin "$ref"
    commit=$(git -C "$work/$name" rev-parse 'FETCH_HEAD^{commit}')
    files=$(git -C "$work/$name" ls-tree "$commit" | awk '$2 == "blob"' | cut -f 2 \
        | grep -iE '^(licen[cs]e|copying|copyright|notice)' || true)
    [ -n "$files" ] || { echo "$name has no license file at $ref" >&2; exit 1; }
    mkdir -p "$out/$name"
    while read -r file; do
        git -C "$work/$name" show "$commit:$file" > "$out/$name/$file"
    done <<< "$files"
    echo "| $name | <$url> | \`$ref\` | \`$commit\` |" >> "$out/SOURCES.md"
}

# Do the same for a submodule, at the commit that its parent repository uses.
submodule() {
    local name=$1 url=$2 parent=$3 path=$4
    collect "$name" "$url" \
        "$(git -C "$work/$parent" ls-tree FETCH_HEAD "$path" | awk '$2 == "commit" { print $3 }')"
}

cat > "$out/SOURCES.md" << 'EOF'
# Sources and licenses of the tools

The container build writes this file. The directory of each tool holds its license files.

| Tool | Source | Release or commit | Full commit |
|---|---|---|---|
EOF
github=${SOURCE_HOST:-https://github.com}
collect klayout "$github/KLayout/klayout" "$(pin klayout klayout)"
collect magic "$github/rtimothyedwards/magic" "$(pin magic magic)"
collect netgen "$github/rtimothyedwards/netgen" "$(pin netgen netgen)"
collect ngspice "$github/danchitnis/ngspice-sf-mirror" "$(pin ngspice ngspice)"
collect openroad "$github/The-OpenROAD-Project/OpenROAD" "$(pin openroad openroad)"
submodule opensta "$github/The-OpenROAD-Project/OpenSTA" openroad src/sta
collect openvaf "$github/arpadbuermen/OpenVAF" "$(pin openvaf openvaf)"
collect xschem "$github/StefanSchippers/xschem" "$(pin xschem xschem)"
collect xyce "$github/Xyce/Xyce" "$(pin xyce xyce)"
collect trilinos "$github/trilinos/Trilinos" "$(pin xyce trilinos)"
collect yosys "$github/YosysHQ/yosys" "$(pin yosys yosys)"
submodule abc "$github/YosysHQ/abc" yosys abc
collect eqy "$github/YosysHQ/eqy" "$(pin yosys yosys-eqy)"
collect mcy "$github/YosysHQ/mcy" "$(pin yosys yosys-mcy)"
collect sby "$github/YosysHQ/sby" "$(pin yosys yosys-sby)"

# The upstream image does not record the commit of ADMS, so take the license text from Ubuntu.
mkdir -p "$out/adms"
cp /usr/share/common-licenses/GPL-3 "$out/adms/COPYING"
cat >> "$out/SOURCES.md" << EOF
| adms | <$github/Qucs/ADMS> | Not recorded | Not recorded |

- The license files of Yices are in \`/foss/tools/yosys/share/licenses\` and \`/foss/tools/yosys/share/doc\`.
- The license files of the Ubuntu packages are in \`/usr/share/doc\`.
- The license files of the Python packages are in \`/opt/venv\`.
EOF
