# LOOPRAG reproduction environment.
#
# Base: Ubuntu 22.04 (Python 3.10). The paper's original runs were on Ubuntu
# 20.04.4; see the README (Section 3, Docker) for the implications.
#
# Build:  docker build -t looprag .
# Run:    see README Section 3 (Docker).

FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    ES_HOME=/opt/elasticsearch

# Use the TUNA Ubuntu mirror: archive.ubuntu.com is slow/unstable from
# mainland China. This only changes the download origin, not the packages.
# Note: plain http is used here because the base image has no CA
# certificates yet; ca-certificates is installed in the next RUN.
RUN sed -i \
        -e 's|http://archive.ubuntu.com/ubuntu|http://mirrors.tuna.tsinghua.edu.cn/ubuntu|g' \
        -e 's|http://security.ubuntu.com/ubuntu|http://mirrors.tuna.tsinghua.edu.cn/ubuntu|g' \
        /etc/apt/sources.list

# Base packages and build tools (the latter are needed by the plcg corpus
# synthesizer, README Section 8).
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        gnupg \
        lsb-release \
        software-properties-common \
        wget \
        git \
        make \
        build-essential \
        autoconf \
        automake \
        libtool \
        pkg-config \
        rsync \
        libgmp-dev \
        libmpfr-dev \
        flex \
        bison \
        texinfo \
        python3 \
        python3-pip \
        python3-venv \
        python-is-python3 \
    && rm -rf /var/lib/apt/lists/*


# Clang 20 (optional baseline compiler).
# The upstream apt.llvm.org CDN is unreachable from mainland China, so the
# repo is fetched from the TUNA mirror (same packages; key comes from the
# upstream site because the key file is tiny and reliably reachable).
RUN wget -qO- https://apt.llvm.org/llvm-snapshot.gpg.key \
        | gpg --dearmor -o /etc/apt/trusted.gpg.d/llvm-snapshot.gpg \
    && echo "deb https://mirrors.tuna.tsinghua.edu.cn/llvm-apt/jammy/ llvm-toolchain-jammy-20 main" \
        > /etc/apt/sources.list.d/llvm.list \
    && apt-get -o Acquire::Retries=3 update \
    && apt-get -o Acquire::Retries=3 install -y --no-install-recommends clang-20 lldb-20 lld-20 clangd-20 \
    && rm -rf /var/lib/apt/lists/*

# GCC 15 (the default compiler used by the pipeline).
RUN add-apt-repository -y ppa:ubuntu-toolchain-r/test \
    && apt-get -o Acquire::Retries=3 update \
    && apt-get -o Acquire::Retries=3 install -y --no-install-recommends gcc-15 g++-15 \
    && rm -rf /var/lib/apt/lists/*

# Elasticsearch 7.13.2 (ships a bundled JDK; must run as a non-root user).
RUN wget -q https://artifacts.elastic.co/downloads/elasticsearch/elasticsearch-7.13.2-linux-x86_64.tar.gz \
        -O /tmp/elasticsearch.tgz \
    && tar -xzf /tmp/elasticsearch.tgz -C /opt \
    && mv /opt/elasticsearch-7.13.2 "$ES_HOME" \
    && rm /tmp/elasticsearch.tgz \
    && useradd -r -m es \
    && chown -R es:es "$ES_HOME"

# Python dependencies (pipeline + evaluation notebook).
COPY requirements.txt /tmp/requirements.txt
# pip index -> TUNA mirror (same wheels as PyPI; faster from China).
RUN python3 -m pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple --upgrade pip \
    && python3 -m pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple -r /tmp/requirements.txt \
    && rm /tmp/requirements.txt

ENV PATH="$ES_HOME/bin:$PATH"

WORKDIR /workspace
CMD ["/bin/bash"]
