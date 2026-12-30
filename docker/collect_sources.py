#!/usr/bin/env python3
"""Collect the source code and the license texts of the programs in the tool image.

The container build runs this script. It needs Git, xz, and the network. It writes:

  OUT/sources/tools      the source code of each tool, with the changes of the upstream build
  OUT/sources/openroad   the libraries that are compiled into OpenROAD
  OUT/sources/openvaf    the Rust crates that are compiled into OpenVAF
  OUT/licenses           the license files from all of these, and SOURCES.md

The build stops if a program does not match the source code that is listed for it.
"""

import argparse
import concurrent.futures
import hashlib
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import time
import tomllib
import urllib.request
import zipfile

LISTS = pathlib.Path(__file__).resolve().parent / "sources"
GITHUB = "https://github.com"

# Name, repository, tool directory, and name in the SOURCES file of that directory. That file holds
# the release or commit.
TOOLS = [
    ("klayout", "KLayout/klayout", "klayout", "klayout"),
    ("magic", "rtimothyedwards/magic", "magic", "magic"),
    ("netgen", "rtimothyedwards/netgen", "netgen", "netgen"),
    ("ngspice", "danchitnis/ngspice-sf-mirror", "ngspice", "ngspice"),
    ("openroad", "The-OpenROAD-Project/OpenROAD", "openroad", "openroad"),
    ("openvaf", "arpadbuermen/OpenVAF", "openvaf", "openvaf"),
    ("trilinos", "trilinos/Trilinos", "xyce", "trilinos"),
    ("xschem", "StefanSchippers/xschem", "xschem", "xschem"),
    ("xyce", "Xyce/Xyce", "xyce", "xyce"),
    ("yosys", "YosysHQ/yosys", "yosys", "yosys"),
]
# These have no SOURCES file. check_adms() compares the commit of ADMS with the program.
ADMS = "cadf421b2f645cc2bbd144f49edd588f59d565c5"
SALSA = "73532d7d4d8b5b27f2c9f189a76e012d1fc4de09"
QT_BAZEL = "c3319f9e7735c67d47c7dfcc4a135bb91080f1a3"
BAZEL_REGISTRY = "cf10a26d8daab655beea330189c60d335d2ea283"
# The Rust and C++ standard libraries. Their licenses need only the license text,
# not the source code.
RUST = "20ddd01716a87c0fcf06ae4752d85a4abc15bcdf"
LLVM = "llvmorg-23.1.2"
# The archives of the Boost libraries do not have their license text.
BOOST = "boost-1.90.0"
# The upstream build takes this directory of KLayout from an older release.
KLAYOUT_QT6 = ("v0.30.12", "src/gsiqt/qt6")
# These archives have no license file. The license of the other library covers them.
COVERED_BY = {"openssl-generated-overlay": "openssl", "@lit-labs/ssr-dom-shim": "lit"}

LICENSE_NAME = re.compile(
    r"^(un)?licen[cs]e|^copying|^copyright|^notices?\b|^license\.terms$|^ftl\.txt$", re.I
)
# Source files, and the test data of KLayout, can have such a name too.
NOT_LICENSE = re.compile(r"\.(c|cc|cpp|h|hpp|py|rs|tcl|js|gz|ps|xml|svg|png)$", re.I)


def run(*command, **options):
    """Run a command. Try again, because a download can fail."""
    for wait in (5, 20, None):
        done = subprocess.run(command, **options)
        if done.returncode == 0:
            return
        if wait is None:
            sys.exit(f"failed: {' '.join(map(str, command))}")
        time.sleep(wait)


def git(directory, *arguments):
    run("git", "-C", str(directory), *arguments)


def git_output(directory, *arguments):
    return subprocess.run(
        ["git", "-C", str(directory), *arguments], check=True, capture_output=True, text=True
    ).stdout.strip()


def fetch(directory, url, ref, submodules=False):
    """Get one commit of a repository, and return its full commit."""
    directory.mkdir(parents=True)
    git(directory, "init", "--quiet")
    git(directory, "remote", "add", "origin", url)
    git(directory, "fetch", "--quiet", "--depth", "1", "origin", ref)
    git(directory, "checkout", "--quiet", "FETCH_HEAD")
    if submodules:
        git(directory, "submodule", "--quiet", "update", "--init", "--recursive", "--depth", "1")
    return git_output(directory, "rev-parse", "HEAD")


def pack(directory, archive):
    """Write a directory to a .tar.xz file, without the Git data."""
    archive.parent.mkdir(parents=True, exist_ok=True)
    run(
        "tar",
        "--create",
        "--file",
        str(archive),
        "--use-compress-program",
        "xz -3 -T0",
        "--exclude-vcs",
        "--sort=name",
        "--mtime=@0",
        "--owner=0",
        "--group=0",
        "--numeric-owner",
        "-C",
        str(directory.parent),
        directory.name,
    )


def is_license(path):
    name = path.rsplit("/", 1)[-1]
    in_license_directory = re.search(r"(^|/)LICENSES/[^/]+$", path)
    return bool(in_license_directory or LICENSE_NAME.search(name)) and not NOT_LICENSE.search(name)


def save_license(out, path, data):
    target = out / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


def licenses_from_directory(directory, out):
    """Copy every license file below a directory. Return the number of files."""
    count = 0
    for file in sorted(directory.rglob("*")):
        path = file.relative_to(directory).as_posix()
        if ".git" not in path.split("/") and file.is_file() and is_license(path):
            save_license(out, path, file.read_bytes())
            count += 1
    return count


def licenses_from_archive(archive, out):
    """Do the same for a .tar or .zip file, without its top directory."""
    count = 0

    def keep(name, read):
        path = name.removeprefix("./").split("/", 1)[-1]
        if not is_license(path) or ".." in path.split("/"):
            return 0
        save_license(out, path, read())
        return 1

    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as file:
            for item in file.infolist():
                if not item.is_dir():
                    count += keep(item.filename, lambda item=item: file.read(item))
    else:
        with tarfile.open(archive) as file:
            for item in file:
                if item.isfile():
                    count += keep(item.name, lambda item=item: file.extractfile(item).read())
    return count


def download(url, checksum, archive):
    """Download a file and compare its checksum. The mirror of the Bazel registry is a reserve."""
    archive.parent.mkdir(parents=True, exist_ok=True)
    kind, _, expected = checksum.partition(":")
    problem = None
    for source in (url, url, "https://bcr.cloudflaremirrors.com/" + url.split("//", 1)[1]):
        try:
            request = urllib.request.Request(source, headers={"User-Agent": "curl/8"})
            with urllib.request.urlopen(request, timeout=120) as reply:
                data = reply.read()
        except OSError as error:
            problem = f"{source}: {error}"
            time.sleep(3)
            continue
        if hashlib.new(kind, data).hexdigest() == expected:
            archive.write_bytes(data)
            return
        problem = f"{source}: the checksum is wrong"
    raise SystemExit(problem)


def strings(program, pattern):
    """Return the set of matches in the bytes of a program."""
    return {match.decode() for match in re.findall(pattern, program.read_bytes())}


def check_adms(program):
    found = strings(program, rb"GIT_VERSION=([0-9a-f]{7,40})")
    if len(found) != 1 or not ADMS.startswith(found.pop()):
        sys.exit("admsXml does not come from the commit of ADMS in this script")


def check_openvaf(program, crates):
    """Every crate that the program names must be in the lock file, with the same version."""
    found = strings(program, rb"index\.crates\.io-[0-9a-f]+/([A-Za-z0-9_.+-]+)")
    missing = found - {f"{crate['name']}-{crate['version']}" for crate in crates}
    if not found or missing:
        sys.exit(f"openvaf-Cargo.lock does not match the OpenVAF program: {sorted(missing)}")
    if not strings(program, rb"/rustc/([0-9a-f]{40})") == {RUST}:
        sys.exit("OpenVAF was built with another Rust release than the one in this script")
    return len(found)


def check_openroad(programs, names):
    """Every external library that the programs name must be in the list."""
    found = set()
    for program in programs:
        found |= strings(program, rb"external/([A-Za-z0-9_.-]+)\+")
    missing = found - names - {"qt-bazel", "rules_cc", "llvm"}
    if not found or missing:
        sys.exit(f"openroad.tsv does not match the OpenROAD programs: {sorted(missing)}")
    return len(found)


def collect(options):
    out, tools, work = options.out, options.tools, options.work
    sources, licenses = out / "sources", out / "licenses"
    licenses.mkdir(parents=True)
    rows = []

    def pin(directory, name):
        for line in (tools / directory / "SOURCES").read_text().splitlines():
            if line.split()[:1] == [name] and len(line.split()) == 2:
                return line.split()[1]
        sys.exit(f"{name} has no recorded release or commit")

    def finish(name, url, ref, commit, archive, count, note=""):
        if not count:
            sys.exit(f"{name} has no license file")
        rows.append((name, url, ref, commit, archive.relative_to(sources).as_posix(), note))
        print(f"{name}: {count} license files", flush=True)

    def tool(name, url, ref, change=None, submodules=False, group="tools", note=""):
        directory = work / name
        commit = fetch(directory, url, ref, submodules)
        if change:
            change(directory)
        archive = sources / group / f"{name}-{commit[:12]}.tar.xz"
        pack(directory, archive)
        finish(
            name,
            url,
            ref,
            commit,
            archive,
            licenses_from_directory(directory, licenses / name),
            note,
        )
        shutil.rmtree(directory)

    # Repeat the changes that the upstream build makes before it compiles.
    def change_klayout(directory):
        tag, path = KLAYOUT_QT6
        git(
            directory,
            "fetch",
            "--quiet",
            "--depth",
            "1",
            "origin",
            f"refs/tags/{tag}:refs/tags/{tag}",
        )
        git(directory, "restore", f"--source={tag}", "--worktree", "--", path)

    def change_openroad(directory):
        git(directory, "apply", str(LISTS / "openroad.patch"))

    def change_openvaf(directory):
        shutil.copy(LISTS / "openvaf-Cargo.lock", directory / "Cargo.lock")

    changes = {
        "klayout": (change_klayout, f"`{KLAYOUT_QT6[1]}` comes from `{KLAYOUT_QT6[0]}`"),
        "openroad": (change_openroad, "With the two-line change of the upstream build"),
        "openvaf": (change_openvaf, "With the `Cargo.lock` of the upstream build"),
    }

    # The scripts that compiled the tools are a part of the source code too.
    release = (tools / "UPSTREAM").read_text().strip()

    jobs = []
    for name, repository, directory, key in TOOLS:
        change, note = changes.get(name, (None, ""))
        jobs.append(
            (
                (name, f"{GITHUB}/{repository}", pin(directory, key), change),
                {"note": note, "submodules": name in ("openroad", "yosys")},
            )
        )
    jobs.append((("adms", f"{GITHUB}/Qucs/ADMS", ADMS), {}))
    jobs.append(
        (
            ("iic-osic-tools", f"{GITHUB}/iic-jku/IIC-OSIC-TOOLS", release),
            {"note": "The scripts that compiled the tools"},
        )
    )
    jobs.append(
        (
            ("qt-bazel", f"{GITHUB}/The-OpenROAD-Project/qt_bazel_prebuilts", QT_BAZEL),
            {"group": "openroad", "note": "Qt 6.9.1, compiled into OpenROAD"},
        )
    )
    jobs.append(
        (
            ("salsa", f"{GITHUB}/pascalkuthe/salsa", SALSA),
            {"group": "openvaf", "note": "Compiled into OpenVAF"},
        )
    )

    libraries = []
    for line in (LISTS / "openroad.tsv").read_text().splitlines():
        if line and not line.startswith("#"):
            libraries.append(line.split("\t"))
    lock = tomllib.loads((LISTS / "openvaf-Cargo.lock").read_text())["package"]
    crates = [crate for crate in lock if crate.get("source", "").startswith("registry+")]

    check_adms(options.adms)
    named = check_openvaf(tools / "openvaf/bin/openvaf-r", crates)
    print(f"All {named} crates that OpenVAF names are in the lock file", flush=True)
    named = check_openroad(
        [tools / "openroad/bin/openroad", tools / "openroad/bin/sta"],
        {name for _, name, *_ in libraries},
    )
    print(f"All {named} libraries that OpenROAD names are in the list", flush=True)
    if f"OpenROAD {pin('openroad', 'openroad')}" not in (LISTS / "openroad.tsv").read_text():
        sys.exit("openroad.tsv is for another commit of OpenROAD")

    def library(kind, name, version, url, checksum):
        suffix = re.search(r"\.(tar\.\w+|tgz|zip)$", url)[0]
        archive = sources / "openroad" / kind / f"{name.replace('/', '__')}-{version}{suffix}"
        download(url, checksum, archive)
        count = licenses_from_archive(archive, licenses / "openroad-libraries" / name)
        return kind, name, version, url, count

    def crate_source(crate):
        name, version = crate["name"], crate["version"]
        archive = sources / "openvaf" / "crates" / f"{name}-{version}.crate"
        url = f"https://static.crates.io/crates/{name}/{name}-{version}.crate"
        download(url, "sha256:" + crate["checksum"], archive)
        count = licenses_from_archive(archive, licenses / "openvaf-crates" / f"{name}-{version}")
        with tarfile.open(archive) as file:
            manifest = tomllib.loads(
                file.extractfile(f"{name}-{version}/Cargo.toml").read().decode()
            )
        return name, version, url, count, manifest["package"].get("license", "see the license file")

    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        library_rows = list(pool.map(lambda row: library(*row), libraries))
        crate_rows = list(pool.map(crate_source, crates))
        for job in [pool.submit(tool, *arguments, **keywords) for arguments, keywords in jobs]:
            job.result()

    # The registry holds the build files and the patches of the OpenROAD libraries.
    registry = work / "bazel-central-registry"
    registry.mkdir()
    url = f"{GITHUB}/bazelbuild/bazel-central-registry"
    paths = [
        f"modules/{name}/{version}" for kind, name, version, *_ in libraries if kind == "module"
    ]
    git(registry, "init", "--quiet")
    git(registry, "remote", "add", "origin", url)
    git(registry, "fetch", "--quiet", "--depth", "1", "origin", BAZEL_REGISTRY)
    git(registry, "checkout", "--quiet", "FETCH_HEAD", "--", "LICENSE", *paths)
    archive = sources / "openroad" / f"bazel-central-registry-{BAZEL_REGISTRY[:12]}.tar.xz"
    pack(registry, archive)
    count = licenses_from_directory(registry, licenses / "bazel-central-registry")
    finish(
        "bazel-central-registry",
        url,
        BAZEL_REGISTRY,
        BAZEL_REGISTRY,
        archive,
        count,
        "Build files and patches of the OpenROAD libraries",
    )

    # Only the license texts of the standard libraries and Boost.
    for name, repository, ref, paths in (
        ("rust", "rust-lang/rust", RUST, ["COPYRIGHT", "LICENSE-APACHE", "LICENSE-MIT"]),
        (
            "llvm-runtimes",
            "llvm/llvm-project",
            LLVM,
            [
                "libcxx/LICENSE.TXT",
                "libcxxabi/LICENSE.TXT",
                "libunwind/LICENSE.TXT",
                "compiler-rt/LICENSE.TXT",
            ],
        ),
        ("boost", "boostorg/boost", BOOST, ["LICENSE_1_0.txt"]),
    ):
        directory = work / name
        directory.mkdir()
        git(directory, "init", "--quiet")
        git(directory, "remote", "add", "origin", f"{GITHUB}/{repository}")
        git(directory, "config", "remote.origin.promisor", "true")
        git(directory, "fetch", "--quiet", "--depth", "1", "--filter=blob:none", "origin", ref)
        for path in paths:
            data = subprocess.run(
                ["git", "-C", str(directory), "show", f"FETCH_HEAD:{path}"],
                check=True,
                capture_output=True,
            ).stdout
            save_license(licenses / name, path, data)

    write_list(licenses / "SOURCES.md", rows, library_rows, crate_rows)


def write_list(path, rows, library_rows, crate_rows):
    bad = [
        f"{name} {version}"
        for _, name, version, _, count in library_rows
        if not count and name not in COVERED_BY and not name.startswith("boost.")
    ]
    lines = [
        "# Sources and licenses of the tools",
        "",
        "The container build writes this file. The directories next to it hold the license files.",
        "",
        "The image with the same name and `-sources` at the end of its tag holds the source code.",
        "The column *Archive* gives the path in that image, below `/sources`.",
        "",
        "## Tools",
        "",
        "| Name | Source | Release or commit | Full commit | Archive | Note |",
        "|---|---|---|---|---|---|",
    ]
    for name, url, ref, commit, archive, note in sorted(rows):
        lines.append(f"| {name} | <{url}> | `{ref}` | `{commit}` | `{archive}` | {note} |")
    lines += [
        "",
        "## Libraries in OpenROAD",
        "",
        "OpenROAD contains OpenSTA, which has the GPL, version 3. So the whole program has it too.",
        "The archives are in `openroad/`. The license files are in `openroad-libraries/`.",
        "The Boost libraries have the Boost Software License, in `boost/LICENSE_1_0.txt`.",
        "",
        "| Library | Version | Source |",
        "|---|---|---|",
    ]
    lines += [f"| {name} | {version} | <{url}> |" for _, name, version, url, _ in library_rows]
    lines += ["", *(f"The license of {other} covers {name}." for name, other in COVERED_BY.items())]
    lines += [
        "",
        "## Rust crates in OpenVAF",
        "",
        "OpenVAF has the GPL, version 3. The archives are in `openvaf/crates/`. The license files",
        "are in `openvaf-crates/`. The list is the lock file of the build, so it also has crates",
        "that only other systems or other programs use.",
        "",
        "| Crate | Version | License |",
        "|---|---|---|",
    ]
    lines += [f"| {name} | {version} | {text} |" for name, version, _, _, text in crate_rows]
    lines += [
        "",
        "## Standard libraries in OpenROAD and OpenVAF",
        "",
        "`llvm-runtimes/` and `rust/` hold the licenses of the C++ and Rust standard libraries.",
        "",
        "## Ubuntu and Python packages",
        "",
        "- The license files of the Ubuntu packages are in `/usr/share/doc` of the tool image.",
        "  Their source packages are in `ubuntu/`.",
        "- The license files of the Python packages are in `/opt/venv` of the tool image.",
        "  Their source packages are in `python/`.",
        "",
    ]
    path.write_text("\n".join(lines))
    if bad:
        sys.exit(f"no license file: {', '.join(bad)}")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("out", type=pathlib.Path, help="an empty directory for the results")
    parser.add_argument("--tools", type=pathlib.Path, default=pathlib.Path("/foss/tools"))
    parser.add_argument("--adms", type=pathlib.Path, default=pathlib.Path("/usr/local/bin/admsXml"))
    parser.add_argument("--work", type=pathlib.Path, default=pathlib.Path("/tmp/work"))
    collect(parser.parse_args())


if __name__ == "__main__":
    main()
