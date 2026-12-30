# FreeGAN tool image. docs/decisions/0002-container-base.md explains the choices.
#
# Build it from the top of the repository:
#   docker build -f docker/Dockerfile -t freegan-eda .
#
# The same file defines the image with the source code of these tools:
#   docker build -f docker/Dockerfile --target sources -t freegan-eda:sources .

# This image holds every tool that FreeGAN needs, at fixed versions. It is large,
# so the final image copies only the tools in the list below.
FROM hpretl/iic-osic-tools:2026.12@sha256:2a21dd4f866df8b10a2ec1754348306339087e0315be6b7915a699a2aa869c19 AS upstream
USER root
# Leave out the parts that FreeGAN does not use: Yices, the formal verification tools of Yosys,
# and three transistor models for ngspice. The final image then does not contain them at all.
RUN cd /foss/tools \
    && rm -r yosys/bin/yices* yosys/lib yosys/include yosys/share/doc yosys/share/licenses \
        yosys/bin/eqy yosys/bin/mcy* yosys/bin/sby yosys/share/mcy yosys/share/yosys/plugins \
        yosys/share/yosys/python3/eqy_* yosys/share/yosys/python3/sby_* \
        ngspice/lib/ngspice/*.osdi \
    && sed -i '/\.osdi$/d' ngspice/share/ngspice/scripts/spinit \
    && echo "$IIC_OSIC_TOOLS_VERSION" > UPSTREAM

# Use the same Ubuntu release as the upstream image, because the tools link to its libraries.
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09 AS tools

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    QT_QPA_PLATFORM=offscreen \
    OMPI_ALLOW_RUN_AS_ROOT=1 \
    OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1 \
    PATH=/opt/venv/bin:/foss/tools/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

# The libraries that the tools link to, plus binutils (the linker for OpenVAF).
# buildxyceplugin needs bc, g++, libtool, and the MPI headers.
# The first two lines record the packages of the base image, and its date. The source image needs them.
RUN mkdir -p /foss/ubuntu-base && date -u -r /var/lib/dpkg/status +%Y%m%dT%H%M%SZ > /foss/ubuntu-base/date \
    && dpkg-query -W -f '${source:Package}=${source:Version}\n' > /foss/ubuntu-base/sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
        bc binutils ca-certificates g++ git libopenmpi-dev libtool-bin python3 python3-venv \
        libamd3 libboost-filesystem1.83.0 libcairo2 libcurl3t64-gnutls libduktape207 \
        libedit2 libfftw3-double3 libgfortran5 libgit2-1.7 libgl1 libglu1-mesa libgomp1 \
        libllvm18 libopenblas0-pthread libopenmpi3t64 libpython3.12t64 libreadline8t64 \
        libruby3.2 libsm6 libtcl8.6 openmpi-bin libtk8.6 libtomlplusplus3t64 libxaw7 libxcb-cursor0 libxpm4 \
        libqt6core5compat6 libqt6multimedia6 libqt6network6t64 libqt6openglwidgets6t64 \
        libqt6printsupport6t64 libqt6sql6t64 libqt6svg6 libqt6uitools6 libqt6xml6t64 \
        tcl8.6 tk8.6 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=upstream /foss/tools/klayout /foss/tools/klayout
COPY --from=upstream /foss/tools/magic /foss/tools/magic
COPY --from=upstream /foss/tools/netgen /foss/tools/netgen
COPY --from=upstream /foss/tools/ngspice /foss/tools/ngspice
COPY --from=upstream /foss/tools/openroad /foss/tools/openroad
COPY --from=upstream /foss/tools/openvaf /foss/tools/openvaf
COPY --from=upstream /foss/tools/xschem /foss/tools/xschem
COPY --from=upstream /foss/tools/xyce /foss/tools/xyce
COPY --from=upstream /foss/tools/yosys /foss/tools/yosys
# ADMS translates Verilog-A to C++ for Xyce. buildxyceplugin calls it.
COPY --from=upstream /usr/local/bin/admsXml /usr/local/bin/admsXml

# Put every tool on the PATH, and tell the linker where the KLayout libraries are.
RUN mkdir /foss/tools/bin \
    && cd /foss/tools/bin \
    && ln -s ../klayout/klayout ../klayout/strm* ../magic/bin/magic ../netgen/bin/netgen \
        ../ngspice/bin/ngspice ../openroad/bin/openroad ../openroad/bin/sta \
        ../openvaf/bin/openvaf ../openvaf/bin/openvaf-r ../xschem/bin/xschem ../xyce/bin/Xyce \
        ../xyce/bin/buildxyceplugin ../yosys/bin/yosys . \
    && echo /foss/tools/klayout > /etc/ld.so.conf.d/klayout.conf \
    && ldconfig

# The model tests and the labs read simulator output with NumPy. The labs plot with Matplotlib.
# The model fit also needs SciPy. SciPy brings its own copies of two GCC libraries. Use the copies of
# Ubuntu instead, because the source image has their source code.
COPY requirements.txt /tmp/requirements.txt
RUN python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir matplotlib==3.11.2 numpy==2.5.5 scipy==1.18.1 \
        -r /tmp/requirements.txt \
    && for library in gfortran.so.5 quadmath.so.0; do \
        for copy in /opt/venv/lib/python3.12/site-packages/scipy.libs/lib${library%%.*}-*; do \
            ln -sf "/usr/lib/x86_64-linux-gnu/lib$library" "$copy" || exit 1; \
        done; \
    done \
    && /opt/venv/bin/python -c 'import scipy.linalg, scipy.optimize, scipy.special'

# Record the versions. A build that cannot run a tool fails here.
COPY docker/write_tool_versions.sh /tmp/write_tool_versions.sh
RUN bash /tmp/write_tool_versions.sh > /foss/TOOL_VERSIONS.md

# The container can run as any user. Give each user a place for the settings of the tools.
RUN mkdir -m 1777 /home/work
ENV HOME=/home/work

WORKDIR /work
CMD ["bash"]

# Get the source code and the licenses of the tools.
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09 AS tool-sources
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates git python3 xz-utils
COPY --from=upstream /foss/tools/UPSTREAM /foss/tools/UPSTREAM
COPY --from=tools /foss/tools /foss/tools
COPY --from=tools /usr/local/bin/admsXml /usr/local/bin/admsXml
COPY docker/collect_sources.py /docker/collect_sources.py
COPY docker/sources /docker/sources
RUN python3 /docker/collect_sources.py /out && rm -r /tmp/work

# Get the source code of the Ubuntu and Python packages.
FROM tools AS package-sources
COPY docker/collect_package_sources.sh /tmp/collect_package_sources.sh
RUN bash /tmp/collect_package_sources.sh /out

# The source image holds only files, so it has no shell. docker/README.md shows how to copy them.
FROM scratch AS sources
COPY --from=tool-sources /out/licenses /licenses
COPY --from=tool-sources /out/sources /sources
COPY --from=package-sources /out /sources
CMD ["none"]

# The last stage is the tool image.
FROM tools
COPY --from=tool-sources /out/licenses /foss/licenses
