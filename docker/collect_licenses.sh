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

# Copy the license files from one directory of a fetched repository, and add a row to the list.
# Without a match, the build stops here.
save() {
    local name=$1 url=$2 ref=$3 repo=$4 commit=$5 dir=$6 files file
    files=$(git -C "$work/$repo" ls-tree "$commit:$dir" | awk '$2 == "blob"' | cut -f 2 \
        | grep -iE '^(licen[cs]e|copying|copyright|notice)' || true)
    [ -n "$files" ] || { echo "$name has no license file at $ref in /$dir" >&2; exit 1; }
    mkdir -p "$out/$name"
    while read -r file; do
        git -C "$work/$repo" show "$commit:${dir:+$dir/}$file" > "$out/$name/$file"
    done <<< "$files"
    echo "| $name | <$url> | \`$ref\` | \`$commit\` |" >> "$out/SOURCES.md"
}

# Fetch a repository at one release or commit, and save its license files.
collect() {
    local name=$1 url=$2 ref=$3
    [ -n "$ref" ] || { echo "$name has no recorded release or commit" >&2; exit 1; }
    git init --quiet --bare "$work/$name"
    git -C "$work/$name" remote add origin "$url"
    # blob:none skips the content of the files. Git then gets only the files that we read.
    git -C "$work/$name" fetch --quiet --depth 1 --filter=blob:none origin "$ref"
    save "$name" "$url" "$ref" "$name" "$(git -C "$work/$name" rev-parse 'FETCH_HEAD^{commit}')" ""
}

# Do the same for a tool inside another repository: a submodule at URL, or a normal directory.
inside() {
    local name=$1 url=$2 parent=$3 path=$4 parent_url=$5 commit type object
    commit=$(git -C "$work/$parent" rev-parse 'FETCH_HEAD^{commit}')
    read -r _ type object _ <<< "$(git -C "$work/$parent" ls-tree "$commit" "$path")"
    case $type in
        commit) collect "$name" "$url" "$object" ;;
        tree) save "$name" "$parent_url" "/$path" "$parent" "$commit" "$path" ;;
        *) echo "$name is not at $path in $parent. That directory has:" >&2
           git -C "$work/$parent" ls-tree --name-only "$commit" "$(dirname "$path")/" >&2
           exit 1 ;;
    esac
}

cat > "$out/SOURCES.md" << 'EOF'
# Sources and licenses of the tools

The container build writes this file. The directory of each tool holds its license files.

| Tool | Source | Release, commit, or directory | Full commit |
|---|---|---|---|
EOF
github=${SOURCE_HOST:-https://github.com}
collect klayout "$github/KLayout/klayout" "$(pin klayout klayout)"
collect magic "$github/rtimothyedwards/magic" "$(pin magic magic)"
collect netgen "$github/rtimothyedwards/netgen" "$(pin netgen netgen)"
collect ngspice "$github/danchitnis/ngspice-sf-mirror" "$(pin ngspice ngspice)"
collect openroad "$github/The-OpenROAD-Project/OpenROAD" "$(pin openroad openroad)"
inside opensta "$github/The-OpenROAD-Project/OpenSTA" openroad openroad/sta \
    "$github/The-OpenROAD-Project/OpenROAD"
collect openvaf "$github/arpadbuermen/OpenVAF" "$(pin openvaf openvaf)"
collect xschem "$github/StefanSchippers/xschem" "$(pin xschem xschem)"
collect xyce "$github/Xyce/Xyce" "$(pin xyce xyce)"
collect trilinos "$github/trilinos/Trilinos" "$(pin xyce trilinos)"
collect yosys "$github/YosysHQ/yosys" "$(pin yosys yosys)"
inside abc "$github/YosysHQ/abc" yosys abc "$github/YosysHQ/yosys"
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
