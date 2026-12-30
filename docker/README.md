# Tool container

This directory defines the container with every EDA tool that FreeGAN needs. The [quick start](../README.md#quick-start) shows how to run it. [ADR 0002](../docs/decisions/0002-container-base.md) explains the choice of the base images.

- `Dockerfile` defines the image.
- `write_tool_versions.sh` prints `TOOL_VERSIONS.md`. The build runs it.
- `collect_sources.py` gets the source code and the license texts of the tools. The build runs it.
- `collect_package_sources.sh` gets the source packages of the Ubuntu and Python packages. The build runs it.
- `sources/` lists what is compiled into OpenROAD and OpenVAF, and holds the change that the upstream build makes in OpenROAD.
- `image_tag.sh` prints the image tag. The tag is a hash of the files that define the image.

The image is for x86-64 computers only.

## Get the image

`docker run` downloads the published image. While that image is private, Docker answers `unauthorized` or `denied`. Then either build the image, or sign in:

1. Get access to the repository.
2. Create a [personal access token (classic)](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) with the scope `read:packages`.
3. Run `docker login ghcr.io -u YOUR_GITHUB_NAME`, and give the token as the password.

## Build the image

The first build downloads about 4.3 GB and needs about 25 GB of disk space.

```bash
docker build -f docker/Dockerfile -t "ghcr.io/muonide/freegan-eda:$(docker/image_tag.sh)" .
```

The same file also defines the [source image](#licenses-of-the-tools):

```bash
docker build -f docker/Dockerfile --target sources \
  -t "ghcr.io/muonide/freegan-eda:$(docker/image_tag.sh)-sources" .
```

## Licenses of the tools

The tools keep their own licenses, and some of them use the GPL. In the image, `/foss/licenses/` has the license files of each tool and of the libraries that are compiled into it. `/foss/licenses/SOURCES.md` lists the exact source code of each one:

```bash
docker run --rm "ghcr.io/muonide/freegan-eda:$(docker/image_tag.sh)" cat /foss/licenses/SOURCES.md
```

A second image holds that source code. It has the same tag, with `-sources` at the end. It holds the tools, their libraries, the scripts that compiled them, and the Ubuntu and Python source packages. You need it only if you want to read, change, or pass on the source code. It holds only files, so copy them out:

```bash
docker create --name freegan-sources "ghcr.io/muonide/freegan-eda:$(docker/image_tag.sh)-sources"
docker cp freegan-sources:/sources ./sources
docker rm freegan-sources
```

If you publish a copy of the tool image, publish its source image too.

We know this about the programs that the upstream project compiled:

- ADMS writes its commit into the program. The build compares it with our source code.
- OpenVAF reports a `-dirty` version because the upstream build updates its Rust crates first. `sources/openvaf-Cargo.lock` holds the result of that update. We made it again from the crate versions that existed at the time of the build. The build checks that every crate version that the program names is in it.
- OpenROAD reports a `-dirty` version because the upstream build changes two lines. `sources/openroad.patch` holds the change.
- `sources/openroad.tsv` lists the libraries in OpenROAD. It comes from the build files of OpenROAD, and it can list a library that the program does not contain. The build checks that every library that the program names is in it.

We did not compile the tools again from this source code to compare the programs.

## Change a tool version

1. Change the upstream image tag and its digest in `Dockerfile`.
2. Compare the build scripts of the [upstream project](https://github.com/iic-jku/IIC-OSIC-TOOLS/tree/main/_build/images) with the last release. If they change the source code of a tool in a new way, repeat that in `collect_sources.py`.
3. If OpenVAF or its crates changed, make `sources/openvaf-Cargo.lock` again. Use the source code of OpenVAF, and the time of the upstream build:

   ```bash
   RUSTC_BOOTSTRAP=1 cargo generate-lockfile -Zunstable-options --publish-time 2026-12-12T16:14:00Z
   ```

4. If OpenROAD changed, update `sources/openroad.tsv` and `sources/openroad.patch`. In the source code of OpenROAD, this command lists the libraries. `MODULE.bazel.lock` and the Bazel Central Registry have their addresses and checksums:

   ```bash
   bazel query --keep_going --notool_deps --noimplicit_deps 'deps(//:openroad)' --output=label_kind
   ```

5. Build the image. The build stops if a program does not match its source code.
6. Update the version list:

   ```bash
   docker run --rm "ghcr.io/muonide/freegan-eda:$(docker/image_tag.sh)" \
     cat /foss/TOOL_VERSIONS.md > TOOL_VERSIONS.md
   ```

7. Run the smoke tests in the container.
8. Commit the changes and push them.

The `Container` workflow builds the new image, tests it, and publishes it. The `smoke` job in CI waits for it.
