# openEMS (FDTD field solver) with Python bindings and PCB tooling for EMC/SI
# simulations of circuit boards in CI, e.g. as `container:` in GitHub Actions.
# Generic on purpose: nothing project specific lives in here. Each hardware
# repository brings its own model script/config and uses this image as the
# runtime only.
#
# There is no Ubuntu package for openEMS, so it is built from source in a
# builder stage and only the install prefix is copied into the final image.

ARG UBUNTU_VERSION=24.04

# ---------------------------------------------------------------------------
# Builder: fparser, CSXCAD, openEMS (C++) + Python extensions
# ---------------------------------------------------------------------------
FROM ubuntu:${UBUNTU_VERSION} AS builder

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    cmake \
    git \
    ca-certificates \
    libhdf5-dev \
    libboost-system-dev \
    libboost-thread-dev \
    libboost-date-time-dev \
    libboost-serialization-dev \
    libboost-chrono-dev \
    libboost-program-options-dev \
    libtinyxml-dev \
    zlib1g-dev \
    python3 \
    python3-dev \
    python3-venv \
 && rm -rf /var/lib/apt/lists/*

# openEMS-Project is the umbrella repo that pins matching submodule commits of
# fparser, CSXCAD and openEMS. Pin a commit, not a branch, so rebuilding the
# same image VERSION yields the same solver.
# dc75b9e = openEMS v0.37.0-114 (234dbb6), CSXCAD v0.8.0-alpha1-23 (4f37125).
ARG OPENEMS_PROJECT_REF=dc75b9eb13d82b5acb95c2c71a68cbba84ba9970
ARG OPENEMS_PREFIX=/opt/openEMS

WORKDIR /src/openEMS-Project
RUN git clone https://github.com/thliebig/openEMS-Project.git . \
 && git checkout "${OPENEMS_PROJECT_REF}" \
 && git submodule update --init fparser CSXCAD openEMS

WORKDIR /src

# Superbuild via the umbrella CMakeLists, without the Qt/VTK GUI (AppCSXCAD).
RUN cmake -S openEMS-Project -B build \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX="${OPENEMS_PREFIX}" \
        -DBUILD_APPCSXCAD=NO \
 && cmake --build build -j"$(nproc)" \
 && rm -rf build

# Python: one venv inside the prefix, so the final stage copies a single tree.
ENV VIRTUAL_ENV=${OPENEMS_PREFIX}/venv
ENV PATH=${VIRTUAL_ENV}/bin:${OPENEMS_PREFIX}/bin:${PATH}
COPY requirements.txt /tmp/requirements.txt
RUN python3 -m venv "${VIRTUAL_ENV}" \
 && pip install --no-cache-dir -r /tmp/requirements.txt

# The extensions link against the C++ libs in the prefix: setup.py reads
# CSXCAD_INSTALL_PATH / OPENEMS_INSTALL_PATH and sets the rpath from them.
RUN export CSXCAD_INSTALL_PATH="${OPENEMS_PREFIX}" OPENEMS_INSTALL_PATH="${OPENEMS_PREFIX}" \
 && pip install --no-cache-dir ./openEMS-Project/CSXCAD/python \
 && pip install --no-cache-dir ./openEMS-Project/openEMS/python \
 && python -c "import CSXCAD, openEMS; print('CSXCAD', CSXCAD.__version__, '/ openEMS', openEMS.__version__)"

# ---------------------------------------------------------------------------
# Runtime
# ---------------------------------------------------------------------------
FROM ubuntu:${UBUNTU_VERSION}

ARG OPENEMS_PREFIX=/opt/openEMS

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    OPENEMS_PREFIX=${OPENEMS_PREFIX} \
    VIRTUAL_ENV=${OPENEMS_PREFIX}/venv \
    MPLBACKEND=Agg

# Shared libs openEMS needs at runtime (checked with ldd below), plus the
# usual CI helpers: git for versions from history, gh for release uploads.
RUN apt-get update && apt-get install -y --no-install-recommends \
    libhdf5-103-1t64 \
    libhdf5-hl-100t64 \
    libboost-system1.83.0 \
    libboost-thread1.83.0 \
    libboost-date-time1.83.0 \
    libboost-serialization1.83.0 \
    libboost-chrono1.83.0 \
    libboost-program-options1.83.0 \
    libtinyxml2.6.2v5 \
    libgomp1 \
    zlib1g \
    python3 \
    python3-venv \
    git \
    gh \
    curl \
    ca-certificates \
    fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

COPY --from=builder ${OPENEMS_PREFIX} ${OPENEMS_PREFIX}
ENV PATH=${VIRTUAL_ENV}/bin:${OPENEMS_PREFIX}/bin:${PATH}

COPY scripts/openems-info.sh /usr/local/bin/openems-info
COPY scripts/openems-selftest.py /usr/local/bin/openems-selftest
RUN chmod +x /usr/local/bin/openems-info /usr/local/bin/openems-selftest

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# Fail the build if a shared lib is missing or the solver does not produce a
# plausible result (a few seconds).
RUN for f in "${OPENEMS_PREFIX}"/bin/openEMS "${OPENEMS_PREFIX}"/lib/*.so; do \
        if ldd "$f" | grep "not found"; then echo "missing libs for $f"; exit 1; fi; \
    done \
 && openems-info \
 && openems-selftest

# Runs as root so actions/checkout and writes into the workspace need no
# permission fixups, same as the other CI images in this repository.
WORKDIR /workspace
CMD ["bash"]
