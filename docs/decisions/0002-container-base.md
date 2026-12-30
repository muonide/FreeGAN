# 0002: Base of the tool container

## Status

Accepted, 2026-12-25.

## Context

FreeGAN needs ngspice, Xyce, OpenVAF, KLayout, Magic, Netgen, Yosys, OpenROAD, and OpenSTA in one container, each at an exact version. The Phase 0 specification prefers an official upstream image.

We looked at three options:

| Option | For | Against |
|---|---|---|
| OpenROAD-flow-scripts image, `openroad/orfs` | Official OpenROAD image, about 1.1 GB compressed | Made for the digital flow. We would have to add ngspice, Xyce, and OpenVAF, and probably more. We did not test this image. |
| [IIC-OSIC-TOOLS](https://github.com/iic-jku/IIC-OSIC-TOOLS), `hpretl/iic-osic-tools` | Has every tool. Monthly release tags. Its build records the exact release or commit of each tool. | 4.3 GB compressed and 17 GB on disk. Most of it is tools and PDKs that FreeGAN does not use. |
| Build every tool from source | Full control | Hours of build time, and a lot of build code to maintain |

## Decision

We take the tools from IIC-OSIC-TOOLS release 2026.12, pinned by digest. The final image starts from Ubuntu 24.04, the release that IIC-OSIC-TOOLS uses. It copies only the tool directories that FreeGAN needs, and installs the system libraries that the tools link to.

The tag of our image is a hash of the files that define it. A changed image always gets a new tag.

## Consequences

- The image is about 0.6 GB compressed instead of 4.3 GB. CI downloads it for each smoke test.
- The upstream project compiles the tools. We do not. `TOOL_VERSIONS.md` lists the source release or commit of each tool. OpenVAF and OpenROAD report `-dirty` versions. This means that their source tree had local changes at build time. `docker/README.md` lists these changes.
- Upstream uses the OpenVAF-reloaded fork, which is the maintained one. The specification allows it. The upstream build uses a commit on the branch `mb-experimental`, not a release tag.
- OpenSTA has no separate pin. It comes from the OpenROAD build, so the OpenROAD commit fixes its version.
- The Ubuntu base image is pinned by digest, but the Ubuntu packages are not. A later rebuild can get newer library packages. The published image does not change.
- We must update all tools together, because they come from one upstream release.
- The image is for x86-64 only. Upstream also has an Arm image, so we can add Arm later.
- The image contains programs under other licenses, for example the GPL. The image has their license texts in `/foss/licenses/`. A second image, with `-sources` at the end of its tag, holds their source code. We publish both together, because the GPL asks for the source code next to the program.
- We leave out Yices, the formal verification tools of Yosys, and three ngspice models that come with the upstream image, because FreeGAN does not use them.
- The images are in the package `freegan-eda`. The first package, `freegan-tools`, stays private, because its old images do not have all the licenses and sources.
