# FreeGaN tool image. docs/decisions/0002-container-base.md explains the choices.
#
# Build it from the top of the repository:
#   docker build -f docker/Dockerfile -t freegan-tools .

# This image holds every tool that FreeGaN needs, at fixed versions. It is large,
# so the final image copies only the tools in the list below.
FROM hpretl/iic-osic-tools:2026.12@sha256:2a21dd4f866df8b10a2ec1754348306339087e0315be6b7915a699a2aa869c19 AS upstream

# Use the same Ubuntu release as the upstream image, because the tools link to its libraries.
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    QT_QPA_PLATFORM=offscreen \
    OMPI_ALLOW_RUN_AS_ROOT=1 \
    OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1 \
    PATH=/opt/venv/bin:/foss/tools/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

# The libraries that the tools link to, plus binutils (the linker for OpenVAF).
# buildxyceplugin needs bc, g++, libtool, and the MPI headers.
RUN apt-get update \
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
# The model fit also needs SciPy.
COPY requirements.txt /tmp/requirements.txt
RUN python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir matplotlib==3.11.2 numpy==2.5.5 scipy==1.18.1 \
        -r /tmp/requirements.txt

# Record the versions. A build that cannot run a tool fails here.
COPY docker/write_tool_versions.sh /tmp/write_tool_versions.sh
RUN bash /tmp/write_tool_versions.sh > /foss/TOOL_VERSIONS.md

# Add the license texts of the tools, and links to their source code.
COPY docker/collect_licenses.sh /tmp/collect_licenses.sh
RUN bash /tmp/collect_licenses.sh /foss/licenses

# The container can run as any user. Give each user a place for the settings of the tools.
RUN mkdir -m 1777 /home/work
ENV HOME=/home/work

WORKDIR /work
CMD ["bash"]
