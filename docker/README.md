# Tool container

This directory defines the container with every EDA tool that FreeGAN needs. The [quick start](../README.md#quick-start) shows how to run it. [ADR 0002](../docs/decisions/0002-container-base.md) explains the choice of the base images.

- `Dockerfile` defines the image.
- `write_tool_versions.sh` prints `TOOL_VERSIONS.md`. The build runs it.
- `collect_licenses.sh` gets the license texts of the tools and the links to their source code. The build runs it.
- `image_tag.sh` prints the image tag. The tag is a hash of the files that define the image.

The image is for x86-64 computers only.

## Get the image

`docker run` downloads the published image. While that image is private, Docker answers `unauthorized`. Then either build the image, or sign in:

1. Get access to the repository.
2. Create a [personal access token (classic)](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) with the scope `read:packages`.
3. Run `docker login ghcr.io -u YOUR_GITHUB_NAME`, and give the token as the password.

## Build the image

The first build downloads about 4.3 GB and needs about 20 GB of disk space.

```bash
docker build -f docker/Dockerfile -t "ghcr.io/muonide/freegan-tools:$(docker/image_tag.sh)" .
```

## Licenses of the tools

The tools keep their own licenses, and some of them use the GPL. In the image, `/foss/licenses/` has the license files of each tool, and `/foss/licenses/SOURCES.md` links to the source code of each one:

```bash
docker run --rm "ghcr.io/muonide/freegan-tools:$(docker/image_tag.sh)" cat /foss/licenses/SOURCES.md
```

This does not cover everything yet:

- The upstream image does not record the commit of ADMS.
- OpenVAF and OpenROAD report `-dirty` versions, so their source code had local changes that the links do not show.
- Libraries that are compiled into a tool can have more licenses than the files in its top directory show.

## Change a tool version

1. Change the upstream image tag and its digest in `Dockerfile`.
2. Build the image.
3. Update the version list:

   ```bash
   docker run --rm "ghcr.io/muonide/freegan-tools:$(docker/image_tag.sh)" \
     cat /foss/TOOL_VERSIONS.md > TOOL_VERSIONS.md
   ```

4. Run the smoke tests in the container.
5. Commit the changes and push them.

The `Container` workflow builds the new image, tests it, and publishes it. The `smoke` job in CI waits for it.
