ARG SERIES
FROM ubuntu:${SERIES}
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends python3 git ca-certificates gpgv passwd libstdc++6 zlib1g && rm -rf /var/lib/apt/lists/* && useradd --create-home --gid users operator
# Minimal Ubuntu images exclude manuals and documentation at unpack time.
RUN printf '%s\n' 'path-include=/usr/share/man/man1/specroad.1.gz' 'path-include=/usr/share/doc/specroad/*' > /etc/dpkg/dpkg.cfg.d/zz-specroad-docs
