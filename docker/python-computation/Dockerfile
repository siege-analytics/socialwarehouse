# Social Warehouse — Python Computation Image
#
# Installs GDAL, siege_utilities, and the swh package.
# The entire repo is mounted at /opt/social_warehouse/ for development.

ARG UBUNTU_BASE_IMAGE=ubuntu:24.04
FROM ${UBUNTU_BASE_IMAGE}

ARG PYTHON_VENV_PATH=/opt/venv
ARG DEBIAN_FRONTEND=noninteractive

# ---- OS packages ----
# git is required at build time so pip can install the temporary
# git-based siege-utilities pin (see requirements.txt). Drop it again once
# siege-utilities is pinned to a released version (>=3.23.1).
#
# Acquire retries + timeout (SW#364): the `Docker build (core)` CI job has
# intermittently gone red with apt "404 Not Found" on a pinned point-release
# .deb (e.g. python3.12 3.12.3-1ubuntu0.19) when security.ubuntu.com's
# round-robin mirrors are mid-propagation after an Ubuntu point release.
# Retries re-attempt the download (DNS round-robin usually lands a synced
# mirror on retry); the timeout bounds a hung fetch. This cuts the transient
# flake rate — it is not a hermetic guarantee (that needs a pinned apt
# snapshot/proxy, out of scope for this image).
RUN apt-get update -o Acquire::Retries=5 -o Acquire::http::Timeout=30 \
    && apt-get install -y --no-install-recommends \
        -o Acquire::Retries=5 -o Acquire::http::Timeout=30 \
        tzdata build-essential wget ca-certificates git \
        python3-pip python3-venv python3-dev python3-pyproj \
        gdal-bin libgdal-dev \
        postgresql-client \
        vim \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# ---- Python venv ----
RUN python3 -m venv ${PYTHON_VENV_PATH}
ENV PATH="${PYTHON_VENV_PATH}/bin:${PATH}"

# ---- GDAL (must match system version) ----
RUN pip install --upgrade pip \
    && pip install GDAL=="$(gdal-config --version).*"

# ---- Python dependencies ----
COPY requirements.txt /tmp/
RUN pip install -r /tmp/requirements.txt

# ---- Non-root user ----
RUN groupadd -r swh && useradd -r -g swh -d /opt/social_warehouse -s /bin/bash swh
RUN mkdir -p /opt/social_warehouse && chown -R swh:swh /opt/social_warehouse ${PYTHON_VENV_PATH}

WORKDIR /opt/social_warehouse

COPY entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/entrypoint.sh

USER swh

ENTRYPOINT ["entrypoint.sh"]
CMD ["python3", "--version"]
